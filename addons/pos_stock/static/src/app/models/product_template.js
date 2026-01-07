import { patch } from "@web/core/utils/patch";

import { ProductInfoBanner } from "@point_of_sale/app/models/product_template"

patch(ProductInfoBanner.prototype,{

    isAllowOnlyOneLot() {
        const isAllowOnlyOneLot = super.isAllowOnlyOneLot()
        return isAllowOnlyOneLot || this.tracking === "lot";
    },

    isTracked() {
        const pickingType = this.models["stock.picking.type"].readAll()[0];

        return (
            ["serial", "lot"].includes(this.tracking) &&
            (pickingType.use_create_lots || pickingType.use_existing_lots)
        );
    }
})
