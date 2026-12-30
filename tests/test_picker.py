"""No desktop, network or package manager needed."""
import io
import json
import os
from pathlib import Path
import shutil
import struct
import tarfile
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile
import zlib

import library
import picker
import preferences
import trial_guard as guard
import association


def frame():
    return (struct.pack("<4I", 0x72756358, 16, 1, 1)
            + struct.pack("<3I", 0xfffd0002, 24, 28)
            + struct.pack("<9I", 36, 0xfffd0002, 24, 1, 1, 1, 0, 0, 0)
            + bytes([0, 0, 128, 128]))


class PickerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.enterContext(patch.multiple(picker, START=self.home / "autostart.lua",
                                         LAUNCHER=self.home / "applications/studio.desktop",
                                         LOGIN_HOOK=self.home / "post-boot.d/studio", SNAPSHOT=self.home / "before",
                                         THEME_HOOK=self.home / "hooks/theme-set.d/cursor-studio",
                                         THEME_NAME=self.home / "theme.name"))
        self.enterContext(patch.multiple(library, ICONS=(self.home / "icons",),
                                         PACKS=self.home / "packs", CACHE=self.home / "cache"))
        self.enterContext(patch.object(picker, "current", return_value=("Adwaita", 24)))
        self.activate = self.enterContext(patch.object(picker, "activate"))
        self.enterContext(patch.object(picker, "theme_context", return_value=dict(current="nord", mode="dark", themes=["nord","tokyo-night"],hookInstalled=False)))
        picker.THEME_NAME.write_text("nord\n")
        picker.START.write_text("-- user's settings\n")
        folder = library.ICONS[0] / "Hackneyed/cursors"
        folder.mkdir(parents=True)
        (folder / "left_ptr").write_bytes(frame())

    def test_catalog(self):
        self.assertEqual(len(library.CATALOG), 266)
        self.assertEqual(list(library.CATALOG)[:2], ["Tint-Tokyo-Night", "Tint-Tokyo-Night-Left"])
        self.assertEqual(set(library.SOURCES), {src for label, src in library.CATALOG.values()})
        self.assertLessEqual(set(library.FOLDERS), set(library.CATALOG))
        self.assertEqual(sum(library.theme_metadata(name)["leftHanded"] for name in library.CATALOG), 96)
        families = list(dict.fromkeys(library.theme_metadata(name)["family"] for name in library.CATALOG))
        self.assertEqual(families[:4], ["Tint", "Tint Arc", "Tint Tail", "Bibata Modern"])
        for name in library.CATALOG:
            self.assertEqual(len(list((library.ROOT / "previews" / name).glob("*.png"))), 4, name)
        self.assertEqual([name for name in library.CATALOG if not library.theme_metadata(name)["family"]], ["Adwaita"])
        self.assertEqual(set(json.loads((library.ROOT / "i18n/en.json").read_text())),
                         set(json.loads((library.ROOT / "i18n/ar.json").read_text())))

    def test_menu_round_trip(self):
        shared = self.home / "omarchy-menu.jsonc"
        shared.write_text("{ /* other menu settings */ }")
        picker.menu(True)
        picker.menu(True)
        self.assertEqual(picker.LAUNCHER.resolve(), picker.LAUNCHER_SOURCE)
        shared.write_text("{ /* concurrent edit */ }")
        picker.menu(False)
        self.assertFalse(picker.LAUNCHER.is_symlink())
        self.assertEqual(shared.read_text(), "{ /* concurrent edit */ }")

    def test_launcher_is_offered_once(self):
        picker.run("theme-switch", "nord")
        self.assertEqual(picker.LAUNCHER.resolve(), picker.LAUNCHER_SOURCE)
        picker.run("menu-remove")
        picker.run("theme-switch", "nord")
        picker.run("list")
        self.assertFalse(picker.LAUNCHER.is_symlink())
        picker.run("menu-add")
        self.assertTrue(picker.LAUNCHER.is_symlink())

    def test_launcher_offer_respects_an_existing_file(self):
        picker.LAUNCHER.parent.mkdir()
        picker.LAUNCHER.write_text("Existing launcher")
        picker.run("list")
        picker.run("list")
        self.assertEqual(picker.LAUNCHER.read_text(), "Existing launcher")
        self.assertTrue((self.home / "launcher-offered").is_file())

    def test_launcher_collision(self):
        picker.LAUNCHER.parent.mkdir()
        picker.LAUNCHER.write_text("Existing launcher")
        with self.assertRaises(ValueError):
            picker.menu(True)
        picker.menu(False)
        self.assertEqual(picker.LAUNCHER.read_text(), "Existing launcher")

    def test_conflicts(self):
        picker.START.write_text(picker.BEGIN)
        with self.assertRaises(ValueError):
            picker.change("Hackneyed", 32)
        self.activate.assert_not_called()

    def test_apply_restore(self):
        before = picker.START.stat()
        picker.change("Hackneyed", 32)
        self.assertEqual(picker.LOGIN_HOOK.read_text(), picker.login_script("Hackneyed", 32))
        self.assertEqual(before.st_ino, picker.START.stat().st_ino)
        self.assertEqual(before.st_mtime_ns, picker.START.stat().st_mtime_ns)
        picker.START.write_text("-- user's settings\n-- later edit\n")
        picker.change()
        self.activate.assert_called_with("Adwaita", 24)
        self.assertEqual(picker.START.read_text(), "-- user's settings\n-- later edit\n")
        self.assertFalse(picker.SNAPSHOT.exists())
        self.assertFalse(picker.LOGIN_HOOK.is_symlink())

    def test_independent_editor_during_apply_restore_and_rollback(self):
        # Simulate an editor's atomic save after the plugin has read startup.
        def save_from_editor(*args):
            new = self.home / "editor-save"
            new.write_text(picker.START.read_text() + "-- editor change\n")
            new.replace(picker.START)
        self.activate.side_effect = save_from_editor
        picker.change("Hackneyed", 32)
        picker.change()
        def fail_after_edit(*args):
            save_from_editor()
            raise RuntimeError("desktop offline")
        with patch.object(picker, "activate", side_effect=fail_after_edit):
            with self.assertRaises(RuntimeError):
                picker.change("Hackneyed", 36)
        self.assertEqual(picker.START.read_text().count("-- editor change"), 4)
        self.assertFalse(picker.LOGIN_HOOK.is_symlink())

    def test_default_theme_follows_the_selection_for_x11_applications(self):
        link = library.ICONS[0] / "default/index.theme"
        picker.change("Hackneyed", 32)
        self.assertEqual(link.read_text(), picker.default_theme("Hackneyed"))
        self.assertIn("\nInherits=Hackneyed\n", link.read_text())
        self.assertIsNone(library.installed("default"))
        self.assertNotIn("default", [row["key"] for row in library.listing("Hackneyed")])
        picker.change()
        self.assertFalse(link.parent.exists())

    def test_default_theme_of_the_user_is_never_replaced(self):
        folder = library.ICONS[0] / "default"
        link = folder / "index.theme"
        folder.mkdir()
        for own in ("[Icon Theme]\nInherits=Adwaita\n", picker.default_theme("Hackneyed") + "# mine\n"):
            link.write_text(own)
            picker.change("Hackneyed", 32)
            picker.change()
            self.assertEqual(link.read_text(), own)
        link.write_text(picker.default_theme("Hackneyed"))
        (folder / "cursors").mkdir()
        self.assertFalse(picker.follow_default(None))
        self.assertTrue(link.exists())
        (folder / "cursors").rmdir()
        link.unlink()
        folder.rmdir()
        folder.symlink_to(library.ICONS[0] / "Hackneyed")
        self.assertFalse(picker.follow_default("Hackneyed"))
        self.assertFalse((library.ICONS[0] / "Hackneyed/index.theme").exists())
        with patch("sys.stderr", io.StringIO()):
            folder.unlink()
            self.assertFalse(picker.follow_default("../escape"))

    def test_startup_edit_after_read_before_cursor_install(self):
        def edit_during_install(name):
            replacement = self.home / "new-startup.lua"
            replacement.write_text("-- newest editor version\n")
            replacement.replace(picker.START)
        with patch.object(library, "install", side_effect=edit_during_install):
            picker.change("Hackneyed", 32)
        self.assertEqual(picker.START.read_text(), "-- newest editor version\n")
        self.assertEqual(picker.LOGIN_HOOK.read_text(), picker.login_script("Hackneyed", 32))

    def test_legacy_block(self):
        original = picker.make_block("Hackneyed", 36)
        picker.START.write_text(picker.INCLUDE)
        managed = picker.START.with_name("cursor-studio.lua")
        managed.write_text(original)
        picker.change("Hackneyed", 48)
        self.assertEqual(managed.read_text(), picker.make_block("Hackneyed", 48))
        picker.change()
        self.assertEqual(picker.START.read_text(), picker.INCLUDE)
        self.assertEqual(managed.read_text(), original)
        self.assertFalse(picker.LOGIN_HOOK.is_symlink())

    def test_rollback(self):
        self.activate.side_effect = [RuntimeError(), None]
        with self.assertRaises(RuntimeError):
            picker.change("Hackneyed", 32)
        self.activate.assert_called_with("Adwaita", 24)
        self.assertFalse(picker.SNAPSHOT.exists())
        self.assertEqual(picker.START.read_text(), "-- user's settings\n")
        self.assertFalse(picker.LOGIN_HOOK.is_symlink())

    def test_unmanaged_settings_file(self):
        picker.LOGIN_HOOK.parent.mkdir()
        picker.LOGIN_HOOK.write_text("# user hook")
        with self.assertRaises(ValueError):
            picker.change("Hackneyed", 32)
        self.assertEqual(picker.LOGIN_HOOK.read_text(), "# user hook")
        self.assertFalse(picker.SNAPSHOT.exists())
        self.activate.assert_not_called()

    def test_restore_legacy_snapshot(self):
        original = picker.make_block("Hackneyed", 36)
        picker.START.write_text(original)
        picker.SNAPSHOT.write_text(json.dumps(dict(name="Adwaita", size=24, block="")))
        with self.assertRaises(picker.LegacyStartupError):
            picker.change()
        self.assertEqual(picker.START.read_text(), original)
        self.assertTrue(picker.SNAPSHOT.is_file())
        picker.START.write_text("-- edited by user\n")
        picker.change()
        self.activate.assert_called_with("Adwaita", 24)
        self.assertEqual(picker.START.read_text(), "-- edited by user\n")

    def test_beta_loader_without_original_override(self):
        managed = picker.START.with_name("cursor-studio.lua")
        picker.START.write_text(picker.INCLUDE)
        managed.write_text(picker.make_block("Hackneyed", 36))
        picker.SNAPSHOT.write_text(json.dumps(dict(name="Adwaita", size=24, block="", managed=None)))
        picker.change()
        self.assertEqual(managed.read_text(), picker.EMPTY_LOADER)
        self.assertEqual(picker.START.read_text(), picker.INCLUDE)
        picker.change("Hackneyed", 48)
        self.assertEqual(managed.read_text(), picker.make_block("Hackneyed", 48))

    def test_preferences_round_trip(self):
        picker.run("layout", "list")
        picker.run("favorite", "Hackneyed")
        picker.run("apply", "Hackneyed", "36")
        state = picker.run("list")["preferences"]
        self.assertEqual(state["layout"], "list")
        self.assertEqual(state["favorites"], ["Hackneyed"])
        self.assertEqual(state["recent"], ["Hackneyed"])
        self.assertEqual(state["sizes"], {"Hackneyed": 36})
        picker.run("favorite", "Hackneyed")
        self.assertEqual(preferences.load(picker.preference_path())["favorites"], [])
        with self.assertRaises(ValueError):
            picker.run("favorite", "<img src=x>")

    def test_preferences_invalid_data(self):
        path = picker.preference_path()
        path.write_text(json.dumps(dict(layout="unknown", favorites=["Adwaita", "Adwaita", 7, "<b>"],
                                        recent=["Hackneyed"], sizes={"Hackneyed": 32, "Adwaita": False})))
        state = preferences.load(path)
        self.assertEqual(state["layout"], "grid")
        self.assertEqual(state["favorites"], ["Adwaita"])
        self.assertEqual(state["sizes"], {"Hackneyed": 32})

    def test_handedness(self):
        rows = {row["key"]: row for row in library.listing("Hackneyed")}
        for name in ("Bibata-Original-Ice-Right", "Nordzy-cursors-white-lefthand", "phinger-cursors-dark-left",
                     "ComixCursors-LH-Slim-Blue", "LHackneyed-Dark"):
            self.assertTrue(rows[name]["leftHanded"])
            self.assertEqual(rows[name]["status"], "download")
            right = next(r for r in rows.values() if r["label"] == rows[name]["label"] and not r["leftHanded"])
            self.assertEqual(right["family"], rows[name]["family"])
        for name in ("capitaine-cursors-light", "Nordzy-cursors-white", "ComixCursors-Slim-Blue", "macOS-White"):
            self.assertFalse(library.theme_metadata(name)["leftHanded"])
        self.assertEqual(library.theme_metadata("ComixCursors-LH-Opaque-Blue"),
                         dict(label="ComixCursors-Opaque-Blue", family="Comix", leftHanded=True))
        for name, expected in (
                ("Tint-Tokyo-Night", dict(label="Tint Tokyo Night", family="Tint", leftHanded=False)),
                ("Tint-Arc-Nord", dict(label="Tint Arc Nord", family="Tint Arc", leftHanded=False)),
                ("Tint-Tail-Catppuccin-Latte-Left",
                 dict(label="Tint Tail Catppuccin Latte", family="Tint Tail", leftHanded=True))):
            self.assertEqual(library.theme_metadata(name), expected)

    def test_families(self):
        for name, family in (("macOS", "Apple Cursor"), ("macOS-White", "Apple Cursor"), ("macOS-BigSur", ""),
                             ("BreezeX-RosePineDawn-Linux", "Rosé Pine"), ("BreezeX-Dark", "BreezeX"),
                             ("breeze_cursors", "Breeze"), ("catppuccin-mocha-sky-cursors", "Catppuccin"),
                             ("oreo_spark_lime_cursors", "Oreo"), ("Quintom_Ink", "Quintom")):
            self.assertEqual(library.theme_metadata(name)["family"], family)

    def test_retired_catalog_themes_stay_available_when_installed(self):
        folder = library.ICONS[0] / "Quintom_Ink/cursors"
        folder.mkdir(parents=True)
        (folder / "left_ptr").write_bytes(frame())
        row = next(r for r in library.listing("Quintom_Ink") if r["key"] == "Quintom_Ink")
        self.assertEqual((row["status"], row["curated"], row["current"]), ("installed", False, True))
        with patch.object(library, "fetch") as fetch:
            with self.assertRaises(ValueError):
                picker.run("download", "Quintom_Ink")
            fetch.assert_not_called()

    def test_progress_messages(self):
        with patch.object(library, "download", return_value=b"raw"), \
             patch.object(library, "prepare"), patch.object(picker, "report_progress") as progress:
            picker.run("download", "Hackneyed")
        self.assertEqual([call.args[0] for call in progress.call_args_list], ["fetch", "prepare", "done"])
        self.assertEqual(progress.call_args.args[1:3], (1, 1))

    def test_invalid_inputs(self):
        for name in ("../file", 'Unsafe")', "';exit", "<img src=x>", "a\nb"):
            with self.assertRaises(ValueError):
                picker.change(name, 32)
        for size in (9999, 0, -1):
            with self.assertRaises(ValueError):
                picker.change("Hackneyed", size)
        self.activate.assert_not_called()

    def test_retired_themes(self):
        name = "Alkano-Sky"
        old = library.ICONS[0] / name / "cursors"
        old.mkdir(parents=True)
        (old / "left_ptr").write_bytes(frame())
        library.PACKS.mkdir()
        (library.PACKS / (name + ".tar.gz")).touch()
        self.assertNotIn(name, [r["key"] for r in library.listing("Hackneyed")])
        self.assertTrue((old / "left_ptr").exists())
        with patch.object(library, "fetch") as fetch:
            with self.assertRaises(ValueError):
                picker.run("download", name)
            with self.assertRaises(ValueError):
                picker.change(name, 32)
            fetch.assert_not_called()
        self.activate.assert_not_called()

    def test_no_implicit_network_and_previews(self):
        with patch.object(library, "fetch") as fetch:
            data = picker.run("list")
            fetch.assert_not_called()
        self.assertFalse(data["complete"])
        entry = next(row for row in data["rows"] if row["key"] == "Hackneyed")
        self.assertTrue(entry["images"][0].endswith("left_ptr.png"))
        self.assertTrue(library.png(frame()).startswith(b"\x89PNG"))

    def test_trial_revert_preserves_startup_and_snapshot(self):
        previous = picker.START.read_text()
        with patch.object(picker, "launch_watchdog") as watchdog:
            result = picker.run("trial-start", "Hackneyed", "36")
        trial = result["trial"]
        watchdog.assert_called_once()
        self.assertEqual(trial["duration"], 10)
        self.activate.assert_called_with("Hackneyed", 36)
        self.assertEqual(picker.START.read_text(), previous)
        self.assertFalse(picker.SNAPSHOT.exists())
        self.assertEqual(picker.run("trial-revert", trial["token"]), {"reverted": True})
        self.activate.assert_called_with("Adwaita", 24)
        self.assertFalse(picker.trial_path().exists())
        self.assertFalse(picker.preference_path().exists())

    def test_keep_trial_uses_original_snapshot(self):
        with patch.object(picker, "launch_watchdog"):
            trial = picker.run("trial-start", "Hackneyed", "36")["trial"]
        with patch.object(picker, "current", return_value=("Hackneyed", 36)):
            result = picker.run("trial-keep", trial["token"])
        self.assertTrue(result["kept"])
        saved = json.loads(picker.SNAPSHOT.read_text())
        self.assertEqual((saved["name"], saved["size"]), ("Adwaita",24))
        self.assertFalse(picker.trial_path().exists())
        self.assertEqual(preferences.load(picker.preference_path())["sizes"]["Hackneyed"], 36)

    def test_trial_expiry_and_stale_token(self):
        with patch.object(picker, "launch_watchdog"):
            trial = picker.run("trial-start", "Hackneyed", "36")["trial"]
        self.assertTrue(picker.run("trial-keep", "0" * 24)["trialExpired"])
        self.assertTrue(picker.trial_path().exists())
        state = guard.read_trial(picker.trial_path())
        state["expires"] = 0
        picker.atomic(picker.trial_path(), json.dumps(state))
        self.assertTrue(picker.run("trial-keep", trial["token"])["trialExpired"])
        self.activate.assert_called_with("Adwaita", 24)
        self.assertFalse(picker.SNAPSHOT.exists())

    def test_trial_watchdog_failure_changes_nothing(self):
        with patch.object(picker, "launch_watchdog", side_effect=RuntimeError("service unavailable")):
            with self.assertRaises(RuntimeError):
                picker.run("trial-start", "Hackneyed", "36")
        self.activate.assert_not_called()
        self.assertFalse(picker.trial_path().exists())

    def test_trial_respects_newer_external_selection(self):
        with patch.object(picker, "launch_watchdog"):
            trial = picker.run("trial-start", "Hackneyed", "36")["trial"]
        self.activate.reset_mock()
        with patch.object(picker, "current", return_value=("CustomCursor", 48)):
            picker.run("trial-revert", trial["token"])
        self.activate.assert_not_called()
        self.assertFalse(picker.trial_path().exists())

    def test_associations_precedence_and_local_only(self):
        picker.run("association-save", "theme:nord", "Hackneyed", "36")
        picker.run("association-save", "mode:dark", "Hackneyed", "48")
        picker.THEME_HOOK.parent.mkdir(parents=True)
        picker.THEME_HOOK.write_text(picker.HOOK_CONTENT)
        picker.run("auto-switch", "on")
        self.assertFalse(picker.THEME_HOOK.exists())
        self.assertTrue(preferences.load(picker.preference_path())["autoSwitch"])
        with patch.object(picker, "command", return_value="dark"), patch.object(picker, "change") as apply:
            with patch.object(library, "fetch") as fetch:
                self.assertTrue(picker.run("theme-switch", "nord")["matched"])
                apply.assert_called_once_with("Hackneyed", 36)
                fetch.assert_not_called()
                self.assertFalse(picker.run("theme-switch", "stale-theme")["matched"])
            picker.run("association-remove", "theme:nord")
            self.assertTrue(picker.run("theme-switch", "nord")["matched"])
            apply.assert_called_with("Hackneyed", 48)
        picker.run("auto-switch", "off")
        self.assertFalse(picker.THEME_HOOK.exists())
        self.assertFalse(preferences.load(picker.preference_path())["autoSwitch"])

    def test_save_then_enable_current_assignment(self):
        args = ("association-save", "theme:nord", "Hackneyed", "40")
        saved = picker.run(*args)
        self.assertFalse(saved["applied"])
        self.assertFalse(saved["preferences"]["autoSwitch"])
        self.activate.assert_not_called()
        enabled = picker.run(*args, "enable")
        self.assertTrue(enabled["applied"])
        self.activate.assert_called_once_with("Hackneyed", 40)
        self.assertEqual(enabled["size"], 40)
        self.assertTrue(enabled["canRestore"])
        self.assertTrue(preferences.load(picker.preference_path())["autoSwitch"])

    def test_match_every_theme_with_one_family(self):
        self.assertEqual(library.family_cursor("Tint Arc", "tokyo-night"), "Tint-Arc-Tokyo-Night")
        self.assertEqual(library.family_cursor("Tint", "rose-pine", True), "Tint-Rose-Pine-Left")
        for family, slug in (("Tint", "mine"), ("Bibata Modern", "ice"), ("Tint", "arc-nord"), ("Tint", "nord-left")):
            self.assertIsNone(library.family_cursor(family, slug), (family, slug))
        context = dict(current="nord", mode="dark", themes=["nord", "tokyo-night", "mine"], hookInstalled=False)
        fetched = []

        def download(source, progress=None):
            fetched.append(source)
            if source == "Tint-Arc-Tokyo-Night":
                raise OSError("offline")
            return self.write_tar("raw.tar.gz", [(source + "/cursors/left_ptr", frame())]).read_bytes()

        picker.run("association-save", "theme:mine", "Hackneyed", "24")
        picker.run("association-save", "theme:nord", "Hackneyed", "24")
        picker.run("association-save", "mode:dark", "Hackneyed", "24")
        with patch.object(picker, "theme_context", return_value=context), patch.object(library, "download", download):
            for bad in (("Bibata Modern", "32", "right"), ("Tint Arc", "0", "right"), ("Tint Arc", "32", "both"), ("Tint Arc", "32")):
                with self.assertRaises(ValueError):
                    picker.run("match-family", *bad)
            self.assertEqual(fetched, [])
            self.activate.assert_not_called()
            result = picker.run("match-family", "Tint Arc", "32", "right")
        self.assertEqual(fetched, ["Tint-Arc-Nord", "Tint-Arc-Tokyo-Night"])
        self.assertEqual(result["failed"], ["Tint-Arc-Tokyo-Night"])
        self.assertEqual(result["matched"], dict(themes=1, replaced=1, missing=["tokyo-night"], unmatched=["mine"], applied=True))
        saved = preferences.load(picker.preference_path())
        self.assertTrue(saved["autoSwitch"])
        self.assertEqual(saved["associations"], {"theme:nord": {"theme": "Tint-Arc-Nord", "size": 32},
                                                 "theme:mine": {"theme": "Hackneyed", "size": 24},
                                                 "mode:dark": {"theme": "Hackneyed", "size": 24}})
        self.activate.assert_called_once_with("Tint-Arc-Nord", 32)
        self.assertTrue(library.installed("Tint-Arc-Nord"))
        rows = {row["key"]: row for row in result["rows"]}
        self.assertEqual(rows["Tint-Arc-Nord"]["status"], "installed")

    def test_other_theme_and_shadowed_default_wait(self):
        with patch.object(picker, "command", return_value="dark"):
            future = picker.run("association-save", "theme:tokyo-night", "Hackneyed", "36", "enable")
            self.assertFalse(future["applied"])
            self.activate.assert_not_called()
            fallback = picker.run("association-save", "mode:dark", "Hackneyed", "32")
            self.assertTrue(fallback["applied"])
            picker.run("association-save", "theme:nord", "Hackneyed", "48")
            self.activate.reset_mock()
            shadowed = picker.run("association-save", "mode:dark", "Hackneyed", "48")
            self.assertFalse(shadowed["applied"])
            self.activate.assert_not_called()

    def test_assignment_survives_desktop_apply_failure(self):
        with patch.object(picker, "change", side_effect=RuntimeError("desktop unavailable")):
            result = picker.run("association-save", "theme:nord", "Hackneyed", "40", "enable")
        self.assertTrue(result["applyFailed"])
        self.assertFalse(result["applied"])
        saved = preferences.load(picker.preference_path())
        self.assertEqual(saved["associations"]["theme:nord"], {"theme": "Hackneyed", "size": 40})
        self.assertTrue(saved["autoSwitch"])

    def test_unavailable_association_and_custom_hook(self):
        with self.assertRaises(ValueError):
            picker.run("association-save", "mode:dark", "Bibata-Modern-Ice", "24")
        with self.assertRaises(ValueError):
            picker.run("association-save", "../theme", "Hackneyed", "24")
        picker.THEME_HOOK.parent.mkdir(parents=True)
        picker.THEME_HOOK.write_text("# user's custom hook")
        picker.run("auto-switch", "on")
        self.assertEqual(picker.THEME_HOOK.read_text(), "# user's custom hook")
        state = preferences.load(picker.preference_path())
        state["autoSwitch"] = True
        preferences.save(picker.preference_path(), state)
        picker.run("auto-switch", "off")
        self.assertFalse(preferences.load(picker.preference_path())["autoSwitch"])
        self.assertEqual(picker.THEME_HOOK.read_text(), "# user's custom hook")
        self.assertEqual(association.choose({"mode:light":{"size":32}}, "nord", "dark"), None)

    def test_theme_switch_disabled_and_legacy_migration(self):
        picker.THEME_HOOK.parent.mkdir(parents=True)
        picker.THEME_HOOK.write_text(picker.HOOK_CONTENT)
        with patch.object(picker, "change") as apply:
            self.assertFalse(picker.run("theme-switch", "nord")["matched"])
            apply.assert_not_called()
        self.assertFalse(picker.THEME_HOOK.exists())

    def test_theme_match_reapplies_runtime_if_gtk_already_matches(self):
        picker.run("association-save", "theme:nord", "Hackneyed", "36")
        picker.run("auto-switch", "on")
        with patch.object(picker, "command", return_value="dark"), \
             patch.object(picker, "current", return_value=("Hackneyed",36)), \
             patch.object(picker, "change") as apply:
            self.assertTrue(picker.run("theme-switch", "nord")["matched"])
            apply.assert_called_once_with("Hackneyed",36)

    def test_download_progress_meter(self):
        updates = []
        library.read_progress(io.BytesIO(b"\r### 10.0%\r##### 52.5%\r##### 52.5%\r######## 100.0%\n"), updates.append)
        self.assertEqual(updates, [10, 52, 100])

    def test_first_run_previews_without_downloads(self):
        with patch.object(library, "fetch") as fetch:
            rows = library.listing("Adwaita")
            fetch.assert_not_called()
        for row in rows:
            if row["curated"] and row["status"] == "download":
                self.assertEqual(len(row["images"]), 4)
                for image in row["images"]:
                    self.assertIn("/previews/", image)
                    self.assertNotIn("/icons/", image)
        self.assertFalse(library.PACKS.exists())

    def test_checksum(self):
        with patch.object(library, "fetch", return_value=b"corrupt"):
            with self.assertRaises(ValueError):
                library.download("Qogir-cursors")

    def test_pack_boundary(self):
        library.PACKS.mkdir()
        with tarfile.open(library.pack_path("Vimix-cursors"), "w:gz") as archive:
            for path in ["../../outside", "cursors/left_ptr", "cursors/../../escape"]:
                item = tarfile.TarInfo(path)
                item.size = len(frame())
                archive.addfile(item, io.BytesIO(frame()))
            item = tarfile.TarInfo("cursors/bad")
            item.type = tarfile.SYMTYPE
            item.linkname = "../../outside"
            archive.addfile(item)
        library.install("Vimix-cursors")
        self.assertTrue(library.installed("Vimix-cursors"))
        self.assertFalse(list(self.home.rglob("bad")))
        self.assertFalse(list(self.home.rglob("outside")))
        self.assertFalse(list(self.home.rglob("escape")))

    def test_zip_release(self):
        name = "catppuccin-mocha-blue-cursors"
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w") as archive:
            archive.writestr(name + "/cursors/default", frame())
            archive.writestr(name + "/hyprcursors/left_ptr", frame())
            archive.writestr(name + "/cursors/../../escape", frame())
            for alias, target in (("left_ptr", "default"), ("bad", "../../outside")):
                link = zipfile.ZipInfo(name + "/cursors/" + alias)
                link.external_attr = 0o120777 << 16
                archive.writestr(link, target)
        library.prepare(name, raw.getvalue())
        library.install(name)
        cursors = library.ICONS[0] / name / "cursors"
        self.assertEqual(sorted(path.name for path in cursors.iterdir()), ["default", "left_ptr"])
        self.assertEqual(cursors.joinpath("left_ptr").readlink(), Path("default"))
        self.assertFalse(list(self.home.rglob("escape")))

    def write_tar(self, name, members):
        path = self.home / name
        with tarfile.open(path, "w:gz") as archive:
            for member, content in members:
                item = tarfile.TarInfo(member)
                if isinstance(content, str):
                    item.type, item.linkname = tarfile.SYMTYPE, content
                    archive.addfile(item)
                else:
                    item.size = len(content)
                    archive.addfile(item, io.BytesIO(content))
        return path

    def test_import_candidates_come_from_the_download_folder(self):
        downloads = self.home / "Saved Files"
        downloads.mkdir()
        (self.home / "user-dirs.dirs").write_text('XDG_DESKTOP_DIR="$HOME/Desktop"\nXDG_DOWNLOAD_DIR="$HOME/Saved Files"\n')
        cursor = [("Theme/cursors/left_ptr", frame())]
        with patch.dict("os.environ", XDG_CONFIG_HOME=str(self.home)), patch.object(library, "HOME", self.home):
            self.assertEqual(library.downloads_folder(), downloads)
            self.write_tar("Saved Files/old.tar.gz", cursor)
            self.write_tar("Saved Files/Theme.TAR.GZ", cursor)
            self.write_tar("Saved Files/project.tar.gz", [("src/main.py", b"print()")])
            with zipfile.ZipFile(downloads / "new.zip", "w") as archive:
                archive.writestr("Pack/Theme/cursors/left_ptr", frame())
            with zipfile.ZipFile(downloads / "hypr.zip", "w") as archive:
                archive.writestr("Glass/manifest.hl", "name = Glass\n")
            with zipfile.ZipFile(downloads / "photos.zip", "w") as archive:
                archive.writestr("holiday/cursors.txt", b"not a theme")
            (downloads / "broken.zip").write_bytes(b"not a zip")
            (downloads / "notes.txt").write_bytes(b"data")
            (downloads / "empty.zip").write_bytes(b"")
            (downloads / "folder.zip").mkdir()
            (downloads / "link.zip").symlink_to(downloads / "new.zip")
            for age, name in enumerate(("hypr.zip", "old.tar.gz", "Theme.TAR.GZ", "project.tar.gz", "photos.zip", "new.zip")):
                os.utime(downloads / name, (1000 + age, 1000 + age))
            listing = picker.run("import-list")
            self.assertEqual(listing["folder"], "~/Saved Files")
            self.assertEqual([item["name"] for item in listing["archives"]], ["new.zip", "Theme.TAR.GZ", "old.tar.gz", "hypr.zip"])
            self.assertEqual(listing["archives"][0], dict(path=str(downloads / "new.zip"), name="new.zip",
                                                          size=(downloads / "new.zip").stat().st_size))
            # An archive that could not be scanned in time stays available.
            slow = library.import_candidates(budget=-1)
            self.assertEqual([item["name"] for item in slow["archives"]],
                             ["new.zip", "photos.zip", "project.tar.gz", "Theme.TAR.GZ", "old.tar.gz", "hypr.zip"])
            with patch.object(library, "IMPORT_LIMIT", 8):
                self.assertEqual(library.import_candidates()["archives"], [])
            (self.home / "user-dirs.dirs").write_text('XDG_DOWNLOAD_DIR="$(rm -rf ~)"\n')
            self.assertEqual(library.downloads_folder(), self.home / "Downloads")
            self.assertEqual(library.import_candidates(), dict(folder="~/Downloads", archives=[]))
        with self.assertRaises(ValueError):
            library.import_archive("relative.zip")

    def test_import_archive_with_several_themes(self):
        path = self.write_tar("pack.tar.gz", [
            ("release/README.md", b"Xcur is not a cursor here"),
            ("release/Nimbus/cursors/left_ptr", frame()),
            ("release/Nimbus/cursors/hand2", frame()),
            ("release/Nimbus/cursors/arrow", "left_ptr"),
            ("release/Nimbus/cursors/bad", "../../outside"),
            ("release/Nimbus/cursors/notes.txt", b"plain text"),
            ("release/Nimbus/cursors/../../escape", frame()),
            ("release/Nimbus/install.sh", b"#!/bin/sh\ntouch /tmp/owned\n"),
            ("./release/Nimbus-Dark/cursors/left_ptr", frame()),
            ("release/Hollow/cursors/hand2", frame()),
        ])
        result = picker.run("import", str(path))
        self.assertEqual(result["imported"], ["Nimbus", "Nimbus-Dark"])
        self.assertEqual(result["skipped"], [])
        cursors = library.ICONS[0] / "Nimbus/cursors"
        self.assertEqual(sorted(item.name for item in cursors.iterdir()), ["arrow", "hand2", "left_ptr"])
        self.assertEqual(cursors.joinpath("arrow").readlink(), Path("left_ptr"))
        self.assertEqual(sorted(item.name for item in cursors.parent.iterdir()), ["cursors", "index.theme"])
        self.assertIn("Imported by Cursor Studio", cursors.parent.joinpath("index.theme").read_text())
        for stray in ("escape", "outside", "bad", "install.sh", "notes.txt", "Hollow"):
            self.assertFalse(list(self.home.rglob(stray)), stray)
        rows = {row["key"]: row for row in result["rows"]}
        self.assertEqual((rows["Nimbus"]["status"], rows["Nimbus"]["curated"]), ("installed", False))
        self.assertTrue(rows["Nimbus"]["images"])
        self.assertEqual([item.name for item in library.ICONS[0].iterdir() if item.name.startswith("tmp")], [])

    def test_zip_directory_is_bounded_before_it_is_parsed(self):
        crowd = self.home / "crowd.zip"
        with zipfile.ZipFile(crowd, "w") as archive:
            for number in range(400):
                archive.writestr(f"junk/{number:04}.txt", b"")
            archive.writestr("Theme/cursors/left_ptr", frame())
        with crowd.open("rb") as handle:
            start, length = library.zip_directory(handle)
            self.assertEqual(handle.seek(0, 2) - 22, start + length)
        opened = []
        real = zipfile.ZipFile

        def spy(*args, **kwargs):
            opened.append(args)
            return real(*args, **kwargs)
        with patch.object(library.zipfile, "ZipFile", spy):
            # Listing candidates never hands an archive to zipfile.
            self.assertIs(library.holds_cursors(crowd, time.monotonic() + 5), True)
            self.assertIsNone(library.holds_cursors(crowd, time.monotonic() - 1))
            with patch.object(library, "ARCHIVE_NAMES", 100):
                self.assertIsNone(library.holds_cursors(crowd, time.monotonic() + 5))
            with patch.object(library, "ZIP_DIRECTORY", 1024):
                self.assertIs(library.holds_cursors(crowd, time.monotonic() + 5), False)
                with self.assertRaisesRegex(ValueError, "Oversized archive"):
                    library.release(crowd.read_bytes())
                with self.assertRaisesRegex(ValueError, "Unreadable archive"):
                    library.import_archive(str(crowd))
        self.assertEqual(opened, [])
        raw = crowd.read_bytes()
        # A directory that claims more than the file holds, a zip64 locator and a second disk are all refused.
        for change in (lambda end: end[:12] + struct.pack("<L", len(raw)) + end[16:],
                       lambda end: end[:6] + b"\x01\x00" + end[8:]):
            with self.assertRaises(ValueError):
                library.release(raw[:-22] + change(raw[-22:]))
        with self.assertRaises(ValueError):
            library.release(raw[:-22] + b"PK\x06\x07" + bytes(16) + raw[-22:])
        with self.assertRaises(zipfile.BadZipFile):
            library.release(b"PK\x03\x04" + bytes(64))
        shape = self.home / "left_ptr.hlc"
        with zipfile.ZipFile(shape, "w") as archive:
            archive.writestr("meta.hl", "define_size = 64, " + "a" * 90 + ".png\n")
            for number in range(3000):
                archive.writestr(f"{number:090}.png", b"")
        self.assertGreater(library.zip_directory(shape.open("rb"))[1], library.SHAPE_DIRECTORY)
        with self.assertRaisesRegex(ValueError, "Oversized archive"):
            library.hyprcursor_image(shape)

    def test_import_zip_named_after_its_file(self):
        path = self.home / "Aurora-Cursors.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("cursors/default", frame())
            link = zipfile.ZipInfo("cursors/left_ptr")
            link.external_attr = 0o120777 << 16
            archive.writestr(link, "default")
        self.assertEqual(library.import_archive(path), (["Aurora-Cursors"], []))
        self.assertTrue(library.installed("Aurora-Cursors"))
        self.assertEqual(library.archive_stem(Path("Theme.v2.TAR.XZ")), "Theme.v2")

    def test_import_never_replaces_or_impersonates_a_theme(self):
        mine = library.ICONS[0] / "Mine/cursors"
        mine.mkdir(parents=True)
        (mine / "left_ptr").write_bytes(frame())
        before = (mine / "left_ptr").stat().st_mtime_ns
        path = self.write_tar("mixed.tar.gz", [
            (name + "/cursors/left_ptr", frame()) for name in
            ("Mine", "Hackneyed", "Vimix-cursors", "default", "Alkano-Amber", "bad name", "Fresh")
        ] + [("Broken/cursors/left_ptr", b"not a cursor")])
        imported, skipped = library.import_archive(path)
        self.assertEqual(imported, ["Fresh"])
        self.assertEqual({item["name"]: item["reason"] for item in skipped}, {
            "Mine": "exists", "Hackneyed": "curated", "Vimix-cursors": "curated", "default": "name",
            "Alkano-Amber": "name", "": "name", "Broken": "invalid"})
        self.assertEqual((mine / "left_ptr").stat().st_mtime_ns, before)
        for absent in ("default", "Vimix-cursors", "Broken", "Alkano-Amber"):
            self.assertFalse((library.ICONS[0] / absent).exists(), absent)
        imported, skipped = library.import_archive(path)
        self.assertEqual(imported, [])
        self.assertIn(dict(name="Fresh", reason="exists"), skipped)

    def shape(self, files):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)
        return raw.getvalue()

    def hyprcursor_archive(self, name, extra=()):
        pointer = self.shape({"meta.hl": "hotspot_x = 0.1\ndefine_size = 32, small.png\ndefine_size = 64, default.png\n"
                                         "define_override = left_ptr\ndefine_override = arrow\n",
                              "default.png": library.png(frame()), "small.png": library.png(frame())})
        path = self.home / (name + ".zip")
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(name + "/manifest.hl", "name = A Different Name\ncursors_directory = shapes\n")
            archive.writestr(name + "/shapes/default.hlc", pointer)
            archive.writestr(name + "/shapes/text.hlc", self.shape({"meta.hl": "define_size = 0, text.svg\n", "text.svg": "<svg/>"}))
            archive.writestr(name + "/shapes/notes.txt", "ignored")
            archive.writestr(name + "/shapes/fake.hlc", b"not a zip")
            archive.writestr(name + "/shapes/../../escape.hlc", pointer)
            archive.writestr(name + "/hyprcursors/elsewhere.hlc", pointer)
            for member, content in extra:
                archive.writestr(member, content)
        return path

    def test_import_and_apply_a_hyprcursor_only_theme(self):
        result = picker.run("import", str(self.hyprcursor_archive("Glass")))
        self.assertEqual(result["imported"], ["Glass"])
        folder = library.ICONS[0] / "Glass"
        self.assertEqual(sorted(item.name for item in folder.iterdir()), ["hyprcursors", "index.theme", "manifest.hl"])
        self.assertEqual(sorted(item.name for item in (folder / "hyprcursors").iterdir()), ["default.hlc", "text.hlc"])
        self.assertEqual((folder / "manifest.hl").read_text(), "name = Glass\ncursors_directory = hyprcursors\n")
        self.assertFalse(list(self.home.rglob("escape.hlc")))
        row = next(item for item in result["rows"] if item["key"] == "Glass")
        self.assertEqual((row["status"], row["hyprcursorOnly"], row["imported"], row["removable"]),
                         ("installed", True, True, True))
        shutil.rmtree(library.CACHE)
        with patch.object(library.subprocess, "run", side_effect=FileNotFoundError):
            images = library.listing("Adwaita")
        self.assertEqual([Path(image).name for image in next(item for item in images if item["key"] == "Glass")["images"]],
                         ["left_ptr.png"])
        self.assertFalse(next(item for item in result["rows"] if item["key"] == "Hackneyed")["hyprcursorOnly"])
        self.assertFalse(library.has_xcursor("Glass"))
        # X11 applications cannot load it, so the default theme must not point at it.
        picker.change("Hackneyed", 32)
        picker.change("Glass", 32)
        self.activate.assert_called_with("Glass", 32)
        self.assertFalse((library.ICONS[0] / "default").exists())
        picker.change()
        picker.run("remove", "Glass")
        self.assertFalse(folder.exists())

    def test_import_keeps_both_cursor_formats(self):
        path = self.hyprcursor_archive("Duo", [("Duo/cursors/left_ptr", frame())])
        self.assertEqual(library.import_archive(path), (["Duo"], []))
        folder = library.ICONS[0] / "Duo"
        self.assertEqual(sorted(item.name for item in folder.iterdir()), ["cursors", "hyprcursors", "index.theme", "manifest.hl"])
        row = next(item for item in library.listing("Adwaita") if item["key"] == "Duo")
        self.assertEqual((row["hyprcursorOnly"], row["imported"]), (False, True))
        self.assertTrue(library.has_xcursor("Duo"))
        empty = self.home / "Hollow.zip"
        with zipfile.ZipFile(empty, "w") as archive:
            archive.writestr("Hollow/manifest.hl", "name = Hollow\n")
            archive.writestr("Hollow/hyprcursors/fake.hlc", b"not a zip")
        self.assertEqual(library.import_archive(empty), ([], [dict(name="Hollow", reason="invalid")]))
        self.assertFalse((library.ICONS[0] / "Hollow").exists())

    def test_preview_images_are_rebuilt_from_checked_chunks(self):
        good = library.png(frame())
        extra = good[:33] + struct.pack(">I", 4) + b"tEXt" + b"note" + struct.pack(">I", zlib.crc32(b"tEXtnote")) + good[33:]
        self.assertEqual(library.clean_png(extra), good)
        huge = bytearray(good)
        huge[16:20] = struct.pack(">I", 5000)
        huge[29:33] = struct.pack(">I", zlib.crc32(bytes(huge[12:29])))
        for bad in (b"GIF89a", good[:-8], good[:40] + b"x" + good[41:], bytes(huge), good[:33] + good[-12:]):
            with self.assertRaises(ValueError):
                library.clean_png(bad)

    def test_settings_export_and_import(self):
        downloads = self.home / "Downloads"
        downloads.mkdir()
        state = preferences.defaults()
        state.update(layout="list", favorites=["Hackneyed"], recent=["Hackneyed"], sizes={"Hackneyed": 40},
                     autoSwitch=True, associations={"theme:nord": {"theme": "Hackneyed", "size": 40}})
        preferences.save(picker.preference_path(), state)
        with patch.object(library, "HOME", self.home), patch.dict("os.environ", XDG_CONFIG_HOME=str(self.home / "none")):
            self.assertEqual(picker.run("settings-export"), {"path": "~/Downloads/cursor-studio-settings.json"})
            exported = downloads / "cursor-studio-settings.json"
            saved = json.loads(exported.read_text())
            self.assertEqual((saved["format"], saved["version"]), ("cursor-studio-settings", 1))
            self.assertNotIn("autoSwitch", saved["preferences"])
            (downloads / "cursor-studio-settings-other.json").write_text('{"format": "something else"}')
            (downloads / "notes.json").write_text(exported.read_text())
            listed = picker.run("import-list")["archives"]
            self.assertEqual([(item["name"], item["kind"]) for item in listed], [("cursor-studio-settings.json", "settings")])

            preferences.save(picker.preference_path(), preferences.defaults())
            result = picker.run("settings-import", str(exported))
            expected = dict(state, autoSwitch=False)
            self.assertEqual(result["preferences"], expected)
            self.assertEqual(preferences.load(picker.preference_path()), expected)

            hostile = dict(saved, preferences=dict(saved["preferences"], favorites=["../../etc", "Hackneyed", 7],
                                                   autoSwitch=True, sizes={"Hackneyed": 9000}, extra="x"))
            exported.write_text(json.dumps(hostile))
            cleaned = picker.run("settings-import", str(exported))["preferences"]
            self.assertEqual((cleaned["favorites"], cleaned["sizes"], cleaned["autoSwitch"]), (["Hackneyed"], {}, False))
            self.assertNotIn("extra", cleaned)
            for bad in (downloads / "cursor-studio-settings-other.json", downloads / "missing.json", downloads, "relative.json"):
                with self.assertRaises(ValueError, msg=str(bad)):
                    picker.run("settings-import", str(bad))
            self.assertEqual(preferences.load(picker.preference_path()), cleaned)
            exported.unlink()
            exported.symlink_to(downloads / "notes.json")
            with self.assertRaises(ValueError):
                picker.run("settings-export")

    def test_import_from_an_https_link(self):
        path = self.write_tar("Nimbus.tar.gz", [("cursors/left_ptr", frame())])
        calls = []

        def fetch(url, limit, progress=None):
            calls.append((url, limit))
            progress(50)
            return path.read_bytes()
        with patch.object(library, "fetch", side_effect=fetch), patch("sys.stderr", io.StringIO()) as log, \
                patch.object(picker.signal, "signal"):
            result = picker.run("import-url", "https://example.org/releases/Nimbus.tar.gz?download=1")
        self.assertEqual(result["imported"], ["Nimbus"])
        self.assertEqual(calls, [("https://example.org/releases/Nimbus.tar.gz?download=1", library.IMPORT_LIMIT)])
        self.assertIn('"percent": 50', log.getvalue())
        self.assertEqual(library.archive_url("https://example.org/")[1], "theme")
        for link in ("http://example.org/a.zip", "file:///etc/passwd", "https://user:pw@example.org/a.zip",
                     "https:///a.zip", "https://example.org/a b.zip", "ftp://example.org/a.zip", "example.org/a.zip",
                     "https://example.org/" + "a" * 2000):
            with self.assertRaises(ValueError, msg=link), patch.object(library, "fetch") as never:
                picker.run("import-url", link)
            never.assert_not_called()

    def test_import_keeps_the_fallback_theme(self):
        index = b"[Icon Theme]\nName=Whatever\nComment=x\n  Inherits = Adwaita , default,Nimbus, ../up, hicolor ,Bibata-Modern-Ice\n"
        library.import_archive(self.write_tar("pack.tar.gz", [
            ("Nimbus/index.theme", index), ("Nimbus/cursors/left_ptr", frame()),
            ("Plain/cursors/left_ptr", frame()),
            ("Loop/index.theme", b"[Icon Theme]\nInherits=Loop,default\n"), ("Loop/cursors/left_ptr", frame()),
        ]))
        icons = library.ICONS[0]
        self.assertEqual(icons.joinpath("Nimbus/index.theme").read_text(),
                         "[Icon Theme]\nName=Nimbus\nComment=Imported by Cursor Studio\nExample=left_ptr\n"
                         "Inherits=Adwaita,Bibata-Modern-Ice\n")
        for name in ("Plain", "Loop"):
            self.assertNotIn("Inherits", icons.joinpath(name, "index.theme").read_text())
        rows = {row["key"]: row for row in picker.run("list")["rows"]}
        for name in ("Nimbus", "Plain", "Loop"):
            self.assertEqual((rows[name]["imported"], rows[name]["removable"]), (True, True), name)
        icons.joinpath("Nimbus/index.theme").write_text(library.import_index("Nimbus", "Adwaita") + "Hidden=true\n")
        self.assertFalse(library.imported("Nimbus"))
        icons.joinpath("Plain/index.theme").write_text(library.import_index("Plain", "default"))
        self.assertFalse(library.imported("Plain"))
        picker.run("remove", "Loop")
        self.assertFalse(icons.joinpath("Loop").exists())

    def test_login_script_from_an_earlier_release_is_replaced(self):
        login = picker.SNAPSHOT.with_name("login-cursor.sh")
        picker.change("Hackneyed", 32)
        login.write_text(picker.legacy_login_script("Hackneyed", 32))
        self.assertEqual(picker.login_cursor(login.read_text()), ["Hackneyed", 32])
        self.assertTrue(picker.cursor_in_use("Hackneyed"))
        picker.change("Hackneyed", 40)
        script = login.read_text()
        self.assertEqual(script, picker.login_script("Hackneyed", 40))
        self.assertIn("\nhyprctl setcursor Hackneyed 40\n", script)
        self.assertIn('hl.env("XCURSOR_SIZE", "40")', script)
        self.assertIn('xsetroot -xcf "$icons/Hackneyed/cursors/left_ptr" 40', script)
        self.assertEqual(picker.login_cursor(script), ["Hackneyed", 40])
        for edited in (script + "rm -rf ~\n", script.replace("Hackneyed 40", "Hackneyed 41", 1), "", None):
            self.assertIsNone(picker.login_cursor(edited))
        login.write_text(script + "# edited\n")
        self.assertTrue(picker.cursor_in_use("Anything"))
        with self.assertRaises(ValueError):
            picker.change("Hackneyed", 24)
        login.write_text(script)
        picker.change()
        self.assertFalse(login.exists())

    def test_x11_applications_follow_the_applied_cursor(self):
        import desktop
        calls = []
        with patch.object(desktop, "command", side_effect=lambda *args: calls.append(args) or "ok"), \
                patch.object(desktop.subprocess, "run", side_effect=lambda args, **options: calls.append(tuple(args))), \
                patch.object(desktop.shutil, "which", return_value="/usr/bin/xsetroot"), \
                patch.dict("os.environ", DISPLAY=":0"):
            desktop.activate("Hackneyed", 32)
            pointer = str(library.ICONS[0] / "Hackneyed/cursors/left_ptr")
            self.assertEqual(calls[0], ("hyprctl", "setcursor", "Hackneyed", "32"))
            self.assertEqual(calls[3], ("hyprctl", "eval",
                                        'hl.env("XCURSOR_THEME", "Hackneyed"); hl.env("XCURSOR_SIZE", "32"); '
                                        'hl.env("HYPRCURSOR_THEME", "Hackneyed"); hl.env("HYPRCURSOR_SIZE", "32")'))
            self.assertEqual(calls[4], ("xsetroot", "-xcf", pointer, "32"))
            self.assertEqual(len(calls), 5)
            del calls[:]
            desktop.follow_x11("Missing", 32)
            self.assertEqual([call[0] for call in calls], ["hyprctl"])
            del calls[:]
            for name, size in (("", 24), ("bad name", 24), ('x"; os.exit()', 24), ("Hackneyed", 0), ("Hackneyed", "32")):
                desktop.follow_x11(name, size)
            self.assertEqual(calls, [])
            with patch.dict("os.environ", DISPLAY=""):
                desktop.follow_x11("Hackneyed", 32)
            self.assertEqual([call[0] for call in calls], ["hyprctl"])
        with patch.object(desktop.subprocess, "run", side_effect=OSError), patch.dict("os.environ", DISPLAY=":0"), \
                patch.object(desktop.shutil, "which", return_value="/usr/bin/xsetroot"):
            desktop.follow_x11("Hackneyed", 32)
        with patch.object(desktop, "command", return_value="no"), patch.object(desktop, "follow_x11") as follow:
            with self.assertRaises(RuntimeError):
                desktop.activate("Hackneyed", 32)
            follow.assert_not_called()

    def test_curated_packs_keep_vector_shapes(self):
        shape = b"PK\x03\x04" + b"0" * 20
        raw = self.write_tar("release.tar.gz", [
            ("Tint-Nord/cursors/left_ptr", frame()),
            ("Tint-Nord/index.theme", b"[Icon Theme]\nName=Tint Nord\n"),
            ("Tint-Nord/manifest.hl", b"name = Tint-Nord\nversion = 1.1.0\ncursors_directory = hyprcursors\n"),
            ("Tint-Nord/hyprcursors/default.hlc", shape),
            ("Tint-Nord/hyprcursors/notes.txt", b"not a shape"),
        ]).read_bytes()
        library.prepare("Tint-Nord", raw)
        with tarfile.open(library.pack_path("Tint-Nord")) as pack:
            self.assertEqual(sorted(pack.getnames()), ["cursors", "cursors/left_ptr", "hyprcursors",
                                                       "hyprcursors/default.hlc", "index.theme", "manifest.hl"])
        library.install("Tint-Nord")
        folder = library.ICONS[0] / "Tint-Nord"
        self.assertEqual(folder.joinpath("hyprcursors/default.hlc").read_bytes(), shape)
        self.assertEqual(folder.joinpath("manifest.hl").read_text(), "name = Tint-Nord\ncursors_directory = hyprcursors\n")
        self.assertTrue(folder.joinpath("cursors/left_ptr").is_file())
        self.assertFalse(library.imported("Tint-Nord"))

    def test_only_imported_themes_can_be_removed(self):
        library.import_archive(self.write_tar("pack.tar.gz", [
            (name + "/cursors/left_ptr", frame()) for name in ("Nimbus", "Keeper", "Edited", "Linked")]))
        icons = library.ICONS[0]
        manual = icons / "Manual/cursors"
        manual.mkdir(parents=True)
        (manual / "left_ptr").write_bytes(frame())
        (icons / "Manual/index.theme").write_text("[Icon Theme]\nName=Manual\n")
        (icons / "Edited/notes.txt").write_text("mine")
        outside = self.home / "outside"
        outside.mkdir()
        (outside / "keep").write_text("keep")
        (icons / "Linked/cursors/left_ptr").unlink()
        (icons / "Linked/cursors").rmdir()
        (icons / "Linked/cursors").symlink_to(outside)
        rows = {row["key"]: row for row in picker.run("list")["rows"]}
        self.assertEqual((rows["Nimbus"]["imported"], rows["Nimbus"]["removable"]), (True, True))
        for name in ("Manual", "Edited", "Hackneyed"):
            self.assertEqual((rows[name]["imported"], rows[name]["removable"]), (False, False), name)
        self.assertFalse(rows["Vimix-cursors"]["removable"])
        for name in ("Manual", "Edited", "Linked", "Hackneyed", "Vimix-cursors", "default", "../Nimbus", "Missing"):
            with self.assertRaises(ValueError, msg=name):
                picker.run("remove", name)
        self.assertTrue((manual / "left_ptr").is_file())
        self.assertEqual((icons / "Edited/notes.txt").read_text(), "mine")
        self.assertEqual((outside / "keep").read_text(), "keep")
        self.assertTrue(library.installed("Hackneyed"))

        state = preferences.defaults()
        state.update(favorites=["Nimbus", "Hackneyed"], recent=["Nimbus", "Hackneyed"], sizes={"Nimbus": 40, "Hackneyed": 32},
                     associations={"theme:nord": {"theme": "Nimbus", "size": 40}, "mode:dark": {"theme": "Hackneyed", "size": 32}})
        preferences.save(picker.preference_path(), state)
        self.assertTrue(rows["Nimbus"]["images"])
        result = picker.run("remove", "Nimbus")
        self.assertFalse((icons / "Nimbus").exists())
        self.assertFalse((library.CACHE / "Nimbus").exists())
        self.assertNotIn("Nimbus", [row["key"] for row in result["rows"]])
        self.assertEqual(result["preferences"]["favorites"], ["Hackneyed"])
        self.assertEqual(result["preferences"]["recent"], ["Hackneyed"])
        self.assertEqual(result["preferences"]["sizes"], {"Hackneyed": 32})
        self.assertEqual(result["preferences"]["associations"], {"mode:dark": {"theme": "Hackneyed", "size": 32}})
        self.assertEqual(preferences.load(picker.preference_path()), result["preferences"])
        self.assertEqual([item.name for item in icons.iterdir() if item.name.startswith("tmp")], [])

    def test_a_cursor_in_use_is_not_removed(self):
        library.import_archive(self.write_tar("pack.tar.gz", [
            (name + "/cursors/left_ptr", frame()) for name in ("Nimbus", "Before")]))
        with patch.object(picker, "current", return_value=("Before", 24)):
            picker.change("Nimbus", 32)
        with patch.object(picker, "current", return_value=("Nimbus", 32)):
            rows = {row["key"]: row for row in picker.run("list")["rows"]}
            self.assertEqual((rows["Nimbus"]["imported"], rows["Nimbus"]["removable"]), (True, False))
            self.assertFalse(rows["Before"]["removable"])
            for name in ("Nimbus", "Before"):
                with self.assertRaises(ValueError, msg=name):
                    picker.run("remove", name)
        # A cursor chosen outside the plugin still protects the login and Restore cursors.
        for name in ("Nimbus", "Before"):
            with self.assertRaises(ValueError, msg=name):
                picker.run("remove", name)
        self.assertEqual((library.ICONS[0] / "default/index.theme").read_text(), picker.default_theme("Nimbus"))
        picker.change()
        with patch.object(picker, "current", return_value=("Before", 24)):
            picker.run("remove", "Nimbus")
            with self.assertRaises(ValueError):
                picker.run("remove", "Before")
        self.assertFalse((library.ICONS[0] / "Nimbus").exists())
        self.assertTrue(library.installed("Before"))

    def test_import_rejects_what_it_cannot_read(self):
        empty = self.write_tar("empty.tar.gz", [("Theme/readme", b"no cursors")])
        text = self.home / "notes.tar.gz"
        text.write_text("not an archive")
        with patch.object(library, "IMPORT_LIMIT", 64):
            large = self.write_tar("large.tar.gz", [("Big/cursors/left_ptr", frame() * 64)])
            for path in (empty, text, self.home / "missing.zip", self.home, large):
                with self.assertRaises(ValueError, msg=str(path)):
                    library.import_archive(path)
        bomb = self.write_tar("many.tar.gz", [("Theme/cursors/left_ptr", frame())])
        with patch.object(library, "archive_themes", side_effect=ValueError("Oversized archive")):
            with self.assertRaises(ValueError):
                library.import_archive(bomb)
        self.assertEqual([item.name for item in library.ICONS[0].iterdir()], ["Hackneyed"])

    def test_left_handed_set_completes_from_its_base_theme(self):
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw, mode="w") as archive:
            for path, mark in (("-dark-left/cursors/left_ptr", b"L"), ("-dark/cursors/left_ptr", b"R"),
                               ("-dark/cursors/xterm", b"R"), ("-light/cursors/left_ptr", b"R"),
                               ("-light-left/cursors/left_ptr", b"L")):
                item = tarfile.TarInfo("./phinger-cursors" + path)
                item.size = len(frame() + mark)
                archive.addfile(item, io.BytesIO(frame() + mark))
        library.prepare("phinger-cursors", raw.getvalue())
        for name, pointer in (("phinger-cursors-dark-left", b"L"), ("phinger-cursors-dark", b"R")):
            library.install(name)
            cursors = library.ICONS[0] / name / "cursors"
            self.assertEqual(cursors.joinpath("left_ptr").read_bytes()[-1:], pointer)
            self.assertEqual(cursors.joinpath("xterm").read_bytes()[-1:], b"R")
