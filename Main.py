import os
import math
import threading
import requests
from datetime import datetime
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

try:
    from plyer import compass, accelerometer, gps, camera
    PLYER_AVAILABLE = True
except Exception:
    PLYER_AVAILABLE = False

# ==========================================
# PASTE YOUR OWN API KEY & ENDPOINT BELOW
# ==========================================
SPACE_API_KEY = "YOUR_API_KEY_HERE"
SPACE_API_URL = "YOUR_API_ENDPOINT_HERE"


class MagnifyingGlassButton(ButtonBehavior, Widget):
    """Top-left golden-yellow magnifying glass button drawn cleanly with Kivy graphics."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *args):
        self.canvas.clear()
        with self.canvas:
            Color(1.0, 0.84, 0.15, 1.0)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])

            Color(0.04, 0.12, 0.28, 1.0)
            cx = self.x + self.width * 0.44
            cy = self.y + self.height * 0.56
            r = min(self.width, self.height) * 0.22
            Line(circle=(cx, cy, r), width=dp(2.6))
            hx1 = cx + math.cos(math.radians(-45)) * r
            hy1 = cy + math.sin(math.radians(-45)) * r
            hx2 = cx + math.cos(math.radians(-45)) * (r * 1.95)
            hy2 = cy + math.sin(math.radians(-45)) * (r * 1.95)
            Line(points=[hx1, hy1, hx2, hy2], width=dp(3.0))


class SkyCameraButton(ButtonBehavior, Widget):
    """Center blue circular camera trigger drawn cleanly with Kivy graphics."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *args):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        radius = min(self.width, self.height) * 0.48
        with self.canvas:
            Color(0.20, 0.58, 1.0, 0.35)
            Ellipse(pos=(cx - radius * 1.08, cy - radius * 1.08), size=(radius * 2.16, radius * 2.16))

            Color(0.10, 0.44, 0.92, 1.0)
            Ellipse(pos=(cx - radius, cy - radius), size=(radius * 2, radius * 2))

            bw, bh = radius * 0.82, radius * 0.54
            bx, by = cx - bw / 2, cy - bh / 2 + dp(6)
            Color(1, 1, 1, 1)
            RoundedRectangle(pos=(bx, by), size=(bw, bh), radius=[dp(8)])

            tw, th = bw * 0.36, bh * 0.22
            RoundedRectangle(pos=(cx - tw / 2, by + bh - dp(2)), size=(tw, th), radius=[dp(4)])

            Color(0.10, 0.44, 0.92, 1.0)
            lr = bh * 0.30
            Line(circle=(cx, by + bh / 2, lr), width=dp(2.5))


class CompassWidget(Widget):
    heading = NumericProperty(0.0)
    tilt_mode = StringProperty("HORIZON")

    def __init__(self, is_fullscreen=False, **kwargs):
        super().__init__(**kwargs)
        self.is_fullscreen = is_fullscreen
        self.bind(pos=self.redraw, size=self.redraw, heading=self.redraw, tilt_mode=self.redraw)

    def redraw(self, *args):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        radius = min(self.width, self.height) * 0.42

        with self.canvas:
            Color(0.25, 0.65, 1.0, 0.95)
            Line(circle=(cx, cy, radius), width=dp(2.5 if self.is_fullscreen else 1.5))

            Color(0.04, 0.13, 0.30, 0.90)
            Ellipse(pos=(cx - radius, cy - radius), size=(radius * 2, radius * 2))

            if self.tilt_mode == "ZENITH":
                Color(1.0, 0.84, 0.15, 1.0)
                Line(circle=(cx, cy, radius * 0.55), width=dp(2.5))
                Ellipse(pos=(cx - dp(6), cy - dp(6)), size=(dp(12), dp(12)))
            elif self.tilt_mode == "NADIR":
                Color(0.3, 0.85, 1.0, 1.0)
                Line(circle=(cx, cy, radius * 0.55), width=dp(2.5))
                Line(points=[cx - radius * 0.4, cy - radius * 0.4, cx + radius * 0.4, cy + radius * 0.4], width=dp(2))
                Line(points=[cx - radius * 0.4, cy + radius * 0.4, cx + radius * 0.4, cy - radius * 0.4], width=dp(2))
            else:
                rad = math.radians(-self.heading + 90)
                nx = cx + math.cos(rad) * (radius * 0.82)
                ny = cy + math.sin(rad) * (radius * 0.82)
                sx = cx - math.cos(rad) * (radius * 0.52)
                sy = cy - math.sin(rad) * (radius * 0.52)

                Color(1.0, 0.84, 0.15, 1.0)
                Line(points=[cx, cy, nx, ny], width=dp(3 if self.is_fullscreen else 2))

                Color(0.85, 0.92, 1.0, 0.65)
                Line(points=[cx, cy, sx, sy], width=dp(2 if self.is_fullscreen else 1.2))


class FullScreenCompassModal(ModalView):
    def __init__(self, app_ref, **kwargs):
        super().__init__(size_hint=(1, 1), auto_dismiss=False, **kwargs)
        self.app_ref = app_ref

        root = FloatLayout()
        with root.canvas.before:
            Color(0.02, 0.06, 0.16, 1)
            self.bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=self._update_bg, size=self._update_bg)

        self.title_lbl = Label(
            text="10-DIRECTION CELESTIAL COMPASS\n(N, NE, E, SE, S, SW, W, NW, ZENITH, NADIR)\nPress Phone Back Button to Return",
            halign="center",
            font_size="15sp",
            bold=True,
            color=(0.8, 0.92, 1, 1),
            size_hint=(1, None),
            height=dp(85),
            pos_hint={"top": 0.96}
        )
        root.add_widget(self.title_lbl)

        self.big_compass = CompassWidget(
            is_fullscreen=True,
            size_hint=(0.82, 0.58),
            pos_hint={"center_x": 0.5, "center_y": 0.50}
        )
        root.add_widget(self.big_compass)

        self.deg_lbl = Label(
            text="0° N (North)",
            font_size="24sp",
            bold=True,
            color=(1.0, 0.84, 0.15, 1),
            size_hint=(1, None),
            height=dp(60),
            pos_hint={"center_x": 0.5, "y": 0.07}
        )
        root.add_widget(self.deg_lbl)
        self.add_widget(root)

    def _update_bg(self, instance, value):
        self.bg.pos = instance.pos
        self.bg.size = instance.size

    def update_heading(self, deg, direction_text, tilt_mode, pitch_deg):
        self.big_compass.heading = deg
        self.big_compass.tilt_mode = tilt_mode
        if tilt_mode in ("ZENITH", "NADIR"):
            self.deg_lbl.text = f"{direction_text} ({int(pitch_deg)}° Tilt | {int(deg)}°)"
        else:
            self.deg_lbl.text = f"{int(deg)}° {direction_text}"


class SpaceSearchModal(ModalView):
    def __init__(self, app_ref, **kwargs):
        super().__init__(size_hint=(1, 1), auto_dismiss=False, **kwargs)
        self.app_ref = app_ref

        layout = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        with layout.canvas.before:
            Color(0.01, 0.01, 0.03, 1)
            self.bg = Rectangle(pos=layout.pos, size=layout.size)
        layout.bind(pos=self._update_bg, size=self._update_bg)

        header = Label(
            text="VYOM DEEP-SPACE EXPLORER\n(Press Back Button to Exit)",
            size_hint_y=None,
            height=dp(56),
            halign="center",
            bold=True,
            color=(1.0, 0.84, 0.15, 1)
        )
        layout.add_widget(header)

        search_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.query_input = TextInput(
            hint_text="Ask anything about space or where to see it in your area...",
            multiline=False,
            background_color=(0.1, 0.1, 0.16, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.6, 0.65, 0.75, 1),
            padding=[dp(12), dp(12)]
        )
        ask_btn = Button(
            text="Ask",
            size_hint_x=None,
            width=dp(80),
            background_normal="",
            background_color=(1.0, 0.8, 0.1, 1),
            color=(0.05, 0.05, 0.1, 1),
            bold=True
        )
        ask_btn.bind(on_release=self.submit_query)
        search_row.add_widget(self.query_input)
        search_row.add_widget(ask_btn)
        layout.add_widget(search_row)

        scroll = ScrollView()
        self.answer_lbl = Label(
            text="Ask about any star, planet, galaxy, meteor shower, or ask:\n'Where can I see Saturn or Orion from my area tonight?'",
            size_hint_y=None,
            halign="left",
            valign="top",
            color=(0.9, 0.94, 1.0, 1),
            font_size="15sp"
        )
        self.answer_lbl.bind(
            width=lambda *x: setattr(self.answer_lbl, "text_size", (self.answer_lbl.width, None)),
            texture_size=lambda *x: setattr(self.answer_lbl, "height", self.answer_lbl.texture_size[1] + dp(20))
        )
        scroll.add_widget(self.answer_lbl)
        layout.add_widget(scroll)
        self.add_widget(layout)

    def _update_bg(self, instance, value):
        self.bg.pos = instance.pos
        self.bg.size = instance.size

    def submit_query(self, *args):
        q = self.query_input.text.strip()
        if not q:
            return
        self.answer_lbl.text = "Scanning live astronomical coordinates and sky visibility..."
        threading.Thread(target=self._fetch_space_data, args=(q,), daemon=True).start()

    def _fetch_space_data(self, question):
        lat, lon = self.app_ref.latitude, self.app_ref.longitude
        heading = int(self.app_ref.heading)
        direction = self.app_ref.direction_text
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        context_prompt = (
            f"User Location: Lat {lat:.4f}, Lon {lon:.4f} | Facing: {direction} ({heading} deg) | Local Time: {now_str}. "
            f"Provide a precise, up-to-date astronomical answer with exact sky direction and altitude: {question}"
        )

        if SPACE_API_KEY == "YOUR_API_KEY_HERE":
            reply = (
                f"[Live Sky Context Ready]\n"
                f"• Coordinates: {lat:.4f}°, {lon:.4f}°\n"
                f"• 10-Direction Lock: {direction} ({heading}°)\n"
                f"• Local Time: {now_str}\n\n"
                f"Question: {question}\n\n"
                f"Insert your live Astronomy/AI API key in main.py (SPACE_API_KEY) to receive "
                f"real-time celestial coordinates, rise/set times, and visibility details for your area."
            )
        else:
            try:
                resp = requests.post(
                    SPACE_API_URL,
                    headers={"Authorization": f"Bearer {SPACE_API_KEY}", "Content-Type": "application/json"},
                    json={"prompt": context_prompt},
                    timeout=15
                )
                reply = resp.json().get("answer", str(resp.json()))
            except Exception as e:
                reply = f"Network error fetching live sky data: {e}"

        Clock.schedule_once(lambda dt: setattr(self.answer_lbl, "text", reply))


class VyomApp(App):
    heading = NumericProperty(0.0)
    pitch = NumericProperty(0.0)
    tilt_mode = StringProperty("HORIZON")
    direction_text = StringProperty("N (North)")
    latitude = NumericProperty(28.6139)
    longitude = NumericProperty(77.2090)

    def build(self):
        self.title = "Vyom: Your Stargazing Destination"
        Window.bind(on_keyboard=self.on_back_button)

        self.root_layout = FloatLayout()
        with self.root_layout.canvas.before:
            Color(0.04, 0.16, 0.38, 1)
            self.bg_rect = Rectangle(pos=self.root_layout.pos, size=self.root_layout.size)
        self.root_layout.bind(pos=self._update_bg, size=self._update_bg)

        self.search_icon_btn = MagnifyingGlassButton(
            size_hint=(None, None),
            size=(dp(52), dp(52)),
            pos_hint={"x": 0.04, "top": 0.96}
        )
        self.search_icon_btn.bind(on_release=self.open_space_search)
        self.root_layout.add_widget(self.search_icon_btn)

        self.header_lbl = Label(
            text="VYOM\nTap Camera to Scan Sky",
            halign="center",
            font_size="18sp",
            bold=True,
            color=(0.85, 0.94, 1.0, 1),
            size_hint=(0.6, None),
            height=dp(56),
            pos_hint={"center_x": 0.5, "top": 0.96}
        )
        self.root_layout.add_widget(self.header_lbl)

        self.camera_btn = SkyCameraButton(
            size_hint=(None, None),
            size=(dp(145), dp(145)),
            pos_hint={"center_x": 0.5, "center_y": 0.58}
        )
        self.camera_btn.bind(on_release=self.on_camera_clicked)
        self.root_layout.add_widget(self.camera_btn)

        self.scan_lbl = Label(
            text="SCAN SKY",
            font_size="14sp",
            bold=True,
            color=(0.85, 0.94, 1.0, 1),
            size_hint=(None, None),
            size=(dp(140), dp(24)),
            pos_hint={"center_x": 0.5, "center_y": 0.45}
        )
        self.root_layout.add_widget(self.scan_lbl)

        self.sky_popup_box = BoxLayout(
            orientation="vertical",
            size_hint=(0.88, None),
            height=dp(150),
            pos_hint={"center_x": 0.5, "center_y": 0.31},
            padding=dp(10),
            spacing=dp(6),
            opacity=0,
            disabled=True
        )
        with self.sky_popup_box.canvas.before:
            Color(0.02, 0.09, 0.24, 0.95)
            self.popup_bg = Rectangle(pos=self.sky_popup_box.pos, size=self.sky_popup_box.size)
        self.sky_popup_box.bind(pos=self._update_popup_bg, size=self._update_popup_bg)

        popup_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        self.sky_input = TextInput(
            hint_text="Type star/object or tap Identify...",
            multiline=False,
            background_color=(0.08, 0.22, 0.48, 1),
            foreground_color=(1, 1, 1, 1)
        )
        identify_btn = Button(
            text="Identify",
            size_hint_x=None,
            width=dp(85),
            background_normal="",
            background_color=(0.2, 0.65, 1.0, 1),
            bold=True
        )
        identify_btn.bind(on_release=self.identify_sky_region)
        popup_row.add_widget(self.sky_input)
        popup_row.add_widget(identify_btn)

        self.sky_detail_lbl = Label(
            text="Camera captured sky frame. Tap Identify to see stars & planets here.",
            halign="left",
            valign="top",
            font_size="13sp",
            color=(0.9, 0.96, 1, 1)
        )
        self.sky_detail_lbl.bind(
            width=lambda *x: setattr(self.sky_detail_lbl, "text_size", (self.sky_detail_lbl.width, None))
        )
        self.sky_popup_box.add_widget(popup_row)
        self.sky_popup_box.add_widget(self.sky_detail_lbl)
        self.root_layout.add_widget(self.sky_popup_box)

        self.mini_compass_btn = Button(
            text="N (North)\n0°",
            halign="center",
            font_size="11sp",
            bold=True,
            size_hint=(None, None),
            size=(dp(110), dp(86)),
            pos_hint={"center_x": 0.5, "y": 0.02},
            background_normal="",
            background_color=(0.06, 0.24, 0.52, 0.95),
            color=(1.0, 0.84, 0.15, 1)
        )
        self.mini_compass_btn.bind(on_release=self.open_fullscreen_compass)
        self.root_layout.add_widget(self.mini_compass_btn)

        self.compass_modal = None
        self.search_modal = None

        self.start_sensors()
        Clock.schedule_interval(self.poll_sensors, 0.2)
        return self.root_layout

    def _update_bg(self, instance, value):
        self.bg_rect.pos = instance.pos
        self.bg_rect.size = instance.size

    def _update_popup_bg(self, instance, value):
        self.popup_bg.pos = instance.pos
        self.popup_bg.size = instance.size

    def start_sensors(self):
        if PLYER_AVAILABLE:
            try:
                compass.enable()
            except Exception:
                pass
            try:
                accelerometer.enable()
            except Exception:
                pass
            try:
                gps.configure(on_location=self.on_gps_location)
                gps.start(minTime=5000, minDistance=10)
            except Exception:
                pass

    def on_gps_location(self, **kwargs):
        self.latitude = kwargs.get("lat", self.latitude)
        self.longitude = kwargs.get("lon", self.longitude)

    def poll_sensors(self, dt):
        if PLYER_AVAILABLE:
            try:
                field = compass.field
                if field and field[0] is not None and field[1] is not None:
                    angle = (math.degrees(math.atan2(field[1], field[0])) + 360) % 360
                    self.heading = angle
            except Exception:
                pass

            try:
                acc = accelerometer.acceleration
                if acc and acc[2] is not None:
                    z_val = max(-9.8, min(9.8, acc[2]))
                    self.pitch = math.degrees(math.asin(-z_val / 9.8))
            except Exception:
                pass

        if self.pitch >= 65:
            self.tilt_mode = "ZENITH"
            self.direction_text = "ZENITH (Up)"
            self.mini_compass_btn.text = f"ZENITH (Up)\n{int(self.pitch)}° Sky"
        elif self.pitch <= -65:
            self.tilt_mode = "NADIR"
            self.direction_text = "NADIR (Down)"
            self.mini_compass_btn.text = f"NADIR (Down)\n{int(self.pitch)}°"
        else:
            self.tilt_mode = "HORIZON"
            dirs_10 = [
                "N (North)", "NE (North-East)", "E (East)", "SE (South-East)",
                "S (South)", "SW (South-West)", "W (West)", "NW (North-West)"
            ]
            idx = int((self.heading + 22.5) // 45) % 8
            self.direction_text = dirs_10[idx]
            self.mini_compass_btn.text = f"{self.direction_text}\n{int(self.heading)}°"

        if self.compass_modal:
            self.compass_modal.update_heading(self.heading, self.direction_text, self.tilt_mode, self.pitch)

    def on_camera_clicked(self, *args):
        if PLYER_AVAILABLE:
            try:
                photo_path = os.path.join(self.user_data_dir, "sky_capture.jpg")
                camera.take_picture(filename=photo_path, on_complete=self._on_photo_done)
            except Exception:
                pass
        self.sky_popup_box.opacity = 1
        self.sky_popup_box.disabled = False
        self.sky_detail_lbl.text = (
            f"Sky locked at {self.direction_text} ({int(self.heading)}°) | "
            f"GPS: {self.latitude:.2f}, {self.longitude:.2f}. Type a star/planet or press Identify!"
        )

    def _on_photo_done(self, path):
        Clock.schedule_once(lambda dt: setattr(
            self.sky_detail_lbl, "text", f"Sky photo captured! Pointing {self.direction_text} ({int(self.heading)}°)."
        ))

    def identify_sky_region(self, *args):
        target = self.sky_input.text.strip() or "all visible stars, planets, and constellations in this direction"
        self.sky_detail_lbl.text = f"Analyzing {target} toward {self.direction_text}..."
        if SPACE_API_KEY == "YOUR_API_KEY_HERE":
            self.sky_detail_lbl.text = (
                f"Direction: {self.direction_text} ({int(self.heading)}°) | GPS: {self.latitude:.2f}, {self.longitude:.2f}\n"
                f"Query: {target} — Add SPACE_API_KEY in main.py for live star-plate identification."
            )

    def open_fullscreen_compass(self, *args):
        self.compass_modal = FullScreenCompassModal(self)
        self.compass_modal.update_heading(self.heading, self.direction_text, self.tilt_mode, self.pitch)
        self.compass_modal.open()

    def open_space_search(self, *args):
        self.search_modal = SpaceSearchModal(self)
        self.search_modal.open()

    def on_back_button(self, window, key, *args):
        if key == 27:
            if self.compass_modal:
                self.compass_modal.dismiss()
                self.compass_modal = None
                return True
            if self.search_modal:
                self.search_modal.dismiss()
                self.search_modal = None
                return True
        return False


if __name__ == "__main__":
    VyomApp().run()
