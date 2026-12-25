import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch


try:
    import flask  # noqa: F401
except ModuleNotFoundError:
    flask_stub = ModuleType("flask")

    class DummyFlask:
        def __init__(self, *args, **kwargs):
            self.config = {}
            self.secret_key = None

        def __setattr__(self, name, value):
            object.__setattr__(self, name, value)

        def __getattr__(self, name):
            if name == "config":
                object.__setattr__(self, name, {})
                return self.config
            raise AttributeError(name)

        def update(self, *args, **kwargs):
            pass

        def route(self, *args, **kwargs):
            return lambda fn: fn

        def before_request(self, fn):
            return fn

        def run(self, *args, **kwargs):
            pass

    flask_stub.Flask = DummyFlask
    flask_stub.Response = object
    flask_stub.jsonify = lambda *args, **kwargs: args[0] if args else kwargs
    flask_stub.redirect = lambda *args, **kwargs: None
    flask_stub.render_template = lambda *args, **kwargs: ""
    flask_stub.request = SimpleNamespace(args={}, json=None, form={}, method="GET")
    flask_stub.send_file = lambda *args, **kwargs: None
    flask_stub.session = {}
    flask_stub.url_for = lambda endpoint, **kwargs: endpoint

    import sys

    sys.modules["flask"] = flask_stub

import app as app_module
from app import KioskManager, MaintenanceManager, parse_xrandr_monitors


# Die Tests duerfen nicht davon abhaengen, ob xset, pkill oder wmctrl auf dem
# Rechner installiert sind. Tests, die ein Werkzeug brauchen, melden es selbst.
_NO_SYSTEM_TOOLS = patch.object(
    app_module.shutil, "which", lambda name, *args, **kwargs: None)


def setUpModule():
    _NO_SYSTEM_TOOLS.start()


def tearDownModule():
    _NO_SYSTEM_TOOLS.stop()


XRANDR_SAMPLE = """
Screen 0: minimum 16 x 16, current 3840 x 1080, maximum 32767 x 32767
lease-HDMI-A-2 disconnected (normal left inverted right x axis y axis)
   1920x1080     60.00 +  59.94    50.00
HDMI-A-2 connected 1920x1080+0+0 (normal left inverted right x axis y axis) 600mm x 340mm
   1920x1080     59.96*+
lease-HDMI-A-1 disconnected (normal left inverted right x axis y axis)
   1920x1080     60.00 +  59.94    50.00
HDMI-A-1 connected 1920x1080+1920+0 (normal left inverted right x axis y axis) 600mm x 340mm
   1920x1080     59.96*+
"""

XRANDR_VIRTUAL_SAMPLE = """
Screen 0: minimum 16 x 16, current 5760 x 1080, maximum 32767 x 32767
VIRTUAL1 connected 1920x1080+0+0 (normal left inverted right x axis y axis)
DUMMY0 connected 1920x1080+1920+0 (normal left inverted right x axis y axis)
HEADLESS-1 connected 1920x1080+3840+0 (normal left inverted right x axis y axis)
HDMI-A-1 connected 1920x1080+0+0 (normal left inverted right x axis y axis) 600mm x 340mm
"""

XRANDR_HOTPLUG_INACTIVE_SAMPLE = """
Screen 0: minimum 16 x 16, current 1920 x 1080, maximum 32767 x 32767
HDMI-A-1 connected 1920x1080+0+0 (normal left inverted right x axis y axis)
   1920x1080     60.00*+
HDMI-A-2 connected (normal left inverted right x axis y axis)
   1920x1080     60.00 +
   1280x720      60.00
"""

XRANDR_EDID_SAMPLE = """
Screen 0: minimum 16 x 16, current 1920 x 1080, maximum 32767 x 32767
HDMI-A-1 connected 1920x1080+0+0 (normal left inverted right x axis y axis)
    EDID:
        00000000000000000000000000000000
        00000000000000000000000000000000
        00000000000000000000000000000000
        00000000000000000000000000000000
        00000000000000000000000000000000
        00000000000000000000000000000000
        00000000000000000000000000000000
        00000000000000000000000000000000
   1920x1080     59.94*+
   1280x720      60.00
"""


class MonitorParsingTests(unittest.TestCase):
    def test_parse_xrandr_monitors_ignores_lease_outputs(self):
        monitors = parse_xrandr_monitors(XRANDR_SAMPLE)

        self.assertEqual([m["name"] for m in monitors], ["HDMI-A-2", "HDMI-A-1"])
        self.assertNotIn("lease-HDMI-A-1", [m["name"] for m in monitors])
        self.assertNotIn("lease-HDMI-A-2", [m["name"] for m in monitors])

    def test_parse_xrandr_monitors_reads_geometry(self):
        monitors = parse_xrandr_monitors(XRANDR_SAMPLE)

        self.assertEqual(monitors[0]["geometry"], "1920x1080+0+0")
        self.assertEqual(monitors[0]["width"], 1920)
        self.assertEqual(monitors[0]["height"], 1080)
        self.assertEqual(monitors[0]["x"], 0)
        self.assertEqual(monitors[0]["y"], 0)
        self.assertTrue(monitors[0]["active"])
        self.assertEqual(monitors[1]["geometry"], "1920x1080+1920+0")
        self.assertEqual(monitors[1]["x"], 1920)

    def test_parse_xrandr_monitors_ignores_virtual_outputs(self):
        monitors = parse_xrandr_monitors(XRANDR_VIRTUAL_SAMPLE)

        self.assertEqual([m["name"] for m in monitors], ["HDMI-A-1"])

    def test_parse_xrandr_monitors_keeps_connected_inactive_hotplug_output(self):
        monitors = parse_xrandr_monitors(XRANDR_HOTPLUG_INACTIVE_SAMPLE)
        inactive = next(m for m in monitors if m["name"] == "HDMI-A-2")

        self.assertFalse(inactive["active"])
        self.assertEqual(inactive["geometry"], "")
        self.assertEqual(inactive["width"], 1920)
        self.assertEqual(inactive["height"], 1080)

    def test_parse_xrandr_properties_reads_edid_mode_and_rate(self):
        monitor = parse_xrandr_monitors(XRANDR_EDID_SAMPLE)[0]

        self.assertEqual(
            monitor["edid_hash"], hashlib.sha256(bytes(128)).hexdigest())
        self.assertEqual(monitor["mode"], "1920x1080")
        self.assertEqual(monitor["rate"], 59.94)
        self.assertEqual(monitor["preferred_mode"], "1920x1080")
        self.assertEqual(
            [item["name"] for item in monitor["available_modes"]],
            ["1920x1080", "1280x720"],
        )

    def test_detect_monitors_queries_properties_and_updates_cache(self):
        with (
            patch.object(
                app_module.subprocess,
                "check_output",
                return_value=XRANDR_EDID_SAMPLE.encode("utf-8"),
            ) as check_output,
            patch.object(app_module, "update_display_mode_cache") as update_cache,
        ):
            monitors = app_module.detect_monitors()

        self.assertEqual(
            check_output.call_args.args[0], ["xrandr", "--prop"])
        update_cache.assert_called_once_with(monitors)


class DisplayModeCacheTests(unittest.TestCase):
    def setUp(self):
        self.cache_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.cache_dir.cleanup)
        self.cache_file_patcher = patch.object(
            app_module,
            "DISPLAY_CACHE_FILE",
            Path(self.cache_dir.name) / "display_cache.json",
        )
        self.cache_file_patcher.start()
        self.addCleanup(self.cache_file_patcher.stop)
        original_signature = app_module._last_display_cache_signature
        app_module._last_display_cache_signature = None
        self.addCleanup(
            setattr,
            app_module,
            "_last_display_cache_signature",
            original_signature,
        )
        self.monitor = parse_xrandr_monitors(XRANDR_EDID_SAMPLE)[0]

    def test_cache_persists_confirmed_mode_and_reuses_it_by_edid(self):
        changed = app_module.update_display_mode_cache(
            [self.monitor], force=True)

        self.assertTrue(changed)
        data = json.loads(app_module.DISPLAY_CACHE_FILE.read_text("utf-8"))
        self.assertEqual(
            data["outputs"]["HDMI-A-1"]["mode"], "1920x1080")
        reconnected = dict(self.monitor)
        reconnected.update({"name": "HDMI-A-9", "active": False})
        self.assertEqual(
            app_module.cached_display_mode(reconnected),
            {"mode": "1920x1080", "rate": 59.94},
        )
        self.assertFalse(app_module.update_display_mode_cache([self.monitor]))

    def test_cache_rejects_output_record_for_different_edid(self):
        app_module.update_display_mode_cache([self.monitor], force=True)
        replacement = dict(self.monitor)
        replacement["edid_hash"] = "f" * 64

        self.assertIsNone(app_module.cached_display_mode(replacement))

    def test_cache_rejects_mode_that_is_no_longer_advertised(self):
        app_module.update_display_mode_cache([self.monitor], force=True)
        changed_modes = dict(self.monitor)
        changed_modes["available_modes"] = [
            {"name": "1280x720", "rates": [60.0]},
        ]

        self.assertIsNone(app_module.cached_display_mode(changed_modes))

    def test_cache_drops_stale_rate_but_keeps_valid_mode(self):
        app_module.update_display_mode_cache([self.monitor], force=True)
        changed_rates = dict(self.monitor)
        changed_rates["available_modes"] = [
            {"name": "1920x1080", "rates": [50.0]},
        ]

        self.assertEqual(
            app_module.cached_display_mode(changed_rates),
            {"mode": "1920x1080", "rate": None},
        )

    def test_corrupt_cache_is_ignored(self):
        app_module.DISPLAY_CACHE_FILE.write_text("{broken", encoding="utf-8")

        self.assertIsNone(app_module.cached_display_mode(self.monitor))


class LogRotationTests(unittest.TestCase):
    def test_log_rotates_before_limit_and_caps_backup_count(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "kiosk.log"
            with (
                patch.object(app_module, "LOG_FILE", log_file),
                patch.object(app_module, "LOG_MAX_BYTES", 100),
                patch.object(app_module, "LOG_BACKUP_COUNT", 2),
            ):
                for label in ("first", "second", "third", "fourth"):
                    app_module.log(label + "-" + "x" * 50)

                self.assertIn("fourth-", log_file.read_text("utf-8"))
                self.assertIn(
                    "third-", (Path(temp_dir) / "kiosk.log.1").read_text("utf-8"))
                self.assertIn(
                    "second-", (Path(temp_dir) / "kiosk.log.2").read_text("utf-8"))
                self.assertFalse((Path(temp_dir) / "kiosk.log.3").exists())
                combined = "".join(
                    path.read_text("utf-8")
                    for path in (
                        log_file,
                        Path(temp_dir) / "kiosk.log.1",
                        Path(temp_dir) / "kiosk.log.2",
                    )
                )
                self.assertNotIn("first-", combined)


class OutputAssignmentTests(unittest.TestCase):
    def setUp(self):
        self.cache_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.cache_dir.cleanup)
        self.cache_file_patcher = patch.object(
            app_module,
            "DISPLAY_CACHE_FILE",
            Path(self.cache_dir.name) / "display_cache.json",
        )
        self.cache_file_patcher.start()
        self.addCleanup(self.cache_file_patcher.stop)
        self.manager = KioskManager()
        self.monitors = parse_xrandr_monitors(XRANDR_SAMPLE)

    def test_explicit_output_matches_only_active_physical_output(self):
        screen = {"output": "HDMI-A-1"}

        monitor = self.manager._pick_output(screen, self.monitors, 0)

        self.assertIsNotNone(monitor)
        self.assertEqual(monitor["name"], "HDMI-A-1")

    def test_missing_explicit_output_is_unassigned(self):
        screen = {"output": "lease-HDMI-A-1"}

        monitor = self.manager._pick_output(screen, self.monitors, 0)

        self.assertIsNone(monitor)

    def test_automatic_assignment_uses_filtered_active_outputs(self):
        first = self.manager._pick_output({"output": ""}, self.monitors, 0)
        second = self.manager._pick_output({"output": ""}, self.monitors, 1)
        third = self.manager._pick_output({"output": ""}, self.monitors, 2)

        self.assertEqual(first["name"], "HDMI-A-2")
        self.assertEqual(second["name"], "HDMI-A-1")
        self.assertIsNone(third)

    def test_automatic_assignment_stays_bound_when_one_monitor_is_removed(self):
        first = self.manager._pick_output({"output": ""}, self.monitors, 0)
        second = self.manager._pick_output({"output": ""}, self.monitors, 1)
        remaining_right_monitor = [self.monitors[1]]

        moved_first = self.manager._pick_output({"output": ""}, remaining_right_monitor, 0)
        still_second = self.manager._pick_output({"output": ""}, remaining_right_monitor, 1)

        self.assertEqual(first["name"], "HDMI-A-2")
        self.assertEqual(second["name"], "HDMI-A-1")
        self.assertIsNone(moved_first)
        self.assertEqual(still_second["name"], "HDMI-A-1")

    def test_automatic_assignment_does_not_guess_when_monitors_are_missing(self):
        remaining_right_monitor = [self.monitors[1]]

        first = self.manager._pick_output(
            {"output": ""}, remaining_right_monitor, 0, allow_new_auto=False)
        second = self.manager._pick_output(
            {"output": ""}, remaining_right_monitor, 1, allow_new_auto=False)

        self.assertIsNone(first)
        self.assertIsNone(second)

    def test_active_monitors_filters_virtual_mocks(self):
        monitors = [
            {"name": "DUMMY0", "active": True, "width": 1920, "height": 1080},
            {"name": "HDMI-A-1", "active": True, "width": 1920, "height": 1080},
            {"name": "Virtual-1", "active": True, "width": 1920, "height": 1080},
        ]

        active = self.manager._active_monitors(monitors)

        self.assertEqual([m["name"] for m in active], ["HDMI-A-1"])

    def test_prepare_monitor_layout_activates_inactive_hotplug_as_extended(self):
        original_run = app_module.subprocess.run
        original_detect_monitors = app_module.detect_monitors
        commands = []
        monitors = parse_xrandr_monitors(XRANDR_HOTPLUG_INACTIVE_SAMPLE)
        refreshed = parse_xrandr_monitors(XRANDR_SAMPLE)

        def fake_run(cmd, **kwargs):
            commands.append(cmd)
            return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

        cfg = {
            "screens": [
                {"enabled": True, "output": "HDMI-A-2", "rotation": "normal"},
                {"enabled": True, "output": "HDMI-A-1", "rotation": "normal"},
            ]
        }
        try:
            app_module.subprocess.run = fake_run
            app_module.detect_monitors = lambda: refreshed
            result = self.manager._prepare_monitor_layout(monitors, cfg)
        finally:
            app_module.subprocess.run = original_run
            app_module.detect_monitors = original_detect_monitors

        self.assertEqual(result, refreshed)
        self.assertEqual(commands, [[
            "xrandr",
            "--output", "HDMI-A-2", "--auto", "--rotate", "normal",
            "--pos", "0x0",
            "--output", "HDMI-A-1", "--auto", "--rotate", "normal",
            "--right-of", "HDMI-A-2",
        ]])

    def test_prepare_monitor_layout_uses_cached_mode_for_hotplug(self):
        monitors = parse_xrandr_monitors(XRANDR_HOTPLUG_INACTIVE_SAMPLE)
        confirmed = dict(next(
            monitor for monitor in monitors if monitor["name"] == "HDMI-A-2"))
        confirmed.update({
            "active": True,
            "geometry": "1920x1080+1920+0",
            "mode": "1920x1080",
            "rate": 60.0,
        })
        app_module.update_display_mode_cache([confirmed], force=True)
        commands = []
        cfg = {
            "screens": [
                {"enabled": True, "output": "HDMI-A-2", "rotation": "normal"},
                {"enabled": True, "output": "HDMI-A-1", "rotation": "normal"},
            ]
        }

        def fake_run(cmd, **kwargs):
            commands.append(cmd)
            return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

        with (
            patch.object(app_module.subprocess, "run", fake_run),
            patch.object(app_module, "detect_monitors", lambda: self.monitors),
        ):
            self.manager._prepare_monitor_layout(monitors, cfg)

        self.assertIn("--mode", commands[0])
        self.assertIn("1920x1080", commands[0])
        self.assertIn("--rate", commands[0])

    def test_prepare_monitor_layout_retries_with_auto_when_cache_is_rejected(self):
        monitors = parse_xrandr_monitors(XRANDR_HOTPLUG_INACTIVE_SAMPLE)
        confirmed = dict(next(
            monitor for monitor in monitors if monitor["name"] == "HDMI-A-2"))
        confirmed.update({
            "active": True,
            "geometry": "1920x1080+1920+0",
            "mode": "1920x1080",
            "rate": 60.0,
        })
        app_module.update_display_mode_cache([confirmed], force=True)
        commands = []
        cfg = {
            "screens": [
                {"enabled": True, "output": "HDMI-A-2", "rotation": "normal"},
                {"enabled": True, "output": "HDMI-A-1", "rotation": "normal"},
            ]
        }

        def fake_run(cmd, **kwargs):
            commands.append(cmd)
            return SimpleNamespace(
                returncode=1 if len(commands) == 1 else 0,
                stdout=b"",
                stderr=b"cached mode rejected",
            )

        with (
            patch.object(app_module.subprocess, "run", fake_run),
            patch.object(app_module, "detect_monitors", lambda: self.monitors),
        ):
            result = self.manager._prepare_monitor_layout(monitors, cfg)

        self.assertEqual(result, self.monitors)
        self.assertEqual(len(commands), 2)
        self.assertIn("--mode", commands[0])
        self.assertNotIn("--mode", commands[1])
        self.assertEqual(commands[1].count("--auto"), 2)

    def test_config_rejects_duplicate_enabled_monitor_outputs(self):
        config, error = app_module.validate_config_payload({
            "screens": [
                {"enabled": True, "output": "HDMI-A-1"},
                {"enabled": True, "output": "HDMI-A-1"},
            ]
        })

        self.assertIsNone(config)
        self.assertIn("HDMI-A-1", error)

    def test_start_all_persists_complete_automatic_assignment(self):
        saved_configs = []
        original_detect_monitors = app_module.detect_monitors
        original_save_config = app_module.save_config

        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.started = []

            def start_screen(self, idx, screen, monitor, flags):
                self.started.append((idx, dict(screen), monitor))

            def _start_unclutter(self):
                pass

            def _stop_unclutter(self):
                pass

            def _ensure_watcher(self):
                pass

        cfg = {
            "screens": [
                {"name": "Links", "enabled": True, "output": "",
                 "hide_cursor": False, "url": "http://left"},
                {"name": "Rechts", "enabled": True, "output": "",
                 "hide_cursor": False, "url": "http://right"},
            ],
            "chromium_flags": [],
        }

        try:
            app_module.detect_monitors = lambda: self.monitors
            app_module.save_config = lambda value: saved_configs.append(value)
            manager = RecordingManager()

            manager.start_all(cfg)
        finally:
            app_module.detect_monitors = original_detect_monitors
            app_module.save_config = original_save_config

        self.assertEqual(cfg["screens"][0]["output"], "HDMI-A-2")
        self.assertEqual(cfg["screens"][1]["output"], "HDMI-A-1")
        self.assertEqual(len(saved_configs), 1)
        self.assertEqual([item[2]["name"] for item in manager.started],
                         ["HDMI-A-2", "HDMI-A-1"])

    def test_start_all_does_not_bind_disabled_automatic_screens(self):
        saved_configs = []
        original_detect_monitors = app_module.detect_monitors
        original_save_config = app_module.save_config

        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.started = []
                self.stopped = []

            def start_screen(self, idx, screen, monitor, flags):
                self.started.append((idx, dict(screen), monitor))

            def stop_screen(self, idx):
                self.stopped.append(idx)

            def _start_unclutter(self):
                pass

            def _stop_unclutter(self):
                pass

            def _ensure_watcher(self):
                pass

        cfg = {
            "screens": [
                {"name": "Disabled", "enabled": False, "output": "",
                 "hide_cursor": False, "url": "http://disabled"},
                {"name": "Rechts", "enabled": True, "output": "",
                 "hide_cursor": False, "url": "http://right"},
            ],
            "chromium_flags": [],
        }

        try:
            app_module.detect_monitors = lambda: self.monitors
            app_module.save_config = lambda value: saved_configs.append(value)
            manager = RecordingManager()

            manager.start_all(cfg)
        finally:
            app_module.detect_monitors = original_detect_monitors
            app_module.save_config = original_save_config

        self.assertEqual(cfg["screens"][0]["output"], "")
        self.assertEqual(cfg["screens"][1]["output"], "HDMI-A-1")
        self.assertEqual(manager.stopped, [0])
        self.assertEqual([item[0] for item in manager.started], [1])
        self.assertEqual([item[2]["name"] for item in manager.started],
                         ["HDMI-A-1"])
        self.assertEqual(len(saved_configs), 1)

    def test_start_all_recomputes_automatic_after_config_clears_output(self):
        saved_configs = []
        original_detect_monitors = app_module.detect_monitors
        original_save_config = app_module.save_config

        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.started = []

            def start_screen(self, idx, screen, monitor, flags):
                self.started.append((idx, dict(screen), monitor))

            def _start_unclutter(self):
                pass

            def _stop_unclutter(self):
                pass

            def _ensure_watcher(self):
                pass

        cfg = {
            "screens": [
                {"name": "Links", "enabled": True, "output": "",
                 "hide_cursor": False, "url": "http://left"},
                {"name": "Rechts", "enabled": True, "output": "",
                 "hide_cursor": False, "url": "http://right"},
            ],
            "chromium_flags": [],
        }

        try:
            app_module.detect_monitors = lambda: self.monitors
            app_module.save_config = lambda value: saved_configs.append(value)
            manager = RecordingManager()
            manager.output_bindings[0] = "HDMI-A-1"

            manager.start_all(cfg)
        finally:
            app_module.detect_monitors = original_detect_monitors
            app_module.save_config = original_save_config

        self.assertEqual(cfg["screens"][0]["output"], "HDMI-A-2")
        self.assertEqual(cfg["screens"][1]["output"], "HDMI-A-1")
        self.assertEqual([item[2]["name"] for item in manager.started],
                         ["HDMI-A-2", "HDMI-A-1"])
        self.assertEqual(len(saved_configs), 1)

    def test_start_all_automatic_avoids_already_reserved_output(self):
        saved_configs = []
        original_detect_monitors = app_module.detect_monitors
        original_save_config = app_module.save_config

        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.started = []

            def start_screen(self, idx, screen, monitor, flags):
                self.started.append((idx, dict(screen), monitor))

            def _start_unclutter(self):
                pass

            def _stop_unclutter(self):
                pass

            def _ensure_watcher(self):
                pass

        cfg = {
            "screens": [
                {"name": "First", "enabled": True, "output": "HDMI-A-1",
                 "hide_cursor": False, "url": "http://first"},
                {"name": "Second", "enabled": True, "output": "",
                 "hide_cursor": False, "url": "http://second"},
            ],
            "chromium_flags": [],
        }

        try:
            app_module.detect_monitors = lambda: self.monitors
            app_module.save_config = lambda value: saved_configs.append(value)
            manager = RecordingManager()

            manager.start_all(cfg)
        finally:
            app_module.detect_monitors = original_detect_monitors
            app_module.save_config = original_save_config

        self.assertEqual([item[2]["name"] for item in manager.started],
                         ["HDMI-A-1", "HDMI-A-2"])
        self.assertEqual(cfg["screens"][1]["output"], "HDMI-A-2")
        self.assertEqual(len(saved_configs), 1)

    def test_automatic_before_explicit_does_not_steal_reserved_output(self):
        original_save_config = app_module.save_config
        saved_configs = []
        cfg = {
            "screens": [
                {"name": "Automatic", "enabled": True, "output": "",
                 "hide_cursor": False, "url": "http://auto"},
                {"name": "Fixed", "enabled": True, "output": "HDMI-A-2",
                 "hide_cursor": False, "url": "http://fixed"},
            ],
            "chromium_flags": [],
        }
        try:
            app_module.save_config = lambda value: saved_configs.append(value)

            assignments = self.manager._assign_screens(cfg, self.monitors)
        finally:
            app_module.save_config = original_save_config

        self.assertEqual(assignments[0]["name"], "HDMI-A-1")
        self.assertEqual(assignments[1]["name"], "HDMI-A-2")
        self.assertEqual(cfg["screens"][0]["output"], "HDMI-A-1")
        self.assertEqual(len(saved_configs), 1)

    def test_start_all_does_not_start_two_screens_on_same_explicit_output(self):
        original_detect_monitors = app_module.detect_monitors

        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.started = []

            def start_screen(self, idx, screen, monitor, flags):
                self.started.append((idx, dict(screen), monitor))

            def _start_unclutter(self):
                pass

            def _stop_unclutter(self):
                pass

            def _ensure_watcher(self):
                pass

        cfg = {
            "screens": [
                {"name": "First", "enabled": True, "output": "HDMI-A-1",
                 "hide_cursor": False, "url": "http://first"},
                {"name": "Second", "enabled": True, "output": "HDMI-A-1",
                 "hide_cursor": False, "url": "http://second"},
            ],
            "chromium_flags": [],
        }

        try:
            app_module.detect_monitors = lambda: self.monitors
            manager = RecordingManager()

            manager.start_all(cfg)
        finally:
            app_module.detect_monitors = original_detect_monitors

        self.assertEqual(manager.started[0][2]["name"], "HDMI-A-1")
        self.assertIsNone(manager.started[1][2])


class ReloadTests(unittest.TestCase):
    def test_git_update_stashes_local_changes_before_pull(self):
        original_which = app_module.shutil.which
        commands = []
        head = {"value": "12968f4"}

        manager = MaintenanceManager()

        def fake_git_text(args, timeout=10):
            if args == ["remote", "get-url", "origin"]:
                return "https://github.com/WEXiT/PiScreenPortal.git"
            if args == ["rev-parse", "--short", "HEAD"]:
                return head["value"]
            if args == ["rev-parse", "--verify", "stash@{0}"]:
                return "stashhash"
            return ""

        def fake_run_git(cmd, env=None, timeout=60):
            commands.append(cmd)
            if cmd[:3] == ["git", "status", "--porcelain"]:
                return True, " M install.sh"
            if cmd[:3] == ["git", "stash", "push"]:
                return True, "Saved working directory and index state"
            if cmd[:2] == ["git", "pull"]:
                head["value"] = "a246407"
                return True, "Updating 12968f4..a246407"
            return True, ""

        try:
            app_module.shutil.which = lambda name: "/usr/bin/git"
            manager._git_text = fake_git_text
            manager._run_git = fake_run_git
            manager._reboot_later = lambda *args, **kwargs: None

            result = manager.update_from_git_and_reboot()
        finally:
            app_module.shutil.which = original_which

        self.assertTrue(result["ok"])
        self.assertTrue(result["local_changes_stashed"])
        self.assertEqual(result["stash_ref"], "stashhash")
        self.assertIn(["git", "status", "--porcelain"], commands)
        self.assertTrue(any(cmd[:3] == ["git", "stash", "push"]
                            for cmd in commands))
        self.assertTrue(any(cmd[:2] == ["git", "pull"] for cmd in commands))
        self.assertFalse(any(cmd[:3] == ["git", "stash", "pop"]
                             for cmd in commands))

    def test_start_screen_uses_managed_window_flags(self):
        original_popen = app_module.subprocess.Popen
        captured = []

        class FakeProcess:
            pid = 1234

            def poll(self):
                return None

        class RecordingManager(KioskManager):
            def _chromium_bin(self):
                return "chromium"

            def _profile_dir(self, idx):
                return f"profile-{idx}"

            def _env(self):
                return {}

        def fake_popen(cmd, **kwargs):
            captured.append(cmd)
            return FakeProcess()

        try:
            app_module.subprocess.Popen = fake_popen
            manager = RecordingManager()
            manager.start_screen(
                0,
                {"name": "Links", "enabled": True, "url": "http://left",
                 "zoom": 1, "reload_interval": 0},
                {"name": "HDMI-A-1", "x": 0, "y": 0,
                 "width": 1920, "height": 1080},
                ["--new-tab", "--window-position=99,99",
                 "--disable-gpu"],
            )
        finally:
            app_module.subprocess.Popen = original_popen

        self.assertIn("--new-window", captured[0])
        self.assertNotIn("--new-tab", captured[0])
        self.assertNotIn("--window-position=99,99", captured[0])
        self.assertIn("--window-position=0,0", captured[0])
        self.assertIn("--ozone-platform=x11", captured[0])
        self.assertIn("--disable-gpu", captured[0])

    def test_start_screen_uses_geometry_refreshed_after_rotation(self):
        original_popen = app_module.subprocess.Popen
        original_detect_monitors = app_module.detect_monitors
        captured_commands = []
        positioned = []

        class FakeProcess:
            pid = 1234

            def poll(self):
                return None

        class RecordingManager(KioskManager):
            def stop_screen(self, idx):
                pass

            def _apply_rotation(self, output, rotation):
                pass

            def _chromium_bin(self):
                return "chromium"

            def _profile_dir(self, idx):
                return f"profile-{idx}"

            def _start_reload_thread(self, idx, interval, pid):
                pass

            def _position_screen_window(self, idx, pid, monitor):
                positioned.append(dict(monitor))
                return True

            def _env(self):
                return {}

        rotated_monitor = {
            "name": "HDMI-A-1", "active": True, "primary": True,
            "x": 0, "y": 0, "width": 1080, "height": 1920,
            "geometry": "1080x1920+0+0",
        }

        def fake_popen(cmd, **kwargs):
            captured_commands.append(cmd)
            return FakeProcess()

        try:
            app_module.subprocess.Popen = fake_popen
            app_module.detect_monitors = lambda: [rotated_monitor]
            manager = RecordingManager()
            manager.start_screen(
                0,
                {"name": "Portrait", "enabled": True, "url": "http://portrait",
                 "rotation": "left", "zoom": 1, "reload_interval": 0},
                {"name": "HDMI-A-1", "active": True, "x": 0, "y": 0,
                 "width": 1920, "height": 1080},
                [],
            )
        finally:
            app_module.subprocess.Popen = original_popen
            app_module.detect_monitors = original_detect_monitors

        self.assertIn("--window-size=1080,1920", captured_commands[0])
        self.assertEqual(positioned[0]["width"], 1080)
        self.assertEqual(positioned[0]["height"], 1920)

    def test_start_screen_repositions_x11_window_after_launch(self):
        original_popen = app_module.subprocess.Popen
        original_run = app_module.subprocess.run
        original_which = app_module.shutil.which
        commands = []

        class FakeProcess:
            pid = 4321

            def poll(self):
                return None

        class RecordingManager(KioskManager):
            def _chromium_bin(self):
                return "chromium"

            def _profile_dir(self, idx):
                return f"profile-{idx}"

            def _env(self):
                return {}

        def fake_popen(cmd, **kwargs):
            return FakeProcess()

        def fake_run(cmd, **kwargs):
            commands.append(cmd)
            if cmd[:3] == ["xdotool", "search", "--pid"]:
                return SimpleNamespace(returncode=0, stdout=b"777\n", stderr=b"")
            return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

        try:
            app_module.subprocess.Popen = fake_popen
            app_module.subprocess.run = fake_run
            app_module.shutil.which = lambda name: "/usr/bin/xdotool" if name == "xdotool" else None
            manager = RecordingManager()
            manager.start_screen(
                0,
                {"name": "Links", "enabled": True, "url": "http://left",
                 "zoom": 1, "reload_interval": 0},
                {"name": "HDMI-A-2", "x": 1920, "y": 0,
                 "width": 1920, "height": 1080},
                [],
            )
        finally:
            app_module.subprocess.Popen = original_popen
            app_module.subprocess.run = original_run
            app_module.shutil.which = original_which

        self.assertIn(["xdotool", "search", "--pid", "4321"], commands)
        self.assertIn(["xdotool", "windowmove", "777", "1920", "0"], commands)
        self.assertIn(["xdotool", "windowsize", "777", "1920", "1080"], commands)
        self.assertIn(["xdotool", "windowraise", "777"], commands)

    def test_window_reposition_falls_back_to_profile_window_search(self):
        original_run = app_module.subprocess.run
        original_which = app_module.shutil.which
        original_window_ids = app_module._chromium_window_ids
        original_window_pid = app_module._window_pid
        original_has_marker = app_module._pid_has_profile_marker
        commands = []

        class RecordingManager(KioskManager):
            def _env(self):
                return {}

        def fake_run(cmd, **kwargs):
            commands.append(cmd)
            if cmd[:3] == ["xdotool", "search", "--pid"]:
                return SimpleNamespace(returncode=1, stdout=b"", stderr=b"")
            return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

        try:
            app_module.subprocess.run = fake_run
            app_module.shutil.which = lambda name: "/usr/bin/xdotool" if name == "xdotool" else None
            app_module._chromium_window_ids = lambda env: ["700", "701"]
            app_module._window_pid = lambda wid, env: {"700": 111, "701": 222}[wid]
            app_module._pid_has_profile_marker = lambda pid, marker: pid == 222 and marker == "chromium-profile-1"

            manager = RecordingManager()
            manager._position_screen_window(
                1,
                4321,
                {"name": "HDMI-A-1", "x": 0, "y": 0,
                 "width": 1920, "height": 1080},
            )
        finally:
            app_module.subprocess.run = original_run
            app_module.shutil.which = original_which
            app_module._chromium_window_ids = original_window_ids
            app_module._window_pid = original_window_pid
            app_module._pid_has_profile_marker = original_has_marker

        self.assertIn(["xdotool", "windowmove", "701", "0", "0"], commands)
        self.assertIn(["xdotool", "windowsize", "701", "1920", "1080"], commands)
        self.assertNotIn(["xdotool", "windowmove", "700", "0", "0"], commands)

    def test_window_reposition_temporarily_removes_fullscreen_with_wmctrl(self):
        original_run = app_module.subprocess.run
        original_which = app_module.shutil.which
        commands = []

        class RecordingManager(KioskManager):
            def _env(self):
                return {}

        def fake_run(cmd, **kwargs):
            commands.append(cmd)
            if cmd[:3] == ["xdotool", "search", "--pid"]:
                return SimpleNamespace(
                    returncode=0, stdout=b"777\n", stderr=b"")
            return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

        try:
            app_module.subprocess.run = fake_run
            app_module.shutil.which = lambda name: (
                f"/usr/bin/{name}" if name in ("xdotool", "wmctrl") else None)
            manager = RecordingManager()

            manager._position_screen_window(
                0,
                4321,
                {"name": "HDMI-A-2", "x": 1920, "y": 0,
                 "width": 1920, "height": 1080},
            )
        finally:
            app_module.subprocess.run = original_run
            app_module.shutil.which = original_which

        wm_id = "0x309"
        self.assertIn(
            ["wmctrl", "-ir", wm_id, "-b", "remove,fullscreen"],
            commands,
        )
        self.assertIn(
            ["wmctrl", "-ir", wm_id, "-e", "0,1920,0,1920,1080"],
            commands,
        )
        self.assertIn(
            ["wmctrl", "-ir", wm_id, "-b", "add,fullscreen"],
            commands,
        )
        self.assertNotIn(
            ["xdotool", "windowmove", "777", "1920", "0"],
            commands,
        )

    def test_reload_targets_only_kiosk_profile_windows(self):
        original_which = app_module.shutil.which
        original_window_ids = app_module._chromium_window_ids
        original_window_pid = app_module._window_pid
        original_has_profile = app_module._pid_has_kiosk_profile
        original_run = app_module.subprocess.run
        sent = []

        def fake_run(cmd, **kwargs):
            if cmd[:3] == ["xdotool", "windowactivate", "--sync"]:
                sent.append(cmd[3])
            return SimpleNamespace(returncode=0)

        try:
            app_module.shutil.which = lambda name: "/usr/bin/xdotool"
            app_module._chromium_window_ids = lambda env: ["101", "102", "103"]
            app_module._window_pid = lambda wid, env: {
                "101": 1001,
                "102": 1002,
                "103": 1003,
            }[wid]
            app_module._pid_has_kiosk_profile = lambda pid: pid in (1001, 1003)
            app_module.subprocess.run = fake_run

            ok = app_module._reload_chromium_windows()
        finally:
            app_module.shutil.which = original_which
            app_module._chromium_window_ids = original_window_ids
            app_module._window_pid = original_window_pid
            app_module._pid_has_kiosk_profile = original_has_profile
            app_module.subprocess.run = original_run

        self.assertTrue(ok)
        self.assertEqual(sent, ["101", "103"])

    def test_reload_falls_back_to_send_event_when_activation_fails(self):
        commands = []

        def fake_run(cmd, **kwargs):
            commands.append(cmd)
            return SimpleNamespace(
                returncode=1 if cmd[1] == "windowactivate" else 0)

        with patch.object(app_module.subprocess, "run", fake_run):
            ok = app_module._send_reload_key("101", {})

        self.assertTrue(ok)
        self.assertEqual(commands[-1], ["xdotool", "key", "--window", "101", "F5"])


class WatcherTests(unittest.TestCase):
    def test_watch_tick_ignores_failed_xrandr_query(self):
        class RecordingManager(KioskManager):
            def _prepare_monitor_layout(self, monitors, cfg=None):
                raise AssertionError("failed query must not alter layout")

        manager = RecordingManager()
        monitors = parse_xrandr_monitors(XRANDR_SAMPLE)
        cfg = {"restart_on_crash": True, "screens": [],
               "chromium_flags": []}
        original_detect_monitors = app_module.detect_monitors

        def failed_query():
            return []

        failed_query.last_query_ok = False
        try:
            app_module.detect_monitors = failed_query
            with manager.lock:
                manager._desired_running = True
                manager._last_monitor_layout = manager._layout_signature(
                    monitors)

            manager._watch_tick(cfg, now=20.0)
        finally:
            app_module.detect_monitors = original_detect_monitors

        self.assertEqual(
            manager._last_monitor_layout,
            manager._layout_signature(monitors),
        )
        self.assertIsNone(manager._pending_monitor_layout)

    def test_hotplug_reconcile_keeps_still_connected_screen_running(self):
        class LiveProcess:
            pid = 100

            def poll(self):
                return None

        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.started = []
                self.verified = []

            def start_screen(self, idx, screen, monitor, flags):
                self.started.append((idx, monitor))

            def _verify_screen_window(self, idx, monitor, repair=True):
                self.verified.append((idx, monitor["name"]))
                return True

            def _start_unclutter(self):
                pass

            def _stop_unclutter(self):
                pass

        manager = RecordingManager()
        two_monitors = parse_xrandr_monitors(XRANDR_SAMPLE)
        cfg = {
            "screens": [
                {"name": "Links", "enabled": True, "output": "HDMI-A-2",
                 "hide_cursor": False, "url": "http://left"},
                {"name": "Rechts", "enabled": True, "output": "HDMI-A-1",
                 "hide_cursor": False, "url": "http://right"},
            ],
            "chromium_flags": [],
        }
        manager.processes = {0: LiveProcess(), 1: LiveProcess()}
        manager.process_outputs = {0: "HDMI-A-2", 1: "HDMI-A-1"}

        manager._reconcile_screens(
            cfg, [two_monitors[0]], restart_existing=False)

        self.assertEqual(manager.verified, [(0, "HDMI-A-2")])
        self.assertEqual(manager.started, [(1, None)])

    def test_watch_tick_accepts_chromium_profile_after_launcher_pid_exits(self):
        class ExitedLauncher:
            pid = 100

            def poll(self):
                return 0

        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.started = []

            def _profile_process_lines(self, idx):
                return ["200 /usr/lib/chromium/chromium chromium-profile-0"]

            def _verify_screen_window(self, idx, monitor, repair=True):
                return True

            def start_screen(self, idx, screen, monitor, flags):
                self.started.append(idx)

        manager = RecordingManager()
        monitors = parse_xrandr_monitors(XRANDR_SAMPLE)
        cfg = {
            "restart_on_crash": True,
            "screens": [
                {"name": "Links", "enabled": True, "output": "HDMI-A-2",
                 "hide_cursor": False, "url": "http://left"},
            ],
            "chromium_flags": [],
        }
        manager.processes = {0: ExitedLauncher()}
        manager.process_outputs = {0: "HDMI-A-2"}
        with manager.lock:
            manager._desired_running = True
            manager._last_monitor_layout = manager._layout_signature(monitors)

        manager._watch_tick(cfg, monitors, now=20.0)

        self.assertEqual(manager.started, [])

    def test_watch_tick_respawns_live_process_without_visible_window(self):
        class LiveProcess:
            pid = 100

            def poll(self):
                return None

        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.started = []

            def _verify_screen_window(self, idx, monitor, repair=True):
                return False

            def start_screen(self, idx, screen, monitor, flags):
                self.started.append((idx, monitor["name"]))

        manager = RecordingManager()
        monitors = parse_xrandr_monitors(XRANDR_SAMPLE)
        cfg = {
            "restart_on_crash": True,
            "screens": [
                {"name": "Links", "enabled": True, "output": "HDMI-A-2",
                 "hide_cursor": False, "url": "http://left"},
            ],
            "chromium_flags": [],
        }
        manager.processes = {0: LiveProcess()}
        manager.process_outputs = {0: "HDMI-A-2"}
        with manager.lock:
            manager._desired_running = True
            manager._last_monitor_layout = manager._layout_signature(monitors)

        manager._watch_tick(cfg, monitors, now=20.0)

        self.assertEqual(manager.started, [(0, "HDMI-A-2")])

    def test_watch_tick_waits_for_hotplug_layout_to_stabilize(self):
        class RecordingManager(KioskManager):
            HOTPLUG_STABLE_SECONDS = 4.0

            def __init__(self):
                super().__init__()
                self.reconciled_layouts = []

            def _reconcile_screens(self, cfg, monitors,
                                   restart_existing=False):
                self.reconciled_layouts.append((
                    [monitor["name"] for monitor in monitors],
                    restart_existing,
                ))

        manager = RecordingManager()
        two_monitors = parse_xrandr_monitors(XRANDR_SAMPLE)
        one_monitor = [two_monitors[0]]
        cfg = {"restart_on_crash": False, "screens": [], "chromium_flags": []}
        original_detect_monitors = app_module.detect_monitors
        current_monitors = {"value": two_monitors}

        try:
            app_module.detect_monitors = lambda: current_monitors["value"]
            with manager.lock:
                manager._desired_running = True
                manager._last_monitor_layout = manager._layout_signature(two_monitors)

            current_monitors["value"] = one_monitor
            manager._watch_tick(cfg, one_monitor, now=10.0)
            self.assertEqual(manager.reconciled_layouts, [])

            current_monitors["value"] = two_monitors
            manager._watch_tick(cfg, two_monitors, now=15.0)
            self.assertEqual(manager.reconciled_layouts, [])

            manager._watch_tick(cfg, two_monitors, now=20.0)
        finally:
            app_module.detect_monitors = original_detect_monitors

        self.assertEqual(
            manager.reconciled_layouts,
            [(["HDMI-A-2", "HDMI-A-1"], False)],
        )

    def test_watch_tick_does_not_respawn_two_screens_on_same_explicit_output(self):
        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.started = []

            def start_screen(self, idx, screen, monitor, flags):
                self.started.append((idx, monitor))

        manager = RecordingManager()
        monitors = parse_xrandr_monitors(XRANDR_SAMPLE)
        cfg = {
            "restart_on_crash": True,
            "screens": [
                {"name": "Links", "enabled": True, "output": "HDMI-A-1",
                 "hide_cursor": False, "url": "http://left"},
                {"name": "New screen", "enabled": True, "output": "HDMI-A-1",
                 "hide_cursor": False, "url": "http://right"},
            ],
            "chromium_flags": [],
        }
        with manager.lock:
            manager._desired_running = True
            manager._last_monitor_layout = manager._layout_signature(monitors)

        manager._watch_tick(cfg, monitors)

        self.assertEqual(len(manager.started), 1)
        self.assertEqual(manager.started[0][1]["name"], "HDMI-A-1")

    def test_watch_tick_respawns_under_apply_lock(self):
        class RecordingLock:
            def __init__(self):
                self.depth = 0

            def __enter__(self):
                self.depth += 1
                return self

            def __exit__(self, exc_type, exc, tb):
                self.depth -= 1

            @property
            def locked(self):
                return self.depth > 0

        class RecordingManager(KioskManager):
            def __init__(self):
                super().__init__()
                self.apply_lock = RecordingLock()
                self.started_under_lock = []

            def start_screen(self, idx, screen, monitor, flags):
                self.started_under_lock.append(self.apply_lock.locked)

        manager = RecordingManager()
        monitors = parse_xrandr_monitors(XRANDR_SAMPLE)
        cfg = {
            "restart_on_crash": True,
            "screens": [
                {"name": "Links", "enabled": True, "output": "HDMI-A-2",
                 "hide_cursor": False, "url": "http://left"},
            ],
            "chromium_flags": [],
        }
        with manager.lock:
            manager._desired_running = True
            manager._last_monitor_layout = manager._layout_signature(monitors)

        manager._watch_tick(cfg, monitors)

        self.assertEqual(manager.started_under_lock, [True])


if __name__ == "__main__":
    unittest.main()
