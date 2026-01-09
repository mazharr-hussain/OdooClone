import { useState } from '@odoo/owl';
import { patch } from '@web/core/utils/patch';
import { SelectMenu } from '@web/core/select_menu/select_menu';
import { _t } from '@web/core/l10n/translation';

import {
    LocationSelectorDialog
} from '@delivery/js/location_selector/location_selector_dialog/location_selector_dialog';

patch(LocationSelectorDialog, {
    components: {
        ...LocationSelectorDialog.components,
        SelectMenu,
    },
    props: {
        ...LocationSelectorDialog.props,
        productId: { type: Number, optional: true },
        isProductPage: { type: Boolean, optional: true },
        uomId: { type: Number, optional: true },
        countryCode: { type: String, optional: true},
        deliveryMethodId: Number,
        deliveryMethodType: String,
    },
});

patch(LocationSelectorDialog.prototype, {
    setup() {
        super.setup();
        if (this.isClickAndCollect) {
            this.state = useState({
                ...this.state,
                countries: [],
                selectedCountryData: {},
            });
        }
    },

    /**
     * Check if delivery type is click & collect
     *
     */
    get isClickAndCollect() {
        return this.props.deliveryMethodType === 'in_store';
    },

    _getLocationsParams() {
        let params = super._getLocationsParams(...arguments);
        if (this.props.isProductPage) {
            params.product_id = this.props.productId;
            params.uom_id = this.props.uomId;
        }
        if (this.isClickAndCollect) {
            params.country_code = this.state.selectedCountryData.code ?? this.props.countryCode;
        }
        return params;
    },

    /**
     * Check if country was changed for click and collect in checkout page.
     *
     * @return {Boolean} Whether we need to show tax recomputation warning.
     */
    get taxRecomputationWarning() {
        if (
            this.isClickAndCollect &&
            !this.props.isProductPage &&
            this.props.countryCode !== this.state.selectedCountryData.code
        )
            return _t("This address may require to recompute taxes.");
        return "";
    },

    /**
     * Set the selectedCountry in the state.
     *
     * @param {Object} countryData - The data (image_url, code, name) of the selected country.
     *
     * @returns {void}
     */
    setSelectedCountry(countryData) {
        this.state.selectedCountryData = countryData;
        this._selectLocation();
    },

    /**
     * Filter locations by selected country.
     *
     * @override method from `@delivery/static/src/js/location_selector_dialog`
     */
    get locations() {
        if (this.isClickAndCollect && this.state.selectedCountryData.code) {
            return this.state.locations.filter(
                (l) => l.country_code === this.state.selectedCountryData.code
            );
        }
        return super.locations;
    },

    /**
     * Set the countries on the location selector and set the first one as selected country if
     * no country was selected previously.
     *
     * @override method from `@delivery/static/src/js/location_selector_dialog`
     */
    _updateLocations(locations) {
        if (!this.isClickAndCollect) {
            return super._updateLocations(...arguments);
        }
        this.state.locations = locations.pickup_location_data;
        this.state.countries = locations.country_data;
        if (this.state.countries && !this.state.selectedCountryData.code) {
            this.state.selectedCountryData = this.props.countryCode ? this.state.countries.find(
                (country) => country.value.code === this.props.countryCode
            ).value : this.state.countries[0].value;
        }
    },
});
