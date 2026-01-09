from werkzeug.exceptions import NotFound
from odoo import http
from odoo.http import request
import logging

_logger = logging.getLogger(__name__)


class PosMollie(http.Controller):
    @http.route('/pos_mollie/webhook', methods=['POST'], auth='public', type='http', save_session=False, csrf=False)
    def mollie_webhook(self, id, payment_method_id, pos_session_id):
        _logger.info("Received webhook from Mollie for payment '%s'", id)

        payment_method_sudo = request.env["pos.payment.method"].sudo().browse(int(payment_method_id))
        if not payment_method_sudo:
            raise NotFound(f"No payment method found with ID {payment_method_id}")
        pos_session_sudo = request.env["pos.session"].sudo().browse(int(pos_session_id))
        if not pos_session_sudo:
            raise NotFound(f"No POS session found with ID {pos_session_id}")

        payment_info = payment_method_sudo._mollie_get_payment(id)
        payment_details = payment_info["details"]

        message = {
            'session_id': int(pos_session_id),
            'payment_id': id,
            'status': payment_info["status"],
        }
        if message['status'] == "paid":
            message |= {
                'card_type': payment_details.get("cardFunding"),
                'card_no': payment_details.get("cardNumber"),
                'card_brand': payment_details.get("cardLabel"),
            }
        elif message['status'] in ['expired', 'failed', 'canceled']:
            message |= {
                'status_reason': payment_info.get("statusReason"),
            }
        pos_session_sudo.config_id._notify('MOLLIE_PAYMENT_STATUS', message)

        return "OK"
