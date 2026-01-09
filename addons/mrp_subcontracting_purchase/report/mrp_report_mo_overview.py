# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, _


class ReportMrpReport_Mo_Overview(models.AbstractModel):
    _inherit = 'report.mrp.report_mo_overview'

    def _contextualized_production(self, production):
        if production.subcontractor_id:
            resupply_moves = production.move_raw_ids.move_orig_ids
            resupply_warehouse = resupply_moves.warehouse_id
            resupply_picking = resupply_moves.picking_id
            documents = [(resupply_picking._name, resupply_picking.id)]
            return production.with_context(warehouse=resupply_warehouse, warehouse_id=resupply_warehouse.id, documents=documents)
        return super()._contextualized_production(production)

    def _get_report_data(self, production_id):
        result = super()._get_report_data(production_id)
        summary = result['summary']
        if summary['model'] == 'mrp.production':
            mo = self.env[summary['model']].browse(summary['id'])
            if mo.subcontractor_id:
                po_line = mo.move_finished_ids.move_dest_ids.purchase_line_id
                po = po_line.order_id
                quantity = mo.product_uom_qty
                currency = summary['currency']
                price = po_line.tax_ids.compute_all(
                    po_line.price_unit,
                    currency=po.currency_id,
                    quantity=mo.product_uom_id._compute_quantity(quantity, po_line.product_uom_id),
                    product=po_line.product_id,
                    partner=po.partner_id,
                    rounding_method='round_globally',
                )['total_void']
                price = po_line.currency_id._convert(price, currency, (po.company_id or self.env.company), fields.Date.today())
                replenishment = {
                    'level': 1,
                    'index': 'R',
                    'model': 'purchase.order',
                    'id': po.id,
                    'name': po.name,
                    'state': po.state,
                    'formatted_state': self._format_state(po),
                    'quantity': quantity,
                    'unit_cost': currency.round(price / quantity),
                    'mo_cost': currency.round(price),
                    'currency_id': summary['currency_id'],
                    'currency': currency,
                    'receipt': self._format_receipt_date('estimated', po_line.date_planned),
                }
                result['replenishment'] = {'summary': replenishment}
                summary['unit_cost'] += replenishment.get('unit_cost', 0.0)
                summary['mo_cost'] += replenishment.get('mo_cost', 0.0)
                summary['bom_cost'] += replenishment.get('bom_cost', 0.0)
                summary['real_cost'] += replenishment.get('real_cost', 0.0)
        return result

    def _get_replenishment_lines(self, production, move_raw, replenish_data, level, current_index):
        result = super()._get_replenishment_lines(production, move_raw, replenish_data, level, current_index)
        if len(result) == 1:
            summary = result[0]['summary']
            quantity = summary['quantity']
            unit = move_raw.product_uom
            if summary['model'] == 'to_order':
                bom = move_raw.product_id.bom_ids[:1]
                if bom and bom.type == 'subcontract':
                    components_cost = self._get_components_cost(quantity, unit, bom)
                    if components_cost:
                        components_line = {'summary': {
                            'level': level + 1,
                            'index': f"{current_index}C",
                            'name': _("Components"),
                            'model': "components",
                            'uom_precision': self._get_uom_precision(bom.product_uom_id.rounding),
                            'unit_cost': summary['currency'].round(components_cost / quantity),
                            'mo_cost': summary['currency'].round(components_cost),
                            'currency_id': summary['currency_id'],
                            'currency': summary['currency'],
                        }}
                        result.append(components_line)
            elif summary['model'] == 'purchase.order':
                po = self.env[summary['model']].browse(summary['id'])
                move = po.order_line.move_ids.filtered(lambda m: m.product_id.id == move_raw.product_id.id and m.is_subcontract)
                subcontracted_mo = move.move_orig_ids.production_id
                if subcontracted_mo:
                    subcontracted_mo = self._contextualized_production(subcontracted_mo)
                    components = self._get_components_data(subcontracted_mo, replenish_data=replenish_data, level=level + 1, current_index=current_index)
                    result[0]['components'] = components
                    result[0]['operations'] = {'details': [], 'summary': {'index': ''}}
                    result[0]['byproducts'] = {'details': [], 'summary': {'index': ''}}
                    result[0]['subcontracted'] = True
                else:
                    bom = move_raw.product_id.bom_ids[:1]
                    if bom and bom.type == 'subcontract' and po.partner_id in bom.subcontractor_ids:
                        components_cost = self._get_components_cost(quantity, unit, bom)
                        if components_cost:
                            components_line = {'summary': {
                                'level': level + 1,
                                'index': f"{current_index}C",
                                'name': _("Components"),
                                'model': "components",
                                'uom_precision': self._get_uom_precision(bom.product_uom_id.rounding),
                                'unit_cost': summary['currency'].round(components_cost / quantity),
                                'mo_cost': summary['currency'].round(components_cost),
                                'currency_id': summary['currency_id'],
                                'currency': summary['currency'],
                            }}
                            result.append(components_line)
        return result

    def _get_components_cost(self, quantity, unit, bom):
        cost = 0
        for line in bom.bom_line_ids:
            converted_line_quantity = line.product_uom_id._compute_quantity(
                line.product_qty / bom.product_qty, bom.product_uom_id, round=False)
            converted_move_quantity = unit._compute_quantity(
                quantity, line.product_uom_id, round=False)
            cost += converted_move_quantity * converted_line_quantity * line.product_id.standard_price
        return cost

    def _compute_cost_sums(self, components, operations=False):
        total_mo_cost, total_bom_cost, total_real_cost = super()._compute_cost_sums(components, operations)
        if components and components[0].get('subcontracted'):
            for component in components[0]['components']:
                total_mo_cost += component.get('summary', {}).get('mo_cost', 0.0)
                total_bom_cost += component.get('summary', {}).get('bom_cost', 0.0)
                total_real_cost += component.get('summary', {}).get('real_cost', 0.0)
        return total_mo_cost, total_bom_cost, total_real_cost
