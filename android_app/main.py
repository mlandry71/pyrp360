
import json
from pathlib import Path

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput


class PyRP360App(App):

    def build(self):
        self.effects = json.loads(
            Path(__file__).with_name("presets.json").read_text()
        )

        self.effect_values = {}
        self.selected_values = {}
        self.active_effect_name = None

        self.settings_file = (
            Path(self.user_data_dir) / "effect_settings.json"
        )

        self.presets_file = (
            Path(self.user_data_dir) / "named_presets.json"
        )

        self.settings_file.parent.mkdir(
            parents=True, exist_ok=True
        )

        self.effect_values = self.read_json(
            self.settings_file, {}
        )

        self.named_presets = self.read_json(
            self.presets_file, {}
        )

        root = BoxLayout(
            orientation="vertical",
            padding=(10, dp(40), 10, 10),
            spacing=6
        )

        # Header: title on its own row
        header = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=100,
            spacing=4
        )

        header.add_widget(Label(
            text="PyRP360",
            font_size="23sp",
            size_hint_y=None,
            height=48
        ))

        # Save and Presets buttons on separate row
        action_row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=48,
            spacing=10
        )

        save_button = Button(text="Save")
        save_button.bind(
            on_release=lambda btn: self.save_preset_popup()
        )

        manage_button = Button(text="Presets")
        manage_button.bind(
            on_release=lambda btn: self.manage_presets_popup()
        )

        action_row.add_widget(save_button)
        action_row.add_widget(manage_button)

        header.add_widget(action_row)
        root.add_widget(header)

        effect_scroll = ScrollView(size_hint_y=0.42)

        effect_list = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=3
        )

        effect_list.bind(
            minimum_height=effect_list.setter("height")
        )

        for name in sorted(self.effects):
            button = Button(
                text=name,
                size_hint_y=None,
                height=42
            )

            button.bind(
                on_release=lambda btn, n=name:
                self.show_effect(n)
            )

            effect_list.add_widget(button)

        effect_scroll.add_widget(effect_list)
        root.add_widget(effect_scroll)

        self.details = BoxLayout(
            orientation="vertical",
            size_hint_y=0.58,
            spacing=6
        )

        self.details.add_widget(Label(
            text="Select an effect above.",
            size_hint_y=None,
            height=35
        ))

        root.add_widget(self.details)

        return root

    def read_json(self, path, default):
        try:
            if path.exists():
                return json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            pass
        return default

    def save_settings(self):
        try:
            self.settings_file.write_text(
                json.dumps(self.effect_values, indent=2)
            )
        except OSError:
            pass

    def save_named_presets(self):
        try:
            self.presets_file.write_text(
                json.dumps(self.named_presets, indent=2)
            )
        except OSError:
            pass

    def save_preset_popup(self):

        content = BoxLayout(
            orientation="vertical",
            padding=10,
            spacing=10
        )

        content.add_widget(Label(
            text="Enter a name for this preset:"
        ))

        name_input = TextInput(
            hint_text="My Preset",
            multiline=False,
            size_hint_y=None,
            height=48
        )

        content.add_widget(name_input)

        message = Label(
            text="",
            size_hint_y=None,
            height=30
        )
        content.add_widget(message)

        buttons = BoxLayout(
            size_hint_y=None,
            height=48,
            spacing=8
        )

        popup = Popup(
            title="Save Preset",
            content=content,
            size_hint=(0.9, 0.45)
        )

        save_button = Button(text="Save")
        cancel_button = Button(text="Cancel")

        def save_preset(instance):
            name = name_input.text.strip()

            if not name:
                message.text = "Please enter a name."
                return

            self.named_presets[name] = json.loads(
                json.dumps(self.effect_values)
            )

            self.save_named_presets()
            popup.dismiss()

        save_button.bind(on_release=save_preset)
        cancel_button.bind(
            on_release=lambda instance: popup.dismiss()
        )

        buttons.add_widget(save_button)
        buttons.add_widget(cancel_button)
        content.add_widget(buttons)

        popup.open()

    def manage_presets_popup(self):

        content = BoxLayout(
            orientation="vertical",
            padding=10,
            spacing=10
        )

        names = sorted(self.named_presets)

        if not names:
            content.add_widget(Label(
                text="No saved presets yet."
            ))

            close_button = Button(
                text="Close",
                size_hint_y=None,
                height=48
            )
            content.add_widget(close_button)

            popup = Popup(
                title="My Presets",
                content=content,
                size_hint=(0.9, 0.4)
            )

            close_button.bind(
                on_release=lambda instance: popup.dismiss()
            )

            popup.open()
            return

        content.add_widget(Label(
            text="Select a saved preset:"
        ))

        preset_spinner = Spinner(
            text=names[0],
            values=names,
            size_hint_y=None,
            height=48
        )

        content.add_widget(preset_spinner)

        buttons = BoxLayout(
            size_hint_y=None,
            height=48,
            spacing=6
        )

        popup = Popup(
            title="My Presets",
            content=content,
            size_hint=(0.9, 0.45)
        )

        load_button = Button(text="Load")
        delete_button = Button(text="Delete")
        close_button = Button(text="Close")

        def load_preset(instance):
            name = preset_spinner.text

            if name not in self.named_presets:
                return

            self.effect_values = json.loads(
                json.dumps(self.named_presets[name])
            )

            self.save_settings()

            if self.active_effect_name:
                self.show_effect(self.active_effect_name)

            popup.dismiss()

        def delete_preset(instance):
            name = preset_spinner.text

            if name in self.named_presets:
                del self.named_presets[name]
                self.save_named_presets()

            popup.dismiss()

        load_button.bind(on_release=load_preset)
        delete_button.bind(on_release=delete_preset)
        close_button.bind(
            on_release=lambda instance: popup.dismiss()
        )

        buttons.add_widget(load_button)
        buttons.add_widget(delete_button)
        buttons.add_widget(close_button)

        content.add_widget(buttons)

        popup.open()

    def show_effect(self, name):

        self.active_effect_name = name
        self.details.clear_widgets()

        self.selected_values = self.effect_values.setdefault(
            name, {}
        )

        values_store = self.selected_values

        self.details.add_widget(Label(
            text=name,
            font_size="19sp",
            size_hint_y=None,
            height=35
        ))

        scroll = ScrollView(scroll_distance=40)

        controls = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=10,
            padding=5
        )

        controls.bind(
            minimum_height=controls.setter("height")
        )

        for param, info in self.effects[name].items():

            kind = info["TYPE"]

            if kind == "list":

                values = [
                    info[str(i)]
                    for i in range(info["SIZE"])
                ]

                if values_store.get(param) not in values:
                    values_store[param] = values[0]

                row = BoxLayout(
                    orientation="vertical",
                    size_hint_y=None,
                    height=85
                )

                row.add_widget(Label(
                    text=param,
                    size_hint_y=None,
                    height=30
                ))

                spinner = Spinner(
                    text=values_store[param],
                    values=values,
                    size_hint_y=None,
                    height=48
                )

                def update_spinner(
                    widget, value,
                    p=param, store=values_store
                ):
                    store[p] = value
                    self.save_settings()

                spinner.bind(text=update_spinner)

                row.add_widget(spinner)
                controls.add_widget(row)

            elif kind in ("integer", "float"):

                minimum = info["MIN"]
                maximum = info["MAX"]

                step = 1 if kind == "integer" else 0.1

                if kind == "integer":
                    default = int(round(
                        (minimum + maximum) / 2
                    ))
                else:
                    default = round(
                        (minimum + maximum) / 2, 1
                    )

                try:
                    initial = values_store.get(param, default)
                    initial = max(minimum, min(maximum, initial))

                    if kind == "integer":
                        initial = int(round(initial))
                    else:
                        initial = round(initial, 1)

                except (TypeError, ValueError):
                    initial = default

                values_store[param] = initial

                row = BoxLayout(
                    orientation="vertical",
                    size_hint_y=None,
                    height=85
                )

                unit = info.get("UNIT", "")

                value_label = Label(
                    text=f"{param}: {initial} {unit}",
                    size_hint_y=None,
                    height=30
                )

                slider = Slider(
                    min=minimum,
                    max=maximum,
                    value=initial,
                    step=step,
                    size_hint_y=None,
                    height=65,
                    sensitivity="all"
                )

                def update_value(
                    widget,
                    value,
                    p=param,
                    label=value_label,
                    t=kind,
                    u=unit,
                    store=values_store
                ):

                    if t == "integer":
                        value = int(round(value))
                    else:
                        value = round(value, 1)

                    store[p] = value
                    label.text = f"{p}: {value} {u}"

                    self.save_settings()

                slider.bind(value=update_value)

                row.add_widget(value_label)
                row.add_widget(slider)

                controls.add_widget(row)

            else:

                controls.add_widget(Label(
                    text=f"{param}: Not adjustable",
                    size_hint_y=None,
                    height=35
                ))

        scroll.add_widget(controls)
        self.details.add_widget(scroll)


if __name__ == "__main__":
    PyRP360App().run()
