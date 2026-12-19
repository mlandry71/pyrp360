import json
from pathlib import Path

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView


class PyRP360App(App):

    def build(self):
        self.effects = json.loads(
            Path(__file__).with_name("presets.json").read_text()
        )

        root = BoxLayout(
            orientation="vertical",
            padding=10,
            spacing=8
        )

        root.add_widget(Label(
            text="PyRP360 Effect Library",
            font_size="23sp",
            size_hint_y=None,
            height=55
        ))

        self.details = Label(
            text="Select an effect to view its parameters.",
            size_hint_y=None,
            halign="left",
            valign="top"
        )
        self.details.bind(
            width=lambda obj, value:
            setattr(obj, "text_size", (value, None))
        )

        scroll = ScrollView()

        effect_list = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=4
        )
        effect_list.bind(
            minimum_height=effect_list.setter("height")
        )

        for name in sorted(self.effects):
            button = Button(
                text=name,
                size_hint_y=None,
                height=48
            )
            button.bind(
                on_release=lambda btn, n=name:
                self.show_effect(n)
            )
            effect_list.add_widget(button)

        scroll.add_widget(effect_list)

        root.add_widget(scroll)
        root.add_widget(self.details)

        return root

    def show_effect(self, name):
        params = self.effects[name]
        lines = [name, ""]

        for param, info in params.items():
            if info["TYPE"] == "list":
                values = [
                    info[str(i)]
                    for i in range(info["SIZE"])
                ]
                description = ", ".join(values)
            else:
                description = (
                    f'{info["MIN"]} to {info["MAX"]} '
                    f'{info.get("UNIT", "")}'
                )

            lines.append(f"{param}: {description}")

        self.details.text = "\n".join(lines)


if __name__ == "__main__":
    PyRP360App().run()
