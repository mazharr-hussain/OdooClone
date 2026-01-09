import { registry } from "@web/core/registry";
import { Interaction } from "@web/public/interaction";

export class GallerySlider001 extends Interaction {
    // TODO in master: use `.o_slideshow[data-vjs='001']`
    static selector = ".o_slideshow[data-vcss='002']";
    dynamicContent = {
        ".carousel": {
            "t-on-slide.bs.carousel": this.onSlideCarousel,
        },
        ".carousel-indicators": {
            "t-on-scroll": this.fadeIndicatorsEdges,
        },
    };

    setup() {
        this.carouselEl = this.el.classList.contains("carousel")
            ? this.el
            : this.el.querySelector(".carousel");
        this.indicatorsWrapperEl = this.carouselEl?.querySelector(".carousel-indicators");

        if (this.indicatorsWrapperEl) {
            this.indicatorEls = this.indicatorsWrapperEl.querySelectorAll("[data-bs-slide-to]");
            this.fadeIndicatorsEdges();
        }
    }
    /**
     * Add a fading effect on both sides of the indicators container, to hint
     * that it is scrollable and that there are more items.
     */
    fadeIndicatorsEdges() {
        const containerRect = this.indicatorsWrapperEl.getBoundingClientRect();
        const indicatorsNumber = this.indicatorEls.length - 1;
        const firstIndicatorRect = this.indicatorEls.item(0).getBoundingClientRect();
        const lastIndicatorRect = this.indicatorEls.item(indicatorsNumber).getBoundingClientRect();
        const isRtl = this.el.closest(".o_rtl, [dir='rtl']");
        const leftmostIndicatorRect = isRtl ? lastIndicatorRect : firstIndicatorRect;
        const rightmostIndicatorRect = isRtl ? firstIndicatorRect : lastIndicatorRect;

        const canScrollLeft = leftmostIndicatorRect.left < containerRect.left;
        const canScrollRight = rightmostIndicatorRect.right > containerRect.right;
        this.indicatorsWrapperEl.classList.toggle("o-faded", canScrollLeft || canScrollRight);
        this.indicatorsWrapperEl.classList.toggle("left", canScrollLeft);
        this.indicatorsWrapperEl.classList.toggle("right", canScrollRight);
    }

    onSlideCarousel(ev) {
        if (this.indicatorEls) {
            const nextActiveIndicatorEl = this.indicatorEls.item(ev.to);
            // Scroll the indicators to center the active one.
            this.indicatorsWrapperEl.scrollTo({
                left:
                    nextActiveIndicatorEl.offsetLeft +
                    nextActiveIndicatorEl.offsetWidth / 2 -
                    this.indicatorsWrapperEl.offsetWidth / 2,
                behavior: "smooth",
            });
        }
    }
}

registry.category("public.interactions").add("website.gallery_slider_001", GallerySlider001);
