import json
import time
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

from usb4a import usb
from usbserial4a.serial4a import get_serial_port


class PyRP360App(App):

    def build(self):
        self.effects = json.loads(
            Path(__file__).with_name("presets.json").read_text()
        )

        self.effect_values = {}
        self.selected_values = {}
        self.active_effect_name = None
        self.imported_preset = None
        self.imported_enabled = {}

        self.settings_file = (
            Path(self.user_data_dir) / "effect_settings.json"
        )
        self.enabled_file = (
            Path(self.user_data_dir) / "effect_enabled.json"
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
        self.imported_enabled = self.read_json(
            self.enabled_file, {}
        )
        self.named_presets = self.read_json(
            self.presets_file, {}
        )

        root = BoxLayout(
            orientation="vertical",
            padding=dp(8),
            spacing=dp(5)
        )
        header = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(170),
            spacing=dp(4)
        )
        header.add_widget(Label(
            text="PyRP360",
            font_size="24sp",
            bold=True,
            size_hint_y=None,
            height=dp(34)
        ))

        def make_action_row(left_text, left_action, right_text, right_action):
            row = BoxLayout(
                orientation="horizontal",
                size_hint_y=None,
                height=dp(40),
                spacing=dp(5)
            )
            for label, action in ((left_text, left_action), (right_text, right_action)):
                button = Button(
                    text=label,
                    font_size="14sp",
                    background_normal="",
                    background_color=(0.20, 0.30, 0.43, 1)
                )
                button.bind(on_release=lambda btn, fn=action: fn())
                row.add_widget(button)
            return row

        header.add_widget(make_action_row(
            "Save Preset", self.save_preset_popup,
            "My Presets", self.manage_presets_popup
        ))
        header.add_widget(make_action_row(
            "Import Preset", self.import_sample_preset,
            "USB / Pedal", self.check_usb_device
        ))
        header.add_widget(make_action_row(
            "Send to Pedal", self.send_preset_confirmation,
            "Save to User Slot", self.save_to_slot_confirmation
        ))
        root.add_widget(header)

        category_heading = Label(
            text="EFFECT CATEGORIES — tap a heading to expand or collapse",
            font_size="14sp",
            size_hint_y=None,
            height=dp(42),
            halign="center",
            valign="middle"
        )
        category_heading.bind(
            width=lambda instance, width: setattr(
                instance, "text_size", (width, None)
            )
        )
        root.add_widget(category_heading)

        category_scroll = ScrollView(
            do_scroll_x=False,
            do_scroll_y=True,
            size_hint_y=0.46,
            scroll_distance=dp(15),
            bar_width=dp(5)
        )
        effect_list = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(4),
            padding=(dp(2), dp(2))
        )
        effect_list.bind(minimum_height=effect_list.setter("height"))
        self.effect_buttons = {}
        category_names = {
            "amp": "Amplifier", "cmpr": "Compressor",
            "dist": "Distortion", "dly": "Delay",
            "eq": "Equalizer", "gate": "Gate",
            "mod": "Modulation", "rvb": "Reverb",
            "vol": "Volume", "wah": "Wah",
        }
        grouped_effects = {}
        for effect_name in sorted(self.effects):
            category = effect_name.split(".", 1)[0]
            grouped_effects.setdefault(category, []).append(effect_name)

        for category in sorted(
            grouped_effects,
            key=lambda item: category_names.get(item, item.upper())
        ):
            effects_in_category = grouped_effects[category]
            category_title = category_names.get(category, category.upper())
            category_button = Button(
                text=f"+  {category_title} ({len(effects_in_category)})",
                size_hint_y=None,
                height=dp(48),
                font_size="17sp",
                bold=True,
                background_normal="",
                background_color=(0.18, 0.25, 0.36, 1)
            )
            effects_box = BoxLayout(
                orientation="vertical",
                size_hint_y=None,
                height=0,
                spacing=dp(4),
                padding=(dp(5), dp(3))
            )

            expanded = {"value": False}

            def update_effects_height(
                inner, minimum_height, state=expanded
            ):
                if state["value"]:
                    inner.height = minimum_height

            effects_box.bind(
                minimum_height=update_effects_height
            )

            def toggle_category(
                button, inner=effects_box, state=expanded,
                title=category_title, count=len(effects_in_category)
            ):
                if not state["value"]:
                    state["value"] = True
                    inner.height = inner.minimum_height
                    button.text = f"-  {title} ({count})"
                else:
                    state["value"] = False
                    inner.height = 0
                    button.text = f"+  {title} ({count})"

            category_button.bind(on_release=toggle_category)
            effect_list.add_widget(category_button)
            for name in effects_in_category:
                effect_button = Button(
                    text=name,
                    size_hint_y=None,
                    height=dp(46),
                    font_size="15sp",
                    halign="left",
                    padding=(dp(12), 0),
                    background_normal="",
                    background_color=(0.16, 0.17, 0.20, 1)
                )
                effect_button.bind(
                    on_release=lambda btn, n=name: self.show_effect(n)
                )
                self.effect_buttons[name] = effect_button
                effects_box.add_widget(effect_button)
            effect_list.add_widget(effects_box)

        self.refresh_effect_buttons()
        category_scroll.add_widget(effect_list)
        root.add_widget(category_scroll)

        selected_heading = Label(
            text="SELECTED EFFECT — adjust its settings here",
            font_size="14sp",
            size_hint_y=None,
            height=dp(42),
            halign="center",
            valign="middle"
        )
        selected_heading.bind(
            width=lambda instance, width: setattr(
                instance, "text_size", (width, None)
            )
        )
        root.add_widget(selected_heading)
        details_scroll = ScrollView(
            do_scroll_x=False,
            do_scroll_y=True,
            size_hint_y=0.54,
            scroll_distance=dp(15),
            bar_width=dp(5)
        )
        self.details = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(7),
            padding=(dp(4), dp(4))
        )
        self.details.bind(minimum_height=self.details.setter("height"))
        self.details.add_widget(Label(
            text="Choose a category above, then tap an effect. Its controls will appear here.",
            font_size="16sp",
            size_hint_y=None,
            height=dp(65)
        ))
        details_scroll.add_widget(self.details)
        root.add_widget(details_scroll)
        return root

    def check_usb_device(self):
        """Display Android's USB device list and identify the RP360."""
        try:
            devices = usb.get_usb_device_list()
        except Exception as error:
            self.show_message(
                "USB Check",
                f"Could not access Android USB devices:\n{error}"
            )
            return

        if len(devices) == 0:
            self.show_message(
                "USB Device List",
                "Android reports zero connected USB devices.\n\n"
                "This means the app cannot currently see the OTG device."
            )
            return

        device_lines = []
        pedal = None

        for device in devices:
            try:
                vendor_id = int(device.getVendorId())
                product_id = int(device.getProductId())
                product_name = str(
                    device.getProductName() or "Unknown device"
                )
                manufacturer = str(
                    device.getManufacturerName() or "Unknown manufacturer"
                )

                device_lines.append(
                    f"{product_name}\n"
                    f"{manufacturer}\n"
                    f"Vendor ID: 0x{vendor_id:04X}\n"
                    f"Product ID: 0x{product_id:04X}"
                )

                # Correct RP360 USB identification
                if vendor_id == 0x1210 and product_id == 0x0032:
                    pedal = device

            except Exception as error:
                device_lines.append(
                    f"Could not read one USB device: {error}"
                )

        if pedal is None:
            self.show_message(
                "USB Devices Found",
                "Android reports these USB devices, but the RP360 "
                "ID was not in the list:\n\n"
                + "\n\n".join(device_lines)
            )
            return

        try:
            product_name = str(
                pedal.getProductName() or "DigiTech RP360"
            )
            device_name = str(pedal.getDeviceName())

            if usb.has_usb_permission(pedal):
                self.test_usb_serial(device_name, product_name)
            else:
                usb.request_usb_permission(pedal)
                self.show_message(
                    "RP360 Detected",
                    f"{product_name} detected.\n"
                    "Android has been asked to grant USB access. "
                    "Allow the permission prompt if it appears, "
                    "then tap USB again."
                )
        except Exception as error:
            self.show_message(
                "USB Check",
                f"RP360 detected, but permission check failed:\n{error}"
            )

    def test_usb_serial(self, device_name, product_name):
        """Run the original read-only startup sequence and request the active preset."""
        serial_port = None

        def collect_response(port, total_timeout=4.0, quiet_period=0.3):
            received = bytearray()
            deadline = time.time() + total_timeout
            last_byte_time = None

            while time.time() < deadline:
                waiting = port.in_waiting
                if waiting > 0:
                    chunk = port.read(waiting)
                    if chunk:
                        received.extend(chunk)
                        last_byte_time = time.time()
                elif received and last_byte_time is not None:
                    if time.time() - last_byte_time >= quiet_period:
                        break
                time.sleep(0.02)

            return bytes(received)

        def send_and_read(port, command, label):
            written = port.write(command)
            time.sleep(0.5)
            response = collect_response(port)
            return written, response

        def describe(label, written, response):
            if response:
                preview = response[:180].decode(
                    "ISO-8859-1", errors="replace"
                )
                return (
                    f"{label}: sent {written}, received {len(response)} bytes\n"
                    f"HEX: {response[:100].hex(' ').upper()}\n"
                    f"TEXT: {preview}"
                )
            return f"{label}: sent {written}, NO RESPONSE"

        try:
            serial_port = get_serial_port(
                device_name,
                baudrate=115200,
                timeout=0.0
            )

            if not serial_port.is_open:
                self.show_message(
                    "RP360 Read Test",
                    "Android sees the RP360, but the serial port did not open."
                )
                return

            time.sleep(1.0)
            serial_port.reset_input_buffer()

            results = []

            # Match the original Linux PyRP360 startup order and command IDs.
            startup_commands = [
                ("STATE", bytes.fromhex(
                    "55 16 00 43 00 00 00 00"
                ) + b'["rp",0,"STATE"]'),
                ("VERSION", b'["rp",1,"VERSION"]'),
                ("SBS", b'["sbs",2,"",1]'),
                ("SYNC", b'["rp",3,"system/SYNC"]'),
            ]

            for label, command in startup_commands:
                written, response = send_and_read(
                    serial_port, command, label
                )
                results.append(describe(label, written, response))

            # Read-only active-preset retrieval, matching Device.get_active_preset()
            # in the original Linux project. This does not change the pedal.
            preset_commands = [
                ("PRESET request", b'["rc",4,"preset"]'),
                ("PRESET chunk 2", bytes.fromhex(
                    "55 06 00 02 00 72 00 42 44"
                )),
                ("PRESET chunk 3", bytes.fromhex(
                    "55 06 00 02 00 73 00 42 43"
                )),
            ]

            preset_responses = []
            for label, command in preset_commands:
                written, response = send_and_read(
                    serial_port, command, label
                )
                preset_responses.append(response)
                results.append(describe(label, written, response))

            total_preset_bytes = sum(len(item) for item in preset_responses)
            results.append(
                f"\nACTIVE PRESET READ: received {total_preset_bytes} "
                "total bytes across the three preset responses."
            )

            # A shorter preset may finish in response 2. The original
            # Linux driver stops reading once it sees the closing JSON bracket,
            # so response 3 can legitimately be empty.
            preset_parts = []

            for index, response in enumerate(preset_responses):
                if not response:
                    continue

                if index == 2:
                    # The third USB frame has a different header length
                    # depending on the frame's second byte.
                    frame_start = (
                        8 if len(response) > 1 and response[1] != 0 else 10
                    )
                else:
                    frame_start = 10

                if len(response) > frame_start:
                    preset_parts.append(response[frame_start:-1])

            preset_bytes = b"".join(preset_parts)

            json_start = preset_bytes.find(b"{")
            json_end = preset_bytes.rfind(b"]")

            if json_start >= 0 and json_end > json_start:
                json_bytes = preset_bytes[json_start:json_end]

                try:
                    preset_data = json.loads(
                        json_bytes.decode("utf-8")
                    )

                    if (
                        isinstance(preset_data, dict)
                        and isinstance(preset_data.get("preset"), dict)
                    ):
                        # Display the preset returned by the pedal.
                        self.display_imported_preset(preset_data)
                        return

                    results.append(
                        "\nPRESET DECODE: JSON was received, but "
                        "it did not contain a valid preset object."
                    )

                except (UnicodeDecodeError, json.JSONDecodeError) as error:
                    results.append(
                        f"\nPRESET DECODE FAILED: {error}"
                    )
            else:
                results.append(
                    "\nPRESET DECODE FAILED: Could not locate the "
                    "JSON preset data in the received USB frames."
                )

            self.show_message(
                "RP360 Active Preset Read Test",
                "\\n\\n".join(results)
            )

        except Exception as error:
            self.show_message(
                "RP360 Read Test Failed",
                f"{type(error).__name__}: {error}"
            )

        finally:
            if serial_port is not None:
                try:
                    serial_port.close()
                except Exception:
                    pass
    def send_preset_confirmation(self):
        """Confirm sending the loaded preset to the RP360's active buffer."""
        if not isinstance(self.imported_preset, dict):
            self.show_message(
                "Send to Pedal",
                "Import a preset or read one from the pedal first, then load it."
            )
            return

        content = BoxLayout(
            orientation="vertical",
            padding=10,
            spacing=10
        )
        content.add_widget(Label(
            text=(
                "Send the currently loaded preset to the RP360?\n\n"
                "This changes the active preset only. It does NOT write "
                "to permanent pedal memory."
            )
        ))

        buttons = BoxLayout(
            size_hint_y=None,
            height=48,
            spacing=8
        )
        popup = Popup(
            title="Confirm Send",
            content=content,
            size_hint=(0.9, 0.42)
        )
        send_button = Button(text="Send")
        cancel_button = Button(text="Cancel")
        send_button.bind(
            on_release=lambda btn: self._send_preset_to_pedal(popup)
        )
        cancel_button.bind(
            on_release=lambda btn: popup.dismiss()
        )
        buttons.add_widget(send_button)
        buttons.add_widget(cancel_button)
        content.add_widget(buttons)
        popup.open()

    def _send_preset_to_pedal(self, confirmation_popup):
        """Send a preset using the original PyRP360 SSC command protocol."""
        confirmation_popup.dismiss()
        serial_port = None

        def collect_response(port, total_timeout=1.5, quiet_period=0.25):
            received = bytearray()
            deadline = time.time() + total_timeout
            last_byte_time = None
            while time.time() < deadline:
                waiting = port.in_waiting
                if waiting > 0:
                    chunk = port.read(waiting)
                    if chunk:
                        received.extend(chunk)
                        last_byte_time = time.time()
                elif received and last_byte_time is not None:
                    if time.time() - last_byte_time >= quiet_period:
                        break
                time.sleep(0.02)
            return bytes(received)

        try:
            # Copy the imported/read preset; never mutate the local source.
            source = json.loads(json.dumps(self.imported_preset))
            preset_data = source.get("preset", source)
            if not isinstance(preset_data, dict):
                raise ValueError("The loaded preset data is not an object.")
            effect_chain = preset_data.get("fxc")
            if not isinstance(effect_chain, dict):
                raise ValueError("The loaded preset has no valid effect chain.")

            # Merge the current editor values and effect ON/OFF states.
            for index in range(10):
                slot = effect_chain.get(str(index))
                if not isinstance(slot, dict):
                    continue
                effect_data = slot.get("fx")
                if isinstance(effect_data, dict):
                    effect_name = effect_data.get("name")
                    parameter_data = effect_data
                else:
                    effect_name = slot.get("name")
                    parameter_data = slot
                if not effect_name:
                    continue
                for param, value in self.effect_values.get(effect_name, {}).items():
                    if param in parameter_data:
                        parameter_data[param] = value
                if "ENABLE" in slot and effect_name in self.imported_enabled:
                    slot["ENABLE"] = 1 if self.imported_enabled[effect_name] else 0

            # Locate the RP360 and obtain Android USB permission if needed.
            pedal = None
            for device in usb.get_usb_device_list():
                try:
                    if int(device.getVendorId()) == 0x1210 and int(device.getProductId()) == 0x0032:
                        pedal = device
                        break
                except Exception:
                    continue
            if pedal is None:
                raise RuntimeError("RP360 not found. Check the USB OTG connection.")
            if not usb.has_usb_permission(pedal):
                usb.request_usb_permission(pedal)
                self.show_message(
                    "USB Permission Required",
                    "Allow Android's USB permission prompt, then tap Send to Pedal again."
                )
                return

            serial_port = get_serial_port(
                str(pedal.getDeviceName()),
                baudrate=115200,
                timeout=0.0
            )
            if not serial_port.is_open:
                raise RuntimeError("The RP360 serial port could not be opened.")

            time.sleep(0.5)
            serial_port.reset_input_buffer()

            # Match the original startup sequence; the SSC command uses ID 4.
            startup_commands = [
                bytes.fromhex("55 16 00 43 00 00 00 00") + b'["rp",0,"STATE"]',
                b'["rp",1,"VERSION"]',
                b'["sbs",2,"",1]',
                b'["rp",3,"system/SYNC"]',
            ]
            for command_bytes in startup_commands:
                serial_port.write(command_bytes)
                time.sleep(0.5)
                collect_response(serial_port)

            # The pedal expects {"preset": <preset object>} inside the SSC command.
            command = (
                '["ssc", 4, "", '
                + json.dumps({"preset": preset_data}, separators=(",", ":"), ensure_ascii=True)
                + "]"
            )

            # Match the desktop driver's 249-character newline-delimited chunks.
            compact = []
            inside_quotes = False
            for character in command:
                if character == '"':
                    inside_quotes = not inside_quotes
                    compact.append(character)
                elif inside_quotes or character != " ":
                    compact.append(character)
            compact_command = "".join(compact)
            wire_data = b"".join(
                (compact_command[offset:offset + 249] + "\n").encode("utf-8")
                for offset in range(0, len(compact_command), 249)
            )

            written = serial_port.write(wire_data)
            time.sleep(0.5)
            response = collect_response(
                serial_port,
                total_timeout=5.0,
                quiet_period=0.4
            )

            if response:
                message = (
                    f"Sent {written} bytes. Pedal returned {len(response)} bytes.\n\n"
                    f"HEX: {response[:120].hex(' ').upper()}\n\n"
                    "The preset was sent to the active preset buffer only. "
                    "Permanent pedal memory was not written. Tap USB to read "
                    "the active preset back and verify it."
                )
            else:
                message = (
                    f"Sent {written} bytes, but the pedal returned no response. "
                    "Do not assume it accepted the preset. Tap USB to read "
                    "the active preset and check."
                )
            self.show_message("Send to Pedal", message)

        except Exception as error:
            self.show_message(
                "Send to Pedal Failed",
                f"{type(error).__name__}: {error}"
            )
        finally:
            if serial_port is not None:
                try:
                    serial_port.close()
                except Exception:
                    pass

    def save_to_slot_confirmation(self):
        """Let the user choose a USER memory slot before saving."""
        if not isinstance(self.imported_preset, dict):
            self.show_message(
                "Save to Pedal Memory",
                "Load or read a preset first."
            )
            return

        content = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10)
        )
        content.add_widget(Label(
            text="Choose the USER memory slot to overwrite:",
            size_hint_y=None,
            height=dp(48),
            font_size="16sp"
        ))
        slot_spinner = Spinner(
            text="54",
            values=tuple(str(number) for number in range(1, 101)),
            size_hint_y=None,
            height=dp(52),
            font_size="18sp"
        )
        content.add_widget(slot_spinner)
        buttons = BoxLayout(
            size_hint_y=None,
            height=dp(50),
            spacing=dp(8)
        )
        popup = Popup(
            title="Choose User Slot",
            content=content,
            size_hint=(0.88, 0.38)
        )
        continue_button = Button(text="Continue")
        cancel_button = Button(text="Cancel")
        continue_button.bind(
            on_release=lambda btn: self._prepare_save_to_slot(
                int(slot_spinner.text), popup
            )
        )
        cancel_button.bind(on_release=lambda btn: popup.dismiss())
        buttons.add_widget(continue_button)
        buttons.add_widget(cancel_button)
        content.add_widget(buttons)
        popup.open()

    def _prepare_save_to_slot(self, slot_number, chooser_popup):
        """Read the selected USER slot name and confirm before overwriting."""
        chooser_popup.dismiss()
        serial_port = None

        def collect_response(port, total_timeout=2.0, quiet_period=0.3):
            received = bytearray()
            deadline = time.time() + total_timeout
            last_byte_time = None
            while time.time() < deadline:
                waiting = port.in_waiting
                if waiting > 0:
                    chunk = port.read(waiting)
                    if chunk:
                        received.extend(chunk)
                        last_byte_time = time.time()
                elif received and last_byte_time is not None:
                    if time.time() - last_byte_time >= quiet_period:
                        break
                time.sleep(0.02)
            return bytes(received)

        try:
            pedal = next(
                (
                    device for device in usb.get_usb_device_list()
                    if int(device.getVendorId()) == 0x1210
                    and int(device.getProductId()) == 0x0032
                ),
                None
            )
            if pedal is None:
                raise RuntimeError("RP360 not found. Check the USB OTG connection.")
            if not usb.has_usb_permission(pedal):
                usb.request_usb_permission(pedal)
                self.show_message(
                    "USB Permission Required",
                    "Allow Android's USB prompt, then choose the slot again."
                )
                return

            serial_port = get_serial_port(
                str(pedal.getDeviceName()),
                baudrate=115200,
                timeout=0.0
            )
            if not serial_port.is_open:
                raise RuntimeError("The RP360 serial port could not be opened.")
            time.sleep(0.5)
            serial_port.reset_input_buffer()
            startup = [
                bytes.fromhex("55 16 00 43 00 00 00 00") + b'["rp",0,"STATE"]',
                b'["rp",1,"VERSION"]',
                b'["sbs",2,"",1]',
                b'["rp",3,"system/SYNC"]',
            ]
            for command in startup:
                serial_port.write(command)
                time.sleep(0.5)
                collect_response(serial_port)

            slot_index = slot_number - 1
            serial_port.write(
                f'["rp",4,"banks/user/{slot_index}/name"]'.encode("utf-8")
            )
            current_response = collect_response(serial_port)
            if not current_response:
                raise RuntimeError(
                    f"No response while reading USER slot {slot_number}."
                )
            decoded = current_response.decode("ISO-8859-1", errors="ignore")
            bracketed = decoded[decoded.find("["):decoded.rfind("]") + 1]
            try:
                parsed = json.loads(bracketed)
                current_name = str(parsed[3]) if len(parsed) > 3 else "Unknown"
            except Exception:
                pieces = bracketed.strip("[]").split(",")
                current_name = (
                    pieces[3].strip().strip('"')
                    if len(pieces) > 3 else "Unknown"
                )

            serial_port.close()
            serial_port = None
            content = BoxLayout(
                orientation="vertical",
                padding=dp(10),
                spacing=dp(10)
            )
            content.add_widget(Label(
                text=(
                    f"Overwrite USER slot {slot_number} permanently?\n\n"
                    f"Current slot name: {current_name}\n"
                    f"New preset name: {self._loaded_preset_name()}\n\n"
                    "Only this selected USER slot will be written. "
                    "Factory presets will not be touched."
                ),
                font_size="15sp"
            ))
            buttons = BoxLayout(
                size_hint_y=None,
                height=dp(50),
                spacing=dp(8)
            )
            popup = Popup(
                title=f"Confirm Save to Slot {slot_number}",
                content=content,
                size_hint=(0.92, 0.55)
            )
            confirm = Button(text=f"Overwrite Slot {slot_number}")
            cancel = Button(text="Cancel")
            confirm.bind(
                on_release=lambda btn: self._write_preset_to_slot(
                    slot_number, popup
                )
            )
            cancel.bind(on_release=lambda btn: popup.dismiss())
            buttons.add_widget(confirm)
            buttons.add_widget(cancel)
            content.add_widget(buttons)
            popup.open()

        except Exception as error:
            self.show_message(
                "Cannot Prepare Save",
                f"{type(error).__name__}: {error}"
            )
        finally:
            if serial_port is not None:
                try:
                    serial_port.close()
                except Exception:
                    pass

    def _loaded_preset_name(self):
        source = self.imported_preset if isinstance(self.imported_preset, dict) else {}
        preset = source.get("preset", source)
        return str(preset.get("name", "Loaded preset"))[:32]

    def _write_preset_to_slot(self, slot_number, confirmation_popup):
        """Write only the selected user-bank slot using the original command sequence."""
        confirmation_popup.dismiss()
        serial_port = None

        def collect_response(port, total_timeout=3.0, quiet_period=0.35):
            received = bytearray()
            deadline = time.time() + total_timeout
            last_byte_time = None
            while time.time() < deadline:
                waiting = port.in_waiting
                if waiting > 0:
                    chunk = port.read(waiting)
                    if chunk:
                        received.extend(chunk)
                        last_byte_time = time.time()
                elif received and last_byte_time is not None:
                    if time.time() - last_byte_time >= quiet_period:
                        break
                time.sleep(0.02)
            return bytes(received)

        def send_command(command, label, require_response=True):
            serial_port.write(command if isinstance(command, bytes) else command.encode("utf-8"))
            response = collect_response(serial_port)
            if require_response and not response:
                raise RuntimeError(f"No response to {label}; stopping the save.")
            return response

        try:
            source = json.loads(json.dumps(self.imported_preset))
            preset_data = source.get("preset", source)
            if not isinstance(preset_data, dict):
                raise ValueError("The loaded preset data is not an object.")
            effect_chain = preset_data.get("fxc")
            if not isinstance(effect_chain, dict):
                raise ValueError("The loaded preset has no valid effect chain.")

            for index in range(10):
                slot = effect_chain.get(str(index))
                if not isinstance(slot, dict):
                    continue
                effect_data = slot.get("fx")
                if isinstance(effect_data, dict):
                    effect_name = effect_data.get("name")
                    parameter_data = effect_data
                else:
                    effect_name = slot.get("name")
                    parameter_data = slot
                if not effect_name:
                    continue
                for param, value in self.effect_values.get(effect_name, {}).items():
                    if param in parameter_data:
                        parameter_data[param] = value
                if "ENABLE" in slot and effect_name in self.imported_enabled:
                    slot["ENABLE"] = 1 if self.imported_enabled[effect_name] else 0

            pedal = next(
                (
                    device for device in usb.get_usb_device_list()
                    if int(device.getVendorId()) == 0x1210
                    and int(device.getProductId()) == 0x0032
                ),
                None
            )
            if pedal is None:
                raise RuntimeError("RP360 not found. Check the USB OTG connection.")
            if not usb.has_usb_permission(pedal):
                usb.request_usb_permission(pedal)
                self.show_message(
                    "USB Permission Required",
                    "Allow Android's USB prompt, then choose the user slot again."
                )
                return

            serial_port = get_serial_port(
                str(pedal.getDeviceName()),
                baudrate=115200,
                timeout=0.0
            )
            if not serial_port.is_open:
                raise RuntimeError("The RP360 serial port could not be opened.")
            time.sleep(0.5)
            serial_port.reset_input_buffer()

            startup = [
                bytes.fromhex("55 16 00 43 00 00 00 00") + b'["rp",0,"STATE"]',
                b'["rp",1,"VERSION"]',
                b'["sbs",2,"",1]',
                b'["rp",3,"system/SYNC"]',
            ]
            for command in startup:
                serial_port.write(command)
                time.sleep(0.5)
                collect_response(serial_port)

            # Send edited preset to the active buffer using the same SSC framing as Send to Pedal.
            ssc = (
                '["ssc", 4, "", '
                + json.dumps({"preset": preset_data}, separators=(",", ":"), ensure_ascii=True)
                + "]"
            )
            compact = []
            in_quotes = False
            for character in ssc:
                if character == '"':
                    in_quotes = not in_quotes
                    compact.append(character)
                elif in_quotes or character != " ":
                    compact.append(character)
            compact_ssc = "".join(compact)
            wire_data = b"".join(
                (compact_ssc[offset:offset + 249] + "\n").encode("utf-8")
                for offset in range(0, len(compact_ssc), 249)
            )
            serial_port.write(wire_data)
            ssc_response = collect_response(serial_port, 5.0, 0.4)
            if not ssc_response:
                raise RuntimeError("The pedal did not respond to the preset transfer. No memory save was attempted.")

            send_command(b'["rp",5,"system/PRESETDIRTY"]', "mark preset dirty")
            send_command(
                f'["mc",6,"preset","banks/user/{slot_number - 1}"]',
                f"store to user slot {slot_number}"
            )
            new_name = json.dumps(self._loaded_preset_name(), ensure_ascii=True)
            send_command(
                '["sp",7,"preset/name",'.encode("utf-8") + new_name.encode("utf-8") + b']',
                "set saved preset name"
            )

            self.show_message(
                f"Slot {slot_number} Save Sent",
                "The RP360 responded to the preset transfer and the original "
                "store/name commands were sent for USER slot 54.\n\n"
                f"Please read USER slot {slot_number} back to confirm its saved "
                "slot name and preset contents before relying on this save."
            )

        except Exception as error:
            self.show_message(
                f"Save to Slot {slot_number} Failed",
                f"{type(error).__name__}: {error}\n\n"
                f"Do not assume the preset was saved. Read USER slot {slot_number} back to check."
            )
        finally:
            if serial_port is not None:
                try:
                    serial_port.close()
                except Exception:
                    pass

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
            self.enabled_file.write_text(
                json.dumps(self.imported_enabled, indent=2)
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

    def import_sample_preset(self):
        sample_file = Path(__file__).with_name(
            "test1.rp360p"
        )

        try:
            data = json.loads(sample_file.read_text())
            self.display_imported_preset(data)

        except FileNotFoundError:
            self.show_message(
                "Import Error",
                "The sample file was not included in the APK."
            )

        except (json.JSONDecodeError, OSError) as error:
            self.show_message(
                "Import Error",
                f"Could not read the preset:\n{error}"
            )

    def display_imported_preset(self, data):

        preset_data = data.get("preset", data)

        preset_name = preset_data.get(
            "name", "Unnamed Preset"
        )

        effect_chain = preset_data.get("fxc", {})

        if not isinstance(effect_chain, dict):
            self.show_message(
                "Import Error",
                "The preset does not contain a valid effect chain."
            )
            return

        self.imported_preset = data

        content = BoxLayout(
            orientation="vertical",
            padding=10,
            spacing=8
        )

        content.add_widget(Label(
            text=f"Preset: {preset_name}",
            font_size="19sp",
            size_hint_y=None,
            height=40
        ))

        scroll = ScrollView()

        chain_list = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=6,
            padding=5
        )

        chain_list.bind(
            minimum_height=chain_list.setter("height")
        )

        for index in range(10):
            slot = effect_chain.get(str(index))

            if not isinstance(slot, dict):
                effect_name = "Empty"
                enabled_text = ""
            else:
                effect_data = slot.get("fx")

                if isinstance(effect_data, dict):
                    effect_name = effect_data.get(
                        "name", "Unknown Effect"
                    )
                else:
                    effect_name = slot.get(
                        "name", "Unknown Effect"
                    )

                if "ENABLE" in slot:
                    enabled_text = (
                        " (ON)" if slot["ENABLE"] else " (OFF)"
                    )
                else:
                    enabled_text = ""

            chain_list.add_widget(Label(
                text=f"{index + 1}. {effect_name}{enabled_text}",
                size_hint_y=None,
                height=35,
                halign="left",
                valign="middle"
            ))

        scroll.add_widget(chain_list)
        content.add_widget(scroll)

        buttons = BoxLayout(
            size_hint_y=None,
            height=48,
            spacing=8
        )

        load_button = Button(text="Load Preset")
        close_button = Button(text="Close")

        buttons.add_widget(load_button)
        buttons.add_widget(close_button)

        content.add_widget(buttons)

        popup = Popup(
            title="Imported RP360 Preset",
            content=content,
            size_hint=(0.92, 0.8)
        )

        load_button.bind(
            on_release=lambda btn: self.apply_imported_preset(
                preset_data, popup
            )
        )

        close_button.bind(
            on_release=lambda btn: popup.dismiss()
        )

        popup.open()

    def apply_imported_preset(self, preset_data, popup):

        effect_chain = preset_data.get("fxc", {})

        self.effect_values = {}
        self.imported_enabled = {}

        for index in range(10):
            slot = effect_chain.get(str(index))

            if not isinstance(slot, dict):
                continue

            effect_data = slot.get("fx")

            if isinstance(effect_data, dict):
                effect_name = effect_data.get("name")
                parameter_data = effect_data
            else:
                effect_name = slot.get("name")
                parameter_data = slot

            if not effect_name or effect_name not in self.effects:
                continue

            if "ENABLE" in slot:
                self.imported_enabled[effect_name] = bool(
                    slot["ENABLE"]
                )

            values = {}

            for param, info in self.effects[effect_name].items():
                if param not in parameter_data:
                    continue

                value = parameter_data[param]

                if info["TYPE"] == "list":
                    valid_values = [
                        info[str(i)]
                        for i in range(info["SIZE"])
                    ]

                    if value in valid_values:
                        values[param] = value

                elif info["TYPE"] == "integer":
                    try:
                        value = int(round(float(value)))
                        value = max(
                            info["MIN"],
                            min(info["MAX"], value)
                        )
                        values[param] = value
                    except (TypeError, ValueError):
                        pass

                elif info["TYPE"] == "float":
                    try:
                        value = float(value)
                        value = max(
                            info["MIN"],
                            min(info["MAX"], value)
                        )
                        values[param] = value
                    except (TypeError, ValueError):
                        pass

            self.effect_values[effect_name] = values

        self.save_settings()
        self.refresh_effect_buttons()

        popup.dismiss()

        self.show_message(
            "Preset Loaded",
            "The preset settings have been loaded into the editor."
        )
    def show_message(self, title, message):
        content = BoxLayout(
            orientation="vertical",
            padding=10,
            spacing=10
        )

        scroll = ScrollView(
            do_scroll_x=False,
            size_hint=(1, 1)
        )

        message_label = Label(
            text=message,
            size_hint_y=None,
            halign="left",
            valign="top"
        )

        def update_text_width(instance, width):
            instance.text_size = (width, None)

        def update_text_height(instance, texture_size):
            instance.height = max(texture_size[1] + dp(12), dp(60))

        message_label.bind(width=update_text_width)
        message_label.bind(texture_size=update_text_height)

        scroll.add_widget(message_label)
        content.add_widget(scroll)

        close_button = Button(
            text="Close",
            size_hint_y=None,
            height=48
        )

        content.add_widget(close_button)

        popup = Popup(
            title=title,
            content=content,
            size_hint=(0.92, 0.75)
        )

        close_button.bind(
            on_release=lambda btn: popup.dismiss()
        )

        popup.open()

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

            self.named_presets[name] = {
                "values": json.loads(
                    json.dumps(self.effect_values)
                ),
                "enabled": json.loads(
                    json.dumps(self.imported_enabled)
                )
            }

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

            saved_preset = self.named_presets[name]

            if (
                isinstance(saved_preset, dict)
                and "values" in saved_preset
            ):
                self.effect_values = json.loads(
                    json.dumps(saved_preset["values"])
                )
                self.imported_enabled = json.loads(
                    json.dumps(saved_preset.get("enabled", {}))
                )
            else:
                self.effect_values = json.loads(
                    json.dumps(saved_preset)
                )

            self.save_settings()
            self.refresh_effect_buttons()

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

    def refresh_effect_buttons(self):
        """Use clear text and color to show which effects are enabled."""
        for effect_name, button in getattr(
            self, "effect_buttons", {}
        ).items():
            enabled = self.imported_enabled.get(effect_name) is True
            button.text = (
                f"[ON]   {effect_name}" if enabled
                else f"[OFF]  {effect_name}"
            )
            button.background_color = (
                (0.08, 0.42, 0.20, 1) if enabled
                else (0.18, 0.19, 0.23, 1)
            )
            button.color = (1, 1, 1, 1)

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

        enabled = self.imported_enabled.get(name)

        status_label = Label(
            text=(
                "Effect Status: ON" if enabled
                else "Effect Status: OFF" if enabled is False
                else "Effect Status: Not specified"
            ),
            font_size="16sp",
            size_hint_y=None,
            height=30
        )

        self.details.add_widget(status_label)

        toggle_button = Button(
            text="Turn OFF" if enabled else "Turn ON",
            size_hint_y=None,
            height=45
        )

        def toggle_effect(instance):
            new_state = not self.imported_enabled.get(name, False)
            effect_type = name.split(".", 1)[0]

            if new_state:
                for effect_name in list(self.imported_enabled):
                    if effect_name.split(".", 1)[0] == effect_type:
                        self.imported_enabled[effect_name] = False

            self.imported_enabled[name] = new_state
            self.refresh_effect_buttons()

            status_label.text = (
                "Effect Status: ON" if new_state
                else "Effect Status: OFF"
            )

            toggle_button.text = (
                "Turn OFF" if new_state else "Turn ON"
            )

            self.save_settings()

        toggle_button.bind(on_release=toggle_effect)
        self.details.add_widget(toggle_button)

        controls = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(12),
            padding=dp(6)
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

        self.details.add_widget(controls)


if __name__ == "__main__":
    PyRP360App().run()