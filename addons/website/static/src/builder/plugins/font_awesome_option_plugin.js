import { Plugin } from "@html_editor/plugin";
import { registry } from "@web/core/registry";
import { withSequence } from "@html_editor/utils/resource";
import { after, FONT_AWESOME } from "@html_builder/utils/option_sequence";
import { BaseOptionComponent, useDomState } from "@html_builder/core/utils";
import { BorderConfigurator } from "@html_builder/plugins/border_configurator_option";
import { FontAwesomeOptionComponent } from "@html_builder/plugins/font_awesome_option_plugin";
import { socialMediaElementsSelector } from "@html_builder/plugins/image/replace_media_option";
import { patch } from "@web/core/utils/patch";

class FontAwesomeOptionPlugin extends Plugin {
    static id = "fontAwesomeOptionPlugin";
    /** @type {import("plugins").WebsiteResources} */
    resources = {
        builder_options: [withSequence(after(FONT_AWESOME), FontAwesomeStyleOption)],
    };
}

export class FontAwesomeStyleOption extends BaseOptionComponent {
    static template = "website.FontAwesomeStyleOption";
    static selector = "span.fa, i.fa, .social_media_img";
    static exclude = `[data-oe-type='image'] > img, [data-oe-xpath], ${socialMediaElementsSelector}`;
    static name = "fontAwesomeStyleOption";
}

patch(FontAwesomeOptionComponent.prototype, {
    components: { ...FontAwesomeOptionComponent.components, BorderConfigurator },
    setup() {
        super.setup();
        this.state = useDomState((editingElement) => {
            const hasRestrictedClass =
                editingElement.closest(".s_social_media") || editingElement.closest(".s_share");
            return {
                showBackground: !hasRestrictedClass,
                showBorder: !hasRestrictedClass,
                showSize: !hasRestrictedClass,
            };
        });
    },
});

registry.category("website-plugins").add(FontAwesomeOptionPlugin.id, FontAwesomeOptionPlugin);
