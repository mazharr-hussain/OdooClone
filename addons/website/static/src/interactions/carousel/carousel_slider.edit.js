import { CarouselSlider } from "@website/interactions/carousel/carousel_slider";
import { registry } from "@web/core/registry";

const CarouselSliderEdit = I => class extends I {
    dynamicContent = {
        ...this.dynamicContent,
        // t-on-content_changed is not working. Need to replace this code.
        _root: { "t-on-content_changed": this.onContentChanged },
    };
    // Pause carousel in edit mode.
    carouselOptions = { ride: false, pause: true };

    onContentChanged() {
        this.computeMaxHeight();
    }
};

registry
    .category("public.interactions.edit")
    .add("website.carousel_slider", {
        Interaction: CarouselSlider,
        mixin: CarouselSliderEdit,
    });
