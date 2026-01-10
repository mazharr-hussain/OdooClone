from odoo import fields, models
from odoo.exceptions import ValidationError


class PeppolRejectionWizard(models.TransientModel):
    _name = 'account.peppol.rejection.wizard'
    _description = "Peppol Rejection wizard"

    move_ids = fields.Many2many(
        comodel_name='account.move',
        required=True,
    )
    clarification_ids = fields.Many2many(
        comodel_name='account.peppol.clarification',
        relation='account_peppol_rejection_clarification_rel',
        readonly=False,
        required=True,
        string='Rejection reasons and actions',
        help="The reasons to reject the received PEPPOL document. "
        "Clarifications can also be actions to be suggested to the document's sender in order for the document to be accepted when sent again (eventually)."
        "These will be sent to the document's sender.",
    )

    def button_send(self):
        if not self.clarification_ids or not self.clarification_ids.filtered(lambda c: c.list_identifier == 'OPStatusReason'):
                raise ValidationError(self.env._('At least one reason must be given when rejecting a PEPPOL invoice.'))
        clarifications = [{
            'list_identifier': clarification.list_identifier,
            'code': clarification.code,
            'name': clarification.name,
        } for clarification in self.clarification_ids]
        moves_by_company = self.move_ids.grouped('company_id')
        for company in moves_by_company:
            edi_user = company.account_edi_proxy_client_ids.filtered(lambda u: u.proxy_type == 'peppol')
            edi_user._peppol_send_response(moves_by_company[company], 'RE', clarifications)
        return self.env.context.get('cancel_res', True)

    def button_cancel(self):
        self.move_ids.button_draft()

