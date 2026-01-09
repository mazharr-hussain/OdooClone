from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.addons.payment_mollie import const


class PosPaymentMethod(models.Model):
    _inherit = "pos.payment.method"

    def _get_payment_terminal_selection(self):
        return super()._get_payment_terminal_selection() + [("mollie", "Mollie")]

    mollie_terminal_id = fields.Char("Mollie Terminal ID", copy=False)
    mollie_payment_provider_id = fields.Many2one("payment.provider", domain=[("code", "=", "mollie")])

    @api.constrains('mollie_payment_provider_id')
    def _check_mollie_payment_provider_id(self):
        for payment_method in self:
            if not payment_method.mollie_payment_provider_id:
                continue
            if not payment_method.mollie_payment_provider_id.mollie_api_key:
                raise ValidationError(_(
                    'Please set the Mollie API Key field on the %s payment provider.',
                    payment_method.mollie_payment_provider_id.name
                ))

    def mollie_create_payment(self, amount: float, payment_uuid: str, pos_session_id: int):
        self.ensure_one()

        user_lang = self.env.context.get("lang")
        currency = self.journal_id.currency_id or self.company_id.currency_id
        payment_request = {
            "amount": {
                "currency": currency.name,
                "value": f"{amount:.{currency.decimal_places}f}"
            },
            "locale": user_lang if user_lang in const.SUPPORTED_LOCALES else "en_US",
            "description": f"pos_session_id={pos_session_id},payment_uuid={payment_uuid}",
            "redirectUrl": f"{self.get_base_url()}",
            "webhookUrl": f"{self.get_base_url()}/pos_mollie/webhook?payment_method_id={self.id}&pos_session_id={pos_session_id}",
            "method": "pointofsale",
            "terminalId": "term_vw4uzc9i2hxVapvrSJFJJ"
        }
        return self.mollie_payment_provider_id._send_api_request("POST", "/payments", json=payment_request)

    def mollie_create_refund(self, original_payment_id: str, amount: float, payment_uuid: str, pos_session_id: int):
        self.ensure_one()

        currency = self.journal_id.currency_id or self.company_id.currency_id
        payment_request = {
            "amount": {
                "currency": currency.name,
                "value": f"{amount:.{currency.decimal_places}f}"
            },
            "description": f"pos_session_id={pos_session_id},payment_uuid={payment_uuid}",
        }
        return self.mollie_payment_provider_id._send_api_request("POST", f"/payments/{original_payment_id}/refunds", json=payment_request)

    def mollie_cancel_payment(self, payment_id: str):
        self.ensure_one()
        return self.mollie_payment_provider_id._send_api_request("DELETE", f"/payments/{payment_id}")

    def _mollie_get_payment(self, payment_id: str):
        self.ensure_one()
        return self.mollie_payment_provider_id._send_api_request("GET", f"/payments/{payment_id}")
