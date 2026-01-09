from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    cpv_code_id = fields.Many2one('l10n_ro.cpv.code', "CPV Code", help="Common Procurement Vocabulary, used by e-Factura")
