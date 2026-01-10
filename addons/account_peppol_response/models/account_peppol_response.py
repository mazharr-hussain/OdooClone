from odoo import fields, models


class AccountPeppolResponse(models.Model):
    _name = 'account.peppol.response'

    peppol_message_uuid = fields.Char('Peppol UUID')
    response_code = fields.Selection(
        selection=[
            ('AB', 'Acknowledgement'),
            ('AP', 'Approval'),
            ('RE', 'Rejection'),
        ], required=True,
    )
    peppol_state = fields.Selection(
        selection=[
            ('processing', 'Pending Reception'),
            ('done', 'Done'),
            ('error', 'Error'),
        ],
        string='Peppol status',
        copy=False,
    )
    move_id = fields.Many2one('account.move')
    company_id = fields.Many2one(related='move_id.company_id')
