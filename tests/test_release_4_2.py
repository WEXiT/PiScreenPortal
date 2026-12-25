"""Tests zu v4.2.0: Wayland, WLAN-Profile, Anmeldung und Lizenzliste."""
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import test_kiosk_monitoring  # noqa: F401  (installiert ggf. den Flask-Stub)
import app as app_module
from app import KioskManager, parse_xrandr_monitors
from test_kiosk_monitoring import setUpModule, tearDownModule  # noqa: F401
from test_stability import HAS_REAL_FLASK, TempConfigMixin

ROOT = Path(__file__).resolve().parent.parent


def monitor(name, x=0, width=1920, height=1080, **extra):
    return {"name": name, "active": True, "x": x, "y": 0, "width": width,
            "height": height, "geometry": f"{width}x{height}+{x}+0",
            "rotation": "normal", **extra}


class XwaylandOutputTests(unittest.TestCase):
    LINE = "{} connected {}(normal left inverted right x axis y axis)\n"

    def names(self, *outputs):
        text = "".join(self.LINE.format(name, geometry)
                       for name, geometry in outputs)
        return [m["name"] for m in parse_xrandr_monitors(text)]

    def test_transient_and_placeholder_outputs_are_ignored(self):
        self.assertEqual(self.names(
            ("HDMI-A-1", "1920x1080+0+0 "), ("XWAYLAND51", "800x600+1920+0 "),
            ("XWAYLAND52", ""), ("NOOP-1", "1920x1080+0+0 ")), ["HDMI-A-1"])

    def test_old_xwayland_names_are_kept_when_there_is_nothing_else(self):
        self.assertEqual(self.names(
            ("XWAYLAND0", "1920x1080+0+0 "), ("XWAYLAND1", "1920x1080+1920+0 ")),
            ["XWAYLAND0", "XWAYLAND1"])


class WaylandTests(unittest.TestCase):
    WLR = ('HDMI-A-2 "Left"\n  Enabled: yes\n  Position: 0,0\n'
           'HDMI-A-1 "Right"\n  Enabled: yes\n  Position: 1920,0\n')

    def run_with_wlr(self, action, monitors, returncode=0):
        commands = []

        def fake_run(cmd, **kwargs):
            commands.append(cmd)
            return SimpleNamespace(returncode=returncode,
                                   stdout=self.WLR.encode(), stderr=b"kaputt")

        with (patch.object(app_module, "wayland_env", lambda: {}),
              patch.object(app_module.shutil, "which", lambda name: name),
              patch.object(app_module.subprocess, "run", fake_run),
              patch.object(app_module, "current_monitors",
                           lambda max_age=0: monitors)):
            result = action()
        return commands, result

    def test_rotation_goes_through_the_compositor(self):
        commands, _ = self.run_with_wlr(
            lambda: KioskManager()._apply_rotation("HDMI-A-1", "left"),
            [monitor("HDMI-A-1")])
        self.assertEqual(commands, [
            ["wlr-randr", "--output", "HDMI-A-1", "--transform", "90"]])

    def test_old_xwayland_name_is_mapped_by_position(self):
        commands, _ = self.run_with_wlr(
            lambda: KioskManager()._apply_rotation("XWAYLAND1", "right"),
            [monitor("XWAYLAND0"), monitor("XWAYLAND1", x=1920)])
        self.assertEqual(commands[-1], [
            "wlr-randr", "--output", "HDMI-A-1", "--transform", "270"])

    def test_failed_rotation_is_logged(self):
        lines = []
        with patch.object(app_module, "log", lines.append):
            self.run_with_wlr(
                lambda: KioskManager()._apply_rotation("HDMI-A-1", "left"),
                [monitor("HDMI-A-1")], returncode=1)
        self.assertIn("kaputt", lines[0])

    def test_rotated_monitor_keeps_its_place(self):
        before = [monitor("HDMI-A-2"), monitor("HDMI-A-1", x=1920)]
        after = [monitor("HDMI-A-1", x=1920),
                 monitor("HDMI-A-2", x=3840, width=1080, height=1920)]
        fixed = [monitor("HDMI-A-2", width=1080, height=1920),
                 monitor("HDMI-A-1", x=1080)]
        with patch.object(app_module, "detect_monitors", lambda: fixed):
            commands, result = self.run_with_wlr(
                lambda: KioskManager()._keep_wayland_order(before, after, {}),
                after)
        self.assertEqual(commands, [
            ["wlr-randr", "--output", "HDMI-A-2", "--pos", "0,0",
             "--output", "HDMI-A-1", "--pos", "1080,0"]])
        self.assertEqual(result, fixed)


class LayoutRepairTests(unittest.TestCase):
    def test_unrepairable_layout_is_not_retried_every_tick(self):
        mirrored = [monitor("HDMI-A-1"), monitor("HDMI-A-2")]
        manager = KioskManager()
        calls = []

        def repair(monitors, cfg=None):
            calls.append(1)
            return monitors

        manager._repair_monitor_layout = repair
        for _ in range(5):
            manager._prepare_monitor_layout(mirrored)
        self.assertEqual(len(calls), 1)

        # Nach einem gueltigen Layout (Hotplug) sofort wieder versuchen.
        manager._prepare_monitor_layout(
            [monitor("HDMI-A-1"), monitor("HDMI-A-2", x=1920)])
        manager._prepare_monitor_layout(mirrored)
        self.assertEqual(len(calls), 2)

    def test_neighbour_is_checked_at_its_position_after_rotation(self):
        verified = []

        class Manager(KioskManager):
            def _start_unclutter(self): pass
            def _stop_unclutter(self): pass
            def _screen_process_running(self, idx, process=None):
                return idx == 1

            def _assign_screens(self, cfg, monitors):
                return dict(enumerate(monitors))

            def start_screen(self, idx, screen, mon, flags):
                self._geometry_changed = True

            def _verify_screen_window(self, idx, mon, repair=True):
                verified.append((idx, mon["x"]))

        manager = Manager()
        manager.process_outputs[1] = "HDMI-A-2"
        moved = [monitor("HDMI-A-1", width=1080, height=1920),
                 monitor("HDMI-A-2", x=1080)]
        with patch.object(app_module, "detect_monitors", lambda: moved):
            manager._reconcile_screens(
                {"screens": [{"enabled": True}, {"enabled": True}]},
                [monitor("HDMI-A-1"), monitor("HDMI-A-2", x=1920)])
        self.assertEqual(verified, [(1, 1080)])


class WindowPositionTests(unittest.TestCase):
    def test_waits_until_the_window_has_its_final_size(self):
        manager = KioskManager()
        sizes = iter([10, 10, 1920])
        manager._window_geometry = lambda wid, env: {
            "x": 0, "y": 0, "width": next(sizes), "height": 1080}
        manager._move_windows = lambda *args: True
        with (patch.object(app_module.shutil, "which", lambda name: name),
              patch.object(app_module.time, "sleep", lambda s: None),
              patch.object(app_module.subprocess, "run",
                           lambda *a, **k: SimpleNamespace(
                               returncode=0, stdout=b"7\n", stderr=b""))):
            self.assertTrue(manager._position_screen_window(
                0, 1, monitor("HDMI-A-1")))


class WifiTests(unittest.TestCase):
    def add(self, add_ok):
        commands = []

        def fake_run(cmd, **kwargs):
            commands.append(cmd)
            failed = "add" in cmd and not add_ok
            return SimpleNamespace(returncode=int(failed), stdout=b"",
                                   stderr=b"psk invalid" if failed else b"")

        with (patch.object(app_module.shutil, "which", lambda name: name),
              patch.object(app_module, "_run",
                           lambda cmd, **k: "pisp-Office:old-uuid\nother:x"),
              patch.object(app_module.subprocess, "run", fake_run)):
            ok, _ = app_module.wifi_add("Office", "short")
        return ok, [c for c in commands if "delete" in c]

    def test_old_profile_survives_a_rejected_password(self):
        self.assertEqual(self.add(add_ok=False), (False, []))

    def test_old_profile_is_replaced_after_success(self):
        ok, deleted = self.add(add_ok=True)
        self.assertTrue(ok)
        self.assertEqual([c[-1] for c in deleted], ["old-uuid"])


@unittest.skipUnless(HAS_REAL_FLASK, "Flask nicht installiert")
class LoginTests(TempConfigMixin, unittest.TestCase):
    ORIGIN = {"Origin": "http://localhost"}

    def setUp(self):
        super().setUp()
        app_module.save_config(app_module.normalize_config({
            "screens": [],
            "auth": {"enabled": True, "username": "admin",
                     "password_hash": app_module.hash_password("old")}}))

    def login(self, password, target=""):
        client = app_module.app.test_client()
        return client, client.post(
            "/login", data={"username": "admin", "password": password,
                            "next": target}, headers=self.ORIGIN)

    def test_new_password_ends_other_sessions_but_not_the_own(self):
        own, _ = self.login("old")
        other, _ = self.login("old")
        payload = own.get("/api/config").get_json()
        payload["auth"]["password"] = "new"
        r = own.post("/api/config", json=payload, headers=self.ORIGIN)
        self.assertEqual(r.status_code, 200)

        self.assertEqual(own.get("/api/config").status_code, 200)
        self.assertEqual(other.get("/api/config").status_code, 401)

    def test_import_without_auth_keeps_the_protection(self):
        client, _ = self.login("old")
        r = client.post("/api/config/import", json={"screens": []},
                        headers=self.ORIGIN)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(app_module.app.test_client()
                         .get("/api/config").status_code, 401)

    def test_login_never_redirects_to_another_site(self):
        for target in ("//evil.example", "/\\evil.example",
                       "/\t/evil.example", "https://evil.example"):
            _, r = self.login("old", target)
            self.assertEqual(r.headers["Location"], "/", repr(target))
        _, r = self.login("old", "/?x=1")
        self.assertEqual(r.headers["Location"], "/?x=1")


class LicenseListTests(unittest.TestCase):
    def setUp(self):
        self.source = (ROOT / "static/licenses.js").read_text(encoding="utf-8")
        self.names = re.findall(r'\{name: "([^"]+)"', self.source)

    def test_every_requirement_is_listed(self):
        lines = (ROOT / "requirements.txt").read_text().splitlines()
        required = [re.match(r"[\w-]+", line).group(0).lower()
                    for line in lines if line and not line.startswith("#")]
        listed = [name.lower() for name in self.names]
        for name in required:
            self.assertIn(name, listed)

    def test_markdown_list_and_translations_are_complete(self):
        markdown = (ROOT / "THIRD_PARTY_LICENSES.md").read_text(encoding="utf-8")
        for name in self.names:
            self.assertIn(f"[{name}](", markdown)
        i18n = (ROOT / "static/i18n.js").read_text(encoding="utf-8")
        for use in set(re.findall(r'use: "(\w+)"', self.source)):
            self.assertEqual(i18n.count(f'"lib.{use}"'), 2, use)

    def test_demo_is_up_to_date(self):
        for name in ("app.js", "i18n.js", "licenses.js", "style.css"):
            self.assertEqual((ROOT / "static" / name).read_text(encoding="utf-8"),
                             (ROOT / "docs" / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
