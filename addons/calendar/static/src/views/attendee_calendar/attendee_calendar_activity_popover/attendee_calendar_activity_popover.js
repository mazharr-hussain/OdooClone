import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";

import { Component, useExternalListener, useState } from "@odoo/owl";

export class AttendeeCalendarActivityPopover extends Component {
    static template = "calendar.AttendeeCalendarActivityPopover";
    static subTemplates = {
        popover: "calendar.AttendeeCalendarActivityPopover.popover",
        body: "calendar.AttendeeCalendarActivityPopover.body",
        footer: "calendar.AttendeeCalendarActivityPopover.footer",
    };
    static components = {
        Dialog,
    };
    static props = {
        close: Function,
        record: Object,
        cancelActivityRecord: Function,
        editActivityRecord: Function,
        markDoneActivityRecord: Function,
    };

    setup() {
        this.action = useService("action");
        this.limit = this.env.isSmall ? 10 : 5;
        this.state = useState({ activities: this.props.record.activities });

        useExternalListener(window, "pointerdown", (e) => e.preventDefault(), { capture: true });
    }

    get hasFooter() {
        return false;
    }

    get moreActivitiesCount() {
        return this.state.activities.length - this.limit;
    }

    get title() {
        return this.props.record.isMultiActivity
            ? _t("%s pending activities", this.state.activities.length)
            : _t("Pending Activity");
    }

    cancelActivityRecord(activityId) {
        this.props.cancelActivityRecord(activityId);
        this.removeActivity(activityId);
    }

    editActivityRecord(activityId) {
        this.props.editActivityRecord(activityId);
        this.props.close();
    }

    markDoneActivityRecord(activityId) {
        this.props.markDoneActivityRecord(activityId, false);
        this.removeActivity(activityId);
    }

    openActivitiesListView() {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "mail.activity",
            domain: [["id", "in", this.state.activities.map((a) => a.id)]],
            views: [
                [false, "list"],
                [false, "form"],
            ],
            target: "new",
        });
        this.props.close();
    }

    openResRecord(resModel, resId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: resModel,
            res_id: resId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    removeActivity(activityId) {
        this.state.activities = this.state.activities.filter((a) => a.id !== activityId);
        if (this.state.activities.length === 0) {
            this.props.close();
        }
    }
}
