import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";

export class PosOpenUIButton extends Component {
    static template = "point_of_sale.PosOpenUIButton";
    static props = {
        ...standardWidgetProps,
        action: { type: String },
        title: { type: String, optional: true },
        btn_class: { type: String, optional: true },
    };

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
    }

    // Visibility method intended to be overridden by other modules
    get isVisible() {
        return true;
    }

    get label() {
        return (
            this.props.title ??
            (this.props.record.data?.current_session_state === "opened"
                ? _t("Continue Selling")
                : _t("Open Register"))
        );
    }

    get buttonClass() {
        return this.props.btn_class || "btn btn-secondary";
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
        title: attrs.title,
        action: attrs.action,
        btn_class: attrs.btn_class,
    }),
});
