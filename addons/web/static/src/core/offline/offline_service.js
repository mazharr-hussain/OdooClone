import { reactive, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { ConnectionLostError, rpc, rpcBus } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { IndexedDB } from "../utils/indexed_db";
import { session } from "@web/session";

const VISITED_TABLE_NAME = "visited-ui-items";
const VISITED_TABLE_NAME_DEBUG = "visited-ui-items-debug";

const SELECTORS_TO_DISABLE = [
    "button:not([data-available-offline]):not([disabled])",
    "input[type='checkbox']:not([data-available-offline]):not([disabled])",
];

/**
 * Disables interactive elements (e.g. buttons) that haven't been tagged as "available-offline".
 */
function offlineUI() {
    document.querySelectorAll(SELECTORS_TO_DISABLE.join(", ")).forEach((el) => {
        el.setAttribute("disabled", "");
        el.classList.add("o_disabled_offline");
    });
}

/**
 * Re-enables elements that have previously been disabled by @offlineUI.
 */
function onlineUI() {
    document.querySelectorAll(".o_disabled_offline").forEach((el) => {
        el.removeAttribute("disabled");
        el.classList.remove("o_disabled_offline");
    });
}

/**
 * Pings the server to check if it is reachable.
 */
async function checkConnection() {
    try {
        await rpc("/web/webclient/version_info", {});
    } catch {
        // just catch the error, the offline status will be updated with RPC:RESPONSE
    }
}

export const offlineService = {
    async start(env) {
        const offlineDB = new IndexedDB("offline", session.registry_hash);
        const visitedTable = env.debug ? VISITED_TABLE_NAME_DEBUG : VISITED_TABLE_NAME;
        let locked = true; // ensures that the offline status can only be toggled from this closure
        let visited = {}; // stores items that are available offline (only populated when offline)
        let timeout; // used to repeatedly ping the server when offline
        let observer; // used to detect DOM mutations and disable the UI when offline

        // Generate the offline status as a reactive, for the UI to subscribe to status changes, but
        // force it to be readonly (we only want this closure to be allowed to edit the status).
        const onStatusChange = () => {
            status.offline; // re-activate the reactivity!
            if (locked) {
                throw new Error(
                    "Don't update the offline status directly, use setOfflineStatus instead !!!"
                );
            }
        };
        const status = reactive({ offline: false }, onStatusChange);
        status.offline; // activate the reactivity!

        /**
         * Returns a boolean indicating whether the requested element is available offline, i.e.
         * if it has been visited online and stored in cache.
         *
         * @param {number} actionId
         * @param {"kanban"|"list"|"form"} [viewType]
         * @param {number} [resId]
         * @returns boolean
         */
        function isAvailableOffline(actionId, viewType, resId) {
            const action = visited[actionId];
            if (!viewType) {
                return !!action;
            }
            const view = action?.views[viewType];
            if (viewType !== "form") {
                return !!view;
            }
            return view?.includes(resId);
        }

        /**
         * Mark an action, view type and optionally record as available offline.
         *
         * @param {number} actionId
         * @param {"kanban"|"list"|"form"} viewType
         * @param {Object} params
         * @param {number} [params.resId] the record id, when viewType is "form"
         */
        async function setAvailableOffline(actionId, viewType, { resId }) {
            if (!status.offline) {
                const key = JSON.stringify({ action: actionId, viewType, resId });
                offlineDB.write(visitedTable, key, true);
            }
        }

        /**
         * Sets the offline status.
         *
         * If we're going offline, we must get the information about actions, views, records that
         * are available offline before toggling the status, such that the rest of the UI can
         * synchronously access the information when rendering offline. As reading from indexeddb
         * is async, we read everything once, and store it in an plain object. We also ensure that
         * buttons and inputs in the UI that haven't been tagged as "available-offline" are
         * disabled while being offline. Finally, we repeatedly try to ping the server to detect if
         * connection is back.
         *
         * If we're going online, we re-enable the UI and update the offline status.
         *
         * @param {boolean} offline
         */
        async function setOfflineStatus(offline) {
            // FIXME: concurrency issues since it is async
            if (offline === status.offline) {
                return;
            }
            visited = {};
            if (offline) {
                // Disable everything in the UI that isn't marked as available offline.
                offlineUI();
                // Create an observer instance linked to the callback function to keep disabling
                // elements that would appear in the DOM while being offline.
                observer = new MutationObserver((mutationList) => {
                    if (status.offline && mutationList.find((m) => m.addedNodes.length > 0)) {
                        offlineUI();
                    }
                });
                observer.observe(document.body, {
                    childList: true, // listen for direct children being added/removed
                    subtree: true, // also observe descendants (not just direct children)
                });

                // Repeatedly check if connection is back.
                let delay = 2000;
                const _checkConnection = async () => {
                    if (status.offline) {
                        await checkConnection();
                        // exponential backoff, with some jitter
                        delay = delay * 1.5 + 500 * Math.random();
                        timeout = browser.setTimeout(_checkConnection, delay);
                    }
                };
                timeout = browser.setTimeout(_checkConnection, delay);

                // Retrieve the information about visited items from indexeddb.
                const result = await offlineDB.getAllKeys(visitedTable);
                for (const r of result) {
                    const value = JSON.parse(r);
                    visited[value.action] = visited[value.action] || { views: {} };
                    if (value.viewType === "form") {
                        visited[value.action].views.form = visited[value.action].views.form || [];
                        visited[value.action].views.form.push(value.resId);
                    } else {
                        visited[value.action].views[value.viewType] = true;
                    }
                }
            } else {
                onlineUI();
                observer?.disconnect();
                browser.clearTimeout(timeout);
            }

            // Toggle the offline status (which is protected by a lock).
            locked = false;
            status.offline = offline;
            locked = true;
        }

        // Use "offline" and "online" events for instant detection of connection lost/restored.
        browser.addEventListener("offline", () => {
            if (!status.offline) {
                checkConnection();
            }
        });
        browser.addEventListener("online", () => {
            if (status.offline) {
                checkConnection();
            }
        });

        // Use RPC:RESPONSE to validate the current offline status, which is more accurate than
        // the "offline"/"online" events (e.g. server is down).
        rpcBus.addEventListener("RPC:RESPONSE", async (ev) => {
            setOfflineStatus(ev.detail.error instanceof ConnectionLostError);
        });

        // When the "CLEAR-CACHES" event is triggered, the rpc cache is wiped out, so we must also
        // clear the information about elements that are available offline, as they aren't anymore.
        rpcBus.addEventListener("CLEAR-CACHES", () => {
            offlineDB.invalidate([VISITED_TABLE_NAME, VISITED_TABLE_NAME_DEBUG]);
            visited = {};
        });

        return {
            checkConnection,
            isAvailableOffline,
            setAvailableOffline,
            setOfflineStatus,
            status,
        };
    },
};

registry.category("services").add("offline", offlineService);

export function useOfflineStatus() {
    return useState(useService("offline").status);
}
