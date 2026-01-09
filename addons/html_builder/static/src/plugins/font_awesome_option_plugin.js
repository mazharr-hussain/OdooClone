import { BaseOptionComponent } from "@html_builder/core/utils";
import { Plugin } from "@html_editor/plugin";
import { registry } from "@web/core/registry";
import { BorderConfigurator } from "./border_configurator_option";
import { ShadowOption } from "./shadow_option";
import { FONT_AWESOME } from "@html_builder/utils/option_sequence";
import { ClassAction } from "@html_builder/core/core_builder_action_plugin";
import { withSequence } from "@html_editor/utils/resource";

export class FontAwesomeOptionComponent extends BaseOptionComponent {
    static template = "html_builder.FontAwesomeOption";
    static selector = "span.fa, i.fa, .social_media_img";
    static exclude = "[data-oe-xpath], [data-oe-type='image'] > img";
    static name = "fontAwesomeOption";
    static components = { BorderConfigurator, ShadowOption };
}

export class FontAwesomeOptionPlugin extends Plugin {
    static id = "fontAwesomeOption";
    resources = {
        builder_options: [withSequence(FONT_AWESOME, FontAwesomeOptionComponent)],
        builder_actions: {
            FaResizeAction,
        },
    };
}

export class FaResizeAction extends ClassAction {
    static id = "faResize";
    apply(context) {
        const { editingElement } = context;
        editingElement.classList.remove("fa-1x", "fa-lg");
        super.apply(context);
    }
}

registry.category("builder-plugins").add(FontAwesomeOptionPlugin.id, FontAwesomeOptionPlugin);
