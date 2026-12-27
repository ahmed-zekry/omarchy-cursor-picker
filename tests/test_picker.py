"""No desktop, network or package manager needed."""
import io
import json
from pathlib import Path
import struct
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import library
import picker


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
                                         MENU=self.home / "menu.jsonc", SNAPSHOT=self.home / "before"))
        self.enterContext(patch.multiple(library, ICONS=(self.home / "icons",),
                                         PACKS=self.home / "packs", CACHE=self.home / "cache"))
        self.enterContext(patch.object(picker, "current", return_value=("Adwaita", 24)))
        self.activate = self.enterContext(patch.object(picker, "activate"))
        picker.START.write_text("-- user's settings\n")
        folder = library.ICONS[0] / "Hackneyed/cursors"
        folder.mkdir(parents=True)
        (folder / "left_ptr").write_bytes(frame())

    def test_catalog(self):
        self.assertEqual(len(library.CATALOG), 21)
        self.assertEqual(set(library.SOURCES), {src for label, src in library.CATALOG.values()})
        self.assertEqual(set(json.loads((library.ROOT / "i18n/en.json").read_text())),
                         set(json.loads((library.ROOT / "i18n/ar.json").read_text())))

    def test_menu_round_trip(self):
        old = '{\n // comment\n "notes": {"label":"Test"},\n}\n'
        picker.MENU.write_text(old)
        picker.menu(True)
        picker.menu(True)
        self.assertEqual(picker.MENU.read_text().count(picker.MENU_KEY), 1)
        picker.menu(False)
        self.assertEqual(picker.MENU.read_text(), old)

    def test_legacy_menu_rename(self):
        original = '{\n // Keep this comment\n "notes": {"label":"Test"},\n}\n'
        legacy = original[:1] + "\n  " + picker.LEGACY_MENU_ROW + original[1:]
        picker.MENU.write_text(legacy)
        picker.menu(True)
        self.assertEqual(picker.MENU.read_text(), legacy.replace(picker.LEGACY_MENU_ROW, picker.MENU_ROW))
        picker.menu(False)
        self.assertEqual(picker.MENU.read_text(), original)
        picker.MENU.write_text(legacy)
        picker.menu(False)
        self.assertEqual(picker.MENU.read_text(), original)

    def test_conflicts(self):
        picker.MENU.write_text("{not JSON}")
        with self.assertRaises(ValueError):
            picker.menu(True)
        self.assertEqual(picker.MENU.read_text(), "{not JSON}")
        picker.START.write_text(picker.BEGIN)
        with self.assertRaises(ValueError):
            picker.change("Hackneyed", 32)
        self.activate.assert_not_called()

    def test_apply_restore(self):
        picker.change("Hackneyed", 32)
        self.assertIn("hyprctl setcursor Hackneyed 32", picker.START.read_text())
        picker.START.write_text(picker.START.read_text() + "-- later edit\n")
        picker.change()
        self.activate.assert_called_with("Adwaita", 24)
        self.assertEqual(picker.START.read_text(), "-- user's settings\n-- later edit\n")
        self.assertFalse(picker.SNAPSHOT.exists())

    def test_legacy_block(self):
        old = picker.make_block("Adwaita", 24)
        picker.START.write_text(old)
        picker.change("Hackneyed", 32)
        with patch.object(picker, "current", return_value=("Hackneyed", 32)):
            picker.change("Hackneyed", 48)
        self.assertEqual(picker.START.read_text().count(picker.BEGIN), 1)
        picker.change()
        self.assertEqual(picker.START.read_text(), old)

    def test_rollback(self):
        self.activate.side_effect = [RuntimeError(), None]
        with self.assertRaises(RuntimeError):
            picker.change("Hackneyed", 32)
        self.activate.assert_called_with("Adwaita", 24)
        self.assertFalse(picker.SNAPSHOT.exists())
        self.assertEqual(picker.START.read_text(), "-- user's settings\n")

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
                library.download("Quintom")

    def test_pack_boundary(self):
        library.PACKS.mkdir()
        with tarfile.open(library.pack_path("Adwaita"), "w:gz") as archive:
            for path in ["../../outside", "cursors/left_ptr", "cursors/../../escape"]:
                item = tarfile.TarInfo(path)
                item.size = len(frame())
                archive.addfile(item, io.BytesIO(frame()))
            item = tarfile.TarInfo("cursors/bad")
            item.type = tarfile.SYMTYPE
            item.linkname = "../../outside"
            archive.addfile(item)
        library.install("Adwaita")
        self.assertTrue(library.installed("Adwaita"))
        self.assertFalse(list(self.home.rglob("bad")))
        self.assertFalse(list(self.home.rglob("outside")))
        self.assertFalse(list(self.home.rglob("escape")))
