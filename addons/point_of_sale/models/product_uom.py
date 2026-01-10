
from odoo import api, models
from odoo.fields import Domain


class ProductUom(models.Model):
    _name = 'product.uom'
    _inherit = ['product.uom', 'pos.load.mixin']

    @api.model
    def _load_pos_data_fields(self, config):
        return ['id', 'barcode', 'product_id', 'uom_id']

    def _load_pos_data_search_read(self, data, config):
        domain_pos_data = self._server_date_to_domain(self._load_pos_data_domain(data, config))
        domain = Domain.AND([domain_pos_data,
                            ('product_id', 'in', [product['id'] for product in data['product.product']],
                        )])

        product_uoms = self.search(domain)
        return self._load_pos_data_read(product_uoms, config)
