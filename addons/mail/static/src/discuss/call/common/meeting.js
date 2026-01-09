import { Composer } from "@mail/core/common/composer";
import { Thread } from "@mail/core/common/thread";
import { Call } from "@mail/discuss/call/common/call";
import { CallActionList } from "@mail/discuss/call/common/call_action_list";
import {
    inDiscussCallViewProps,
    useInDiscussCallView,
    useMessageScrolling,
} from "@mail/utils/common/hooks";

import {
    Component,
    onMounted,
    onWillUnmount,
    useChildSubEnv,
    useEffect,
    useRef,
    useState,
    useSubEnv,
} from "@odoo/owl";

import { Dropdown } from "@web/core/dropdown/dropdown";
import { useService } from "@web/core/utils/hooks";
import { MeetingSideActions } from "./meeting_side_actions";
import { useThreadActions } from "@mail/core/common/thread_actions";
import { useMessageSearch } from "@mail/core/common/message_search_hook";

/** @typedef {"chat"|"invite"} MeetingPanel */

/**
 * @typedef {Object} Props
 * @property {ThreadActionDefinition.id} [autoOpenAction]
 * @extends {Component<Props, Env>}
 */
export class Meeting extends Component {
    static template = "mail.Meeting";
    static props = ["autoOpenAction?", ...inDiscussCallViewProps];
    static components = {
        Call,
        CallActionList,
        Composer,
        Dropdown,
        MeetingSideActions,
        Thread,
    };

    setup() {
        this.store = useService("mail.store");
        this.ui = useService("ui");
        this.rtc = useService("discuss.rtc");
        this.meetingBottomRef = useRef("meeting-bottom");
        this.state = useState({ isSmallSideActions: false });
        const observer = new ResizeObserver(() => {
            if (!this.meetingBottomRef?.el) {
                this.state.isSmallSideActions = false;
            }
            this.state.isSmallSideActions =
                this.meetingBottomRef.el.scrollWidth > this.meetingBottomRef.el.clientWidth;
        });
        useEffect(
            (el) => {
                if (!el) {
                    return;
                }
                observer.observe(el);
                return () => {
                    observer.unobserve(el);
                };
            },
            () => [this.meetingBottomRef.el]
        );
        onMounted(() => {
            if (this.props.autoOpenAction) {
                this.threadActions.actions
                    .find((a) => a.id === this.props.autoOpenAction)
                    ?.onSelected();
            }
        });
        useInDiscussCallView();
        useSubEnv({
            inMeetingView: {
                openChat: () =>
                    this.threadActions.actions
                        .find((action) => action.id === "meeting-chat")
                        ?.actionPanelOpen(),
            },
        });
        this.threadActions = useThreadActions({ thread: () => this.channel.thread });
        this.messageHighlight = useMessageScrolling();
        this.messageSearch = useMessageSearch(this.channel.thread);
        useChildSubEnv({
            closeActionPanel: () => this.threadActions.activeAction?.actionPanelClose(),
            messageHighlight: this.messageHighlight,
            messageSearch: this.messageSearch,
        });
        onMounted(() => (this.store.meetingViewOpened = true));
        onWillUnmount(() => (this.store.meetingViewOpened = false));
    }

    get channel() {
        return this.store.rtc.channel;
    }

    get isSmallSideActions() {
        return (
            this.props.meetingBottomRef.el.scrollWidth > this.props.meetingBottomRef.el.clientWidth
        );
    }
}
