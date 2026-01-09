import logging
from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = "account.move"

    l10n_fr_pdp_flow_ids = fields.Many2many(
        comodel_name="l10n.fr.pdp.flow",
        relation="l10n_fr_pdp_flow_move_rel",
        column1="move_id",
        column2="flow_id",
        string="PDP Flows",
        readonly=True,
        copy=False,
    )
    l10n_fr_pdp_status = fields.Selection(
        selection=[
            ("pending", "Pending"),
            ("ready", "Ready to send"),
            ("error", "Error"),
            ("sent", "Sent"),
        ],
        string="E-Reporting Status",
        compute="_compute_l10n_fr_pdp_status",
        store=True,
        copy=False,
        help="Lifecycle of the invoice within the French PDP reporting process.",
    )

    # -------------------------------------------------------------------------
    # Compute Methods
    # -------------------------------------------------------------------------

    @api.depends(
        "state",
        "move_type",
        "l10n_fr_pdp_flow_ids.state",
        "l10n_fr_pdp_flow_ids.error_move_ids",
        "l10n_fr_pdp_flow_ids.period_status",
        "is_move_sent",
    )
    def _compute_l10n_fr_pdp_status(self):
        for move in self:
            # Not posted or not a sale document → not applicable
            if move.state != "posted" or not move.is_sale_document(include_receipts=True):
                move.l10n_fr_pdp_status = False
                continue

            # Check if move is out of scope (B2B domestic, etc.)
            transaction_type = move._get_l10n_fr_pdp_transaction_type()
            if not transaction_type:
                move.l10n_fr_pdp_status = False
                continue

            # Check if move is in any flow
            flows = move.l10n_fr_pdp_flow_ids
            if not flows:
                # Not linked to any flow yet → empty
                move.l10n_fr_pdp_status = False
                continue

            # Get the most relevant flow for this move (prioritize non-sent flows)
            active_flows = flows.filtered(lambda f: f.state not in ('sent', 'completed'))
            relevant_flow = active_flows[:1] if active_flows else flows[:1]

            if not relevant_flow:
                move.l10n_fr_pdp_status = False
                continue

            # Check if move has validation errors in the relevant flow
            has_errors = move in relevant_flow.error_move_ids

            # v1.2 Status logic based on period_status:
            # - open period → pending (users have time to fix errors)
            # - grace period → error (if validation errors) OR ready (if valid)
            # - closed period → sent (if flow sent) OR error (will be in auto-created RE)

            period_status = relevant_flow.period_status
            flow_state = relevant_flow.state

            # Priority 1: Flow already sent/completed
            if flow_state in ('sent', 'completed'):
                move.l10n_fr_pdp_status = "sent"
            # Open period: users have time to fix errors, stay pending.
            elif period_status == 'open':
                move.l10n_fr_pdp_status = "pending"
            # Grace/closed: validation errors are surfaced.
            elif has_errors:
                move.l10n_fr_pdp_status = "error"
            # Flow built and valid: ready to send (even on due day / after if not sent yet).
            elif flow_state == 'ready':
                move.l10n_fr_pdp_status = "ready"
            else:
                move.l10n_fr_pdp_status = "pending"

    # -------------------------------------------------------------------------
    # Business Methods
    # -------------------------------------------------------------------------

    @api.model
    def _get_l10n_fr_pdp_flow_domain(self, company, reporting_date):
        """Return domain for invoices eligible for PDP flow on given date."""
        reporting_date = fields.Date.to_date(reporting_date)
        return [
            ("company_id", "=", company.id),
            ("state", "=", "posted"),
            ("move_type", "in", self.get_sale_types(include_receipts=True)),
            "|",
            ("invoice_date", "=", reporting_date),
            "&",
            ("invoice_date", "=", False),
            ("date", "=", reporting_date),
        ]

    def _get_l10n_fr_pdp_transaction_type(self):
        """Classify invoice for PDP reporting: b2c, international, or False (domestic B2B)."""
        self.ensure_one()
        partner = self.commercial_partner_id
        company_country = self.company_id.country_id
        partner_country = partner.country_id

        # No VAT = B2C domestic
        if not partner.vat or partner.vat == "/":
            return "b2c"
        # Different country = International B2B
        if partner_country and company_country and partner_country != company_country:
            return "international"
        # Same country with VAT = Domestic B2B (not in Flux 10 scope)
        return False

    # -------------------------------------------------------------------------
    # CRUD Override
    # -------------------------------------------------------------------------

    def write(self, vals):
        """Reset open PDP flows when tracked fields change."""
        tracked_fields = {"invoice_date", "date", "invoice_line_ids", "currency_id", "partner_id", "partner_shipping_id", "move_type", "state", "is_move_sent"}
        prev_states = {move.id: move.state for move in self}
        res = super().write(vals)
        if tracked_fields.intersection(vals.keys()):
            open_states = {"draft", "building", "ready", "error"}
            flows_to_reset = self.env["l10n.fr.pdp.flow"].browse()
            for move in self:
                if move.state != "posted" or not move.is_sale_document(include_receipts=True):
                    continue
                open_flows = move.l10n_fr_pdp_flow_ids.filtered(lambda f: f.state in open_states)
                if open_flows:
                    flows_to_reset |= open_flows
            if flows_to_reset:
                flows_to_reset._mark_as_outdated()
            # v1.2: No automatic correction flows. User must create credit note + RE manually.
        if "is_move_sent" in vals:
            affected = self.filtered(lambda m: m.state == "posted" and m.is_sale_document(include_receipts=True))
            if affected:
                flows = affected.mapped("l10n_fr_pdp_flow_ids").filtered(lambda f: f.state in {"draft", "building", "ready", "error"})
                if flows:
                    flows._mark_as_outdated()
                    try:
                        flows._build_payload()
                    except Exception:
                        _logger.exception("Failed to rebuild PDP payload after send flag change")
        # Create rectificative flows for cancellations of previously sent invoices.
        if "state" in vals and vals.get("state") == "cancel":
            sent_flows = self.env["l10n.fr.pdp.flow"].browse()
            for move in self:
                if prev_states.get(move.id) != "posted":
                    continue
                if not move.is_sale_document(include_receipts=True):
                    continue
                sent_flows |= move.l10n_fr_pdp_flow_ids.filtered(lambda f: f.state in {'sent', 'completed'})
            for flow in sent_flows:
                flow.action_create_rectificative_flow()
        return res

    def button_draft(self):
        """Prevent resetting to draft when invoice already sent to PDP."""
        for move in self:
            if not move.is_sale_document(include_receipts=True):
                continue
            if move.l10n_fr_pdp_status == "sent":
                raise UserError(_("You cannot reset to draft an invoice already sent to PDP. Create a credit note and issue a new invoice instead."))
        return super().button_draft()
