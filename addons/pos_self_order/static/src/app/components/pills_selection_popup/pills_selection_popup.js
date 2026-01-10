import { Component, useRef, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";

/**
 * PillsSelectionPopup component
 *
 * @props options: {
 *   categories: {[id: string]: { id: string, name: string }},
 *   options: {[categoryId: string]: { id: number, name: string }[] }
 * }
 */
export class PillsSelectionPopup extends Component {
    static template = "pos_self_order.PillsSelectionPopup";
    static components = { Dialog };
    static props = {
        options: Object,
        title: String,
        subtitle: String,
        close: Function,
        getPayload: Function,
    };

    setup() {
        this.selfOrder = useService("self_order");
        this.optionContainerRef = useRef("option-container");
        this.state = useState({
            selectedCategoryId: this.categories.length > 0 ? this.categories[0].id : null,
            selectedOptionId: null,
        });
    }

    get categories() {
        return Object.values(this.props.options.categories);
    }

    get getSelectedCategorySubCategories() {
        const categoryId = this.state.selectedCategoryId;
        const category = this.props.options.categories[categoryId];
        return category ? Object.values(category.subCategories) : [];
    }

    get getSelectedCategoryOptions() {
        return this.props.options.options[this.state.selectedCategoryId] || [];
    }

    confirmSelection() {
        this.props.getPayload(this.state.selectedOptionId);
        this.props.close();
    }

    selectOption(optionId) {
        this.state.selectedOptionId = optionId;
    }

    selectCategory(categId) {
        this.state.selectedCategoryId = categId;
        this.state.selectedOptionId = null;
    }
}
