# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.addons.account_edi_proxy_client.models.account_edi_proxy_user import AccountEdiProxyError


class AccountMove(models.Model):
    _inherit = 'account.move'

    peppol_blr_status = fields.Selection([
            ('AB', 'Acknowledged'),
            ('AP', 'Approved'),
            ('RE', 'Rejected'),
        ], string='Business Response Status', readonly=True,
        compute='_compute_business_response_status',
    )
    peppol_response_ids = fields.One2many('account.peppol.response', 'move_id')
    peppol_can_send_response = fields.Boolean(compute='_compute_peppol_can_send_response')

    @api.depends('peppol_response_ids.peppol_state')
    def _compute_business_response_status(self):
        for move in self:
            valid_statuses = move.peppol_response_ids.filtered(lambda r: r.peppol_state == 'done').mapped('response_code')
            if not valid_statuses:
                move.peppol_blr_status = False
                continue
            if 'RE' in valid_statuses:
                move.peppol_blr_status = 'RE'
            elif 'AP' in valid_statuses:
                move.peppol_blr_status = 'AP'
            else:
                move.peppol_blr_status = 'AB'

    @api.depends("peppol_response_ids.peppol_state")
    def _compute_peppol_can_send_response(self):
        for move in self:
            
            move.peppol_can_send_response = not move.peppol_response_ids.filtered(lambda r: r.peppol_state != 'error' and r.response_code in ('AP', 'RE'))

    def action_post(self):
        res = super().action_post()
        moves_by_company = self.grouped('company_id')
        for company in moves_by_company:
            edi_user = company.account_edi_proxy_client_ids.filtered(lambda u: u.proxy_type == 'peppol')
            edi_user._peppol_send_response(moves_by_company[company], 'AP')
        return res

    def button_cancel(self):
        res = super().button_cancel()     # TODO prro do we keep this rejection wizard at the cancel ? Do we want to cancel the cancel if the user quits the wizard?
        if action := self.action_peppol_open_rejection_wizard():
            return action
        return res

    def action_peppol_send_approval_response(self):
        moves_to_respond = self.peppol_response_ids.filtered(lambda r: r.response_code not in ('AP', 'RE') or r.peppol_state == 'error').move_id
        moves_by_company = moves_to_respond.grouped('company_id')
        for company in moves_by_company:
            edi_user = company.account_edi_proxy_client_ids.filtered(lambda u: u.proxy_type == 'peppol')
            edi_user._peppol_send_response('AP')

    
    def action_peppol_open_rejection_wizard(self):
        peppol_moves = self.peppol_response_ids.filtered(lambda r: r.response_code not in ('AP', 'RE') or r.peppol_state == 'error').move_id
        if peppol_moves:
            return {
                'type': 'ir.actions.act_window',
                'name': self.env._("Rejection response"),
                'view_mode': 'form',
                'res_model': 'account.peppol.rejection.wizard',
                'target': 'new',
                'res_id': self.env['account.peppol.rejection.wizard'].create({'move_ids': peppol_moves.ids}).id,
            }

    def action_open_peppol_reponses(self):
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Peppol Responses"),
            'view_mode': 'list',
            'res_model': 'account.peppol.response',
            'domain': [('id', 'in', self.peppol_response_ids.ids)],
            # 'views': [(self.env.ref('account_peppol_reponse.account_peppol_response_view_list').id, 'list')],
        }
