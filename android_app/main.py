from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label


class PyRP360App(App):
    def build(self):
        layout = BoxLayout(
            orientation="vertical",
            padding=20,
            spacing=10
        )

        layout.add_widget(
            Label(
                text="PyRP360 Android",
                font_size="24sp"
            )
        )

        layout.add_widget(
            Label(
                text="Android app setup started."
            )
        )

        return layout


if __name__ == "__main__":
    PyRP360App().run()
