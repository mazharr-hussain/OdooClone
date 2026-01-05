import { expect, test } from "@odoo/hoot";
import {
    mountWithSearch,
    defineModels,
    fields,
    models,
    contains,
} from "@web/../tests/web_test_helpers";
import { SearchBar } from "@web/search/search_bar/search_bar";
import { browser } from "@web/core/browser/browser";
import { Domain } from "@web/core/domain";

// TODO JESC mount a simpler list and check on RPC

class PurchaseOrder extends models.Model {
    _name = "purchase.order";
    name = fields.Char();
    state = fields.Selection({
        selection: [
            ["draft", "RFQ"],
            ["sent", "RFQ Sent"],
        ],
    });
    partner_id = fields.Many2one({ relation: "res.partner" });
    date_order = fields.Date();
    _records = [
        { id: 1, name: "PO1", state: "draft", partner_id: 1, date_order: "2024-01-05" },
        { id: 2, name: "PO2", state: "sent", partner_id: 1, date_order: "2025-01-12" },
        { id: 3, name: "PO3", state: "sent", partner_id: 1, date_order: "2025-02-02" },
    ];
}

class ResPartner extends models.Model {
    _name = "res.partner";
    name = fields.Char();
    _records = [
        { id: 1, name: "Vendor A" },
        { id: 2, name: "Vendor B" },
    ];
}

defineModels({ PurchaseOrder, ResPartner });

test("URL with single filter", async () => {
    browser.location.href = "odoo/purchase?domain=0('state'*E*'sent')1"; // TODO JESC test with urlRedirect
    const searchBar = await mountWithSearch(SearchBar, {
        resModel: "purchase.order",
        searchMenuTypes: [],
        searchViewId: false,
    });

    expect(`.o_searchview .o_searchview_facet`).toHaveCount(1);
    expect(searchBar.env.searchModel.domain).toEqual([["state", "=", "sent"]]);
    const shared = searchBar.env.searchModel.getSearchItems(
        (it) => it.isActive && it.description === "Shared"
    )[0];
    expect(new Domain(shared.domain).toList()).toEqual([["state", "=", "sent"]]);

    // Removing the "Shared" filter should reset domain
    await contains(".o_facet_remove").click();
    expect(searchBar.env.searchModel.domain).toEqual([]);
});

test("URL with multiple filters", async () => {
    browser.location.href =
        "odoo/purchase?domain=0A*('state'*E*'sent')*('activity_exception_decoration'*N*False)1";
    const searchBar = await mountWithSearch(SearchBar, {
        resModel: "purchase.order",
        searchMenuTypes: [],
        searchViewId: false,
    });
    expect(`.o_searchview .o_searchview_facet`).toHaveCount(1); // We only build 1 "shared filter"
    expect(searchBar.env.searchModel.domain).toEqual([
        "&",
        ["state", "=", "sent"],
        ["activity_exception_decoration", "!=", false],
    ]);
    const shared = searchBar.env.searchModel.getSearchItems(
        (it) => it.isActive && it.description === "Shared"
    )[0];
    expect(new Domain(shared.domain).toList()).toEqual([
        "&",
        ["state", "=", "sent"],
        ["activity_exception_decoration", "!=", false],
    ]);
    // Removing the "Shared" filter should reset domain
    await contains(".o_facet_remove").click();
    expect(searchBar.env.searchModel.domain).toEqual([]);
});

test("URL with single groupBy", async () => {
    browser.location.href = "odoo/purchase?groupBys=%5B%22partner_id%22%5D";
    const searchBar = await mountWithSearch(SearchBar, {
        resModel: "purchase.order",
        searchMenuTypes: ["groupBy"],
        searchViewId: false,
    });
    expect(`.o_searchview .o_searchview_facet`).toHaveCount(1);
    expect(searchBar.env.searchModel.groupBy).toEqual(["partner_id"]);
});

test("URL with multiple groupBy", async () => {
    browser.location.href = "odoo/purchase?groupBys=0'state'*'partner_id'1";
    const searchBar = await mountWithSearch(SearchBar, {
        resModel: "purchase.order",
        searchMenuTypes: ["groupBy"],
        searchViewId: false,
    });
    expect(`.o_searchview .o_searchview_facet`).toHaveCount(1);
    expect(searchBar.env.searchModel.groupBy).toEqual(["state", "partner_id"]);
    searchBar.env.searchModel.getSearchItems((it) => it.isActive && it.description === "State")[0]; // New filter created for custom groupBy
});

test("URL groupBy with sub-items", async () => {
    browser.location.href = "/odoo/purchase?groupBys=%5B%22date_order%3Ayear%22%5D";
    const searchBar = await mountWithSearch(SearchBar, {
        resModel: "purchase.order",
        searchMenuTypes: ["groupBy"],
        searchViewId: false,
    });
    expect(searchBar.env.searchModel.groupBy).toEqual(["date_order:year"]);
});

test("URL with groupBy and orderBy", async () => {
    browser.location.href =
        "odoo/purchase?groupBys=0'partner_id'1&orderBy=02'name'4'__count'*'asc'4false31";
    const searchBar = await mountWithSearch(SearchBar, {
        resModel: "purchase.order",
        searchMenuTypes: ["groupBy"],
        searchViewId: false,
    });
    expect(`.o_searchview .o_searchview_facet`).toHaveCount(1);
    expect(`.fa-sort-numeric-desc`).toHaveCount(1); // OrderBy desc icon
    expect(searchBar.env.searchModel.groupBy).toEqual(["partner_id"]);
    expect(searchBar.env.searchModel.orderBy).toEqual([{ asc: false, name: "__count" }]);
    searchBar.env.searchModel.getSearchItems((it) => it.isActive && it.description === "State")[0]; // New filter created
});

test("URL with filter + groupBy + orderBy", async () => {
    // TODO add orderBy + test encoding == decoding for test to fail if encoding changes
    const url =
        "/odoo/purchase?domain=0('state'*E*'sent')1&groupBys=0'partner_id'1&orderBy=02'name'4'__count'*'asc'4false31";
    browser.location.href = url;

    const searchBar = await mountWithSearch(SearchBar, {
        resModel: "purchase.order",
        searchMenuTypes: ["groupBy"],
        searchViewId: false,
    });
    expect(`.o_searchview .o_searchview_facet`).toHaveCount(2); // One for the shared filter and one for the groupby
    expect(searchBar.env.searchModel.domain).toEqual([["state", "=", "sent"]]);
    expect(searchBar.env.searchModel.groupBy).toEqual(["partner_id"]);
    expect(searchBar.env.searchModel._generateViewUrl("/odoo/purchase")).toEqual(
        browser.location.pathname
    );
});
