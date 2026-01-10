import { Component } from "@odoo/owl";
import { Typing } from "@mail/discuss/typing/common/typing";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

export const imStatusDataRegistry = registry.category("mail.im_status_data");

imStatusDataRegistry.add(
    "mail",
    {
        condition: () => true,
        icon: {
            online: "fa-circle",
            away: "fa-adjust",
            busy: "fa-minus-circle",
            offline: "fa-circle-o",
            bot: "fa-heart",
            default: "fa-question-circle",
        },
        title: {
            online: _t("User is online"),
            away: _t("User is idle"),
            busy: _t("User is busy"),
            offline: _t("User is offline"),
            bot: _t("User is a bot"),
            default: _t("No IM status available"),
        },
    },
    { sequence: 100 }
);

export function getImStatusData(persona, member) {
    const rule = imStatusDataRegistry.getAll().find((r) => r.condition({ persona, member }));

    function getValue(config, status) {
        if (typeof config === "string" || config.constructor?.name === "LazyTranslatedString") {
            return config;
        }
        return config[status] || config.default || "";
    }

    return {
        get icon() {
            return getValue(rule.icon, persona.im_status);
        },
        get title() {
            return getValue(rule.title, persona.im_status);
        },
    };
}

export class ImStatus extends Component {
    static props = [
        "persona?",
        "className?",
        "style?",
        "member?",
        "slots?",
        "size?",
        "withIsTyping?",
    ];
    static template = "mail.ImStatus";
    static defaultProps = { className: "", style: "", size: "lg", withIsTyping: true };
    static components = { Typing };

    get persona() {
        return this.props.persona ?? this.props.member?.persona;
    }

    get showTypingIndicator() {
        return this.props.withIsTyping && this.props.member?.isTyping;
    }

    get activeData() {
        return getImStatusData(this.persona, this.props.member);
    }

    get colorClass() {
        switch (this.persona.im_status) {
            case "online":
            case "bot":
                return "text-success";
            case "away":
                return "o-yellow";
            case "busy":
                return "text-danger";
            case "offline":
                return "text-700 opacity-75";
            default:
                return "opacity-75";
        }
    }
}
