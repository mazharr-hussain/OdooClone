import { _t } from "@web/core/l10n/translation";
import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { patch } from "@web/core/utils/patch";

patch(TicketScreen.prototype, {
    showJordanianEDIStatus() {
        return this.pos.config.company_id.l10n_jo_edi_pos_enabled;
    },
    getJordanianEDIStatus() {
        switch (this.order.l10n_jo_edi_pos_state) {
            case "to_send":
                return _t("To Send");
            case "sent":
                return _t("Sent");
            case "demo":
                return _t("Sent (Demo)");
            default:
                return "";
        }
    },
});
