from lxml import etree
from markupsafe import Markup

from odoo import api, models

from odoo.addons.account_edi_proxy_client.models.account_edi_proxy_user import AccountEdiProxyError
from odoo.exceptions import ValidationError



class AccountEdiProxyClientUser(models.Model):
    _inherit = 'account_edi_proxy_client.user'

    def _peppol_send_response(self, reference_moves, status, clarifications=[]):
        self.ensure_one()
        if status == 'RE':
            reason_exists = False
            for clarification in clarifications:
                if clarification['list_identifier'] == 'OPStatusReason':
                    reason_exists = True
                    break
            if not reason_exists:
                raise ValidationError(self.env._('At least one reason must be given when rejecting a Peppol invoice.'))

        reference_moves = reference_moves.filtered(lambda move: move.peppol_message_uuid)
        if not reference_moves:
            return
        reference_moves.mapped('peppol_message_uuid')
        try:
            response = self._call_peppol_proxy(
                "/api/peppol/1/send_response",
                params={
                    'reference_uuids': reference_moves.mapped('peppol_message_uuid'),
                    'status': status,
                    'clarifications': clarifications,
                },
            )
        except AccountEdiProxyError as e:
            log_message = Markup(self.env._("An error occurred with the Peppol server while responding to this invoice's expeditor.<br/>Status: %s - %s - %s", status, e.code, e.message))
            reference_moves._message_log_batch(
                bodies={document.id: log_message for document in reference_moves},
            )
        else:
            # TODO prro handle what to do in case of error... Do we add the failed move on a cron ?
            # Do we raise an error before accepting/canceling the moves to force the user to retry ?
            if response.get('error'):
                log_message = Markup(self.env._(
                    "An error occurred with the Peppol server while responding to this invoice's expeditor.<br/>Status: %s - %s",
                    status, response['error']['message'],
                ))
                reference_moves._message_log_batch(
                    bodies={document.id: log_message for document in reference_moves},
                )
            else:
                self.env['account.peppol.response'].create([{
                        'peppol_message_uuid': message['message_uuid'],
                        'response_code': status,
                        'peppol_state': 'processing',
                        'move_id': move.id,
                    }
                    for message, move in zip(response.get('messages'), reference_moves)
                ])
                log_message = self.env._(
                    "A Peppol response was sent to the Peppol Access Point declaring you %(status)s this document.",
                    status='acknowledged' if status == 'AB' else 'accepted' if status == 'AP' else 'rejected',
                )
                reference_moves._message_log_batch(bodies={move.id: log_message for move in reference_moves})

    @api.model
    def _peppol_extract_response_info(self, document):
        doc_tree = etree.fromstring(document)
        blr_status = doc_tree.find('{*}DocumentResponse/{*}Response/{*}ResponseCode').text
        clarifications = self.env['account.peppol.clarification'].search([])
        rejection_message = ''
        clarification_messages = {'OPStatusReason': [], 'OPStatusAction': []}
        for status in doc_tree.findall('.//{*}Response/{*}Status'):
            message = ''
            status_reason_code = status.find('{*}StatusReasonCode')
            status_reason = status.find('{*}StatusReason')

            if status_reason_code is not None and status_reason is not None:
                # It is not mandatory in Peppol to have both (the reason code and the reason name/description) but at least one
                message = status_reason_code.text + ': ' + status_reason.text
                clarification_messages.get(status_reason_code.attrib['listID'], []).append(message)
            elif status_reason_code is not None:
                clarification = clarifications.filtered(lambda c: c.list_identifier == status_reason_code.attrib['listID'] and c.code == status_reason_code.text)
                message = status_reason_code.text + ': ' + clarification.name
                clarification_messages.get(status_reason_code.attrib['listID'], []).append(message)
            else:
                clarification = clarifications.filtered(lambda c: status_reason in (c.name, c.description))
                message = clarification.code + ': ' + status_reason.text
                clarification_messages[clarification.list_identifier].append(message)

        if clarification_messages['OPStatusReason']:
            rejection_message = Markup(self.env._('Reasons:<br/>')) + ', '.join(clarification_messages['OPStatusReason'])
        if clarification_messages['OPStatusAction']:
            rejection_message += (Markup('<br/>') if rejection_message else '') + Markup(self.env._('Suggested actions:<br/>')) + ', '.join(clarification_messages['OPStatusAction'])

        return blr_status, rejection_message


    def _peppol_process_new_messages(self, messages):
        self.ensure_one()
        processed_messages = {}
        other_messages = {}
        for uuid, content in messages.items():
            if content['document_type'] == 'ApplicationResponse':
                enc_key = content["enc_key"]
                document_content = content["document"]
                decoded_document = self._decrypt_data(document_content, enc_key)
                blr_status, rejection_message = self._peppol_extract_response_info(decoded_document)
                response = self.env['account.peppol.response']
                if blr_status in {'AB', 'AP', 'RE'}:
                    # We only support those code for now,
                    # which are the only mandatory codes to support in order to correctly handle PEPPOL Business Responses.
                    # TODO prro Do we want to still store the non-supported code message (and later only handle the ones we want) or ONLY AB AP RE like now?
                    if move := self.env['account.move'].search([('peppol_message_uuid', '=', content['origin_message_uuid'])], limit=1):
                        response = self.env['account.peppol.response'].create({
                            'peppol_message_uuid': uuid,
                            'response_code': blr_status,
                            'peppol_state': content['state'],
                            'move_id': move.id,
                        })
                        if content['state'] == 'done':
                            if blr_status == 'RE':
                                move._message_log(
                                    body=Markup(self.env._(
                                        "The Peppol receiver of this document has rejected it with the following information:<br/>%(rejection_message)s",
                                    )) % {'rejection_message': rejection_message}
                                )
                            else:
                                move._message_log(
                                    body=self.env._(
                                        "The Peppol receiver of this document has %(status)s it.",
                                        status='acknowledged' if blr_status == 'AB' else 'accepted',
                                    ),
                                )
                processed_messages[uuid] = response
            else:
                other_messages[uuid] = content

        processed_messages.update(super()._peppol_process_new_messages(other_messages))
        return processed_messages

    def _peppol_post_process_new_messages(self, uuid_to_record):
        super()._peppol_post_process_new_messages(uuid_to_record)
        moves = self.env['account.move']
        for record in uuid_to_record.values():
            if record._name == 'account.move':
                moves |= record
        self._peppol_send_response(moves, 'AB')

    def _peppol_get_documents_for_status(self, batch_size):
        self.ensure_one()
        documents = super()._peppol_get_documents_for_status(batch_size)
        if len(documents) > batch_size:
            return documents

        edi_user_responses = self.env['account.peppol.response'].search(
            [
                ('peppol_state', '=', 'processing'),
                ('company_id', '=', self.company_id.id),
            ],
            limit=batch_size - len(documents) + 1,
        )
        return documents + list(edi_user_responses)

    def _peppol_process_messages_status(self, messages, uuid_to_record):
        self.ensure_one()
        processed_message_uuids = []
        other_messages = {}

        for uuid, content in messages.items():
            if uuid_to_record[uuid]._name != 'account.peppol.response':
                other_messages[uuid] = content
                continue

            peppol_response = uuid_to_record[uuid]
            if content.get('error'):
                # "Peppol request not ready" error:
                # thrown when the IAP is still processing the message
                if content['error'].get('code') == 702:
                    continue

                peppol_response.peppol_state = 'error'
                peppol_response.move_id._message_log(
                    body=self.env._("Peppol business response error: %s", content['error'].get('data', {}).get('message') or content['error']['message']),
                )
                processed_message_uuids.append(uuid)
                continue

            peppol_response.peppol_state = content['state']
            peppol_response.move_id._message_log(body=self.env._('Peppol status update: %s', content['state']))
            processed_message_uuids.append(uuid)
        return processed_message_uuids + super()._peppol_process_messages_status(other_messages, uuid_to_record)
