import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";

export class PosOpenUIButton extends Component {
    static template = "point_of_sale.PosOpenUIButton";
    static props = {
        ...standardWidgetProps,
        action: { type: String },
    };

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
    }

    /**
     * This button is used in pos.session and pos.config views. State
     * can be accessed through current_session_state or state field.
     */
    get isOpen() {
        const data = this.props.record.data;
        const state = data.current_session_state || data.state;
        return state === "opened";
    }

    get class() {
        return this.isOpen ? "btn btn-secondary" : "btn btn-primary";
    }

    get label() {
        return this.isOpen ? _t("Continue Selling") : _t("Open Register");
    }

    async onClick(ev) {
        ev.preventDefault();

        const action = await this.orm.call(this.props.record.resModel, this.props.action, [
            this.props.record.resId,
        ]);

        if (!action) {
            return;
        }

        if (ev.ctrlKey || ev.metaKey || ev.button === 1) {
            action.target = "new";
        }

        await this.actionService.doAction(action, {
            onClose: async () => {
                await this.props.record.load();
            },
        });
    }
}

registry.category("view_widgets").add("pos_open_ui_button", {
    component: PosOpenUIButton,
    extractProps: ({ attrs }) => ({
        action: attrs.action,
    }),
});
