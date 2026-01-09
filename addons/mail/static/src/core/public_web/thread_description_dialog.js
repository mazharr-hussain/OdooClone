import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";

export class ThreadDescriptionDialog extends Component {
    static props = ["thread", "close"];
    static components = { Dialog };
    static template = "mail.ThreadDescriptionDialog";

    setup() {
        super.setup();
        this.state = useState({
            editingDescription: false,
            editingDescriptionText: "",
        });
    }

    /** @param {KeyboardEvent} ev */
    onKeydownDescriptionTextarea(ev) {
        if (ev.key === "Enter") {
            this.updateThreadDescription();
        }
        if (ev.key === "Escape") {
            this.props.close();
            ev.stopPropagation();
        }
    }

    startEdition() {
        this.state.editingDescription = true;
        this.state.editingDescriptionText = this.props.thread.description || "";
    }

    async updateThreadDescription() {
        this.state.editingDescription = false;
        this.props.close();
        const newDescription = this.state.editingDescriptionText.trim();
        if (!newDescription && !this.props.thread.description) {
            return;
        }
        if (newDescription !== this.props.thread.description) {
            await this.props.thread.channel.notifyDescriptionToServer(newDescription);
        }
    }
}
