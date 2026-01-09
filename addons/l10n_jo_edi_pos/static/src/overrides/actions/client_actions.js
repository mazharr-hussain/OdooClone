import { registry } from "@web/core/registry";

export async function reloadPosOrderData(env, action) {
    const params = action.params;
    await env.services.pos_data.read("pos.order", [params.id]);
    return params.next;
}

registry.category("actions").add("reload_pos_order_data", reloadPosOrderData);
