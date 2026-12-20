
import json
from pathlib import Path

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner


class PyRP360App(App):

    def build(self):
        self.effects = json.loads(
            Path(__file__).with_name("presets.json").read_text()
        )

        # Store settings separately for each effect
        self.effect_values = {}
        self.selected_values = {}

        root = BoxLayout(
            orientation="vertical",
            padding=10,
            spacing=6
        )

        root.add_widget(Label(
            text="PyRP360 Effect Library",
            font_size="23sp",
            size_hint_y=None,
            height=45
        ))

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

    def show_effect(self, name):

        self.details.clear_widgets()

        # Restore saved values or create storage for this effect
        self.selected_values = self.effect_values.setdefault(
            name, {}
        )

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

            # Dropdown parameters
            if kind == "list":

                values = [
                    info[str(i)]
                    for i in range(info["SIZE"])
                ]

                self.selected_values.setdefault(
                    param, values[0]
                )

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
                    text=self.selected_values[param],
                    values=values,
                    size_hint_y=None,
                    height=48
                )

                spinner.bind(
                    text=lambda widget, value, p=param:
                    self.selected_values.update({p: value})
                )

                row.add_widget(spinner)
                controls.add_widget(row)

            # Numeric parameters
            elif kind in ("integer", "float"):

                minimum = info["MIN"]
                maximum = info["MAX"]

                step = 1 if kind == "integer" else 0.1

                if kind == "integer":
                    initial = int(round(
                        (minimum + maximum) / 2
                    ))
                else:
                    initial = round(
                        (minimum + maximum) / 2, 1
                    )

                # Restore saved value or use midpoint
                self.selected_values.setdefault(
                    param, initial
                )

                initial = self.selected_values[param]

                row = BoxLayout(
                    orientation="vertical",
                    size_hint_y=None,
                    height=85
                )

                value_label = Label(
                    text=(
                        f"{param}: {initial} "
                        f"{info.get('UNIT', '')}"
                    ),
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
                    unit=info.get("UNIT", "")
                ):

                    if t == "integer":
                        value = int(round(value))
                    else:
                        value = round(value, 1)

                    self.selected_values[p] = value

                    label.text = f"{p}: {value} {unit}"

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
