"""User-local Xcursor collection. No package scripts or archive paths are executed."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import tarfile
import tempfile
import time
from threading import Thread
from urllib.parse import urlsplit
import zipfile
import zlib

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
DATA = Path(os.getenv("XDG_DATA_HOME") or HOME / ".local/share")
PACKS = DATA / "cursor-picker/packs"
CACHE = Path(os.getenv("XDG_CACHE_HOME") or HOME / ".cache") / "cursor-picker/previews"
ICONS = (DATA / "icons", HOME / ".icons", Path("/usr/local/share/icons"), Path("/usr/share/icons"))
CATALOG = {}
# Archive folders holding a theme's cursors. A later folder overrides an earlier one.
FOLDERS = {}
for line in (ROOT / "themes.tsv").read_text().splitlines():
    name, label, source, *folders = line.split("\t")
    CATALOG[name] = (label, source)
    if folders:
        FOLDERS[name] = folders[0].split("|")
SOURCES = json.loads((ROOT / "sources.json").read_text())
# Families with one colourway for each Omarchy theme, named after the theme's folder: family label to name prefix.
MATCH_FAMILIES = {"Tint": "Tint", "Tint Arc": "Tint-Arc", "Tint Tail": "Tint-Tail"}


def family_cursor(family, slug, left=False):
    """The curated cursor of a family that is drawn in the colours of one Omarchy theme, or None."""
    prefix = MATCH_FAMILIES.get(family)
    wanted = f"{prefix}-{slug}{'-left' if left else ''}".casefold()
    for name in CATALOG if prefix else ():
        if name.casefold() == wanted:
            # A theme folder called "arc-nord" must not reach another family, nor "nord-left" the other hand.
            details = theme_metadata(name)
            return name if details["family"] == family and details["leftHanded"] == left else None
    return None
NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,95}")
SIZES = (16, 20, 24, 28, 32, 36, 40, 48, 56, 64, 72, 96)
SHAPES = ("left_ptr", "hand2", "xterm", "sb_h_double_arrow")
# Themes found on the computer that are listed after the curated collection.
LOCAL_THEMES = 256


def read_progress(stream, callback):
    """Read curl's carriage-return progress meter separately from archive data."""
    partial = b""
    previous = -1
    while chunk := stream.read1(512):
        records = re.split(rb"[\r\n]", partial + chunk)
        partial = records.pop()[-512:]
        for record in records:
            match = re.search(rb"(\d+(?:\.\d+)?)%\s*$", record)
            if match:
                percent = min(100, int(float(match.group(1))))
                if percent != previous:
                    callback(percent)
                    previous = percent


def fetch(url, limit=16_000_000, progress=None):
    args = ["curl", "--fail", "--show-error", "--location", "--proto", "=https", "--proto-redir", "=https",
            "--max-time", "75", "--connect-timeout", "12", "--max-filesize", str(limit)]
    if progress is None:
        return subprocess.check_output(args + ["--silent", url], timeout=80)
    with subprocess.Popen(args + ["--progress-bar", url], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as process:
        reporter = Thread(target=read_progress, args=(process.stderr, progress), daemon=True)
        reporter.start()
        try:
            data = process.stdout.read(limit + 1)
            if len(data) > limit:
                raise ValueError("Download exceeds size limit")
            status = process.wait(timeout=80)
            if status:
                raise subprocess.CalledProcessError(status, args)
            return data
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            reporter.join(timeout=1)


def download(source, progress=None):
    entry = SOURCES[source]
    url = entry["source"]
    if isinstance(url, list):
        project, slot = url
        response = fetch(f"https://api.opendesktop.org/ocs/v1/content/data/{project}?format=json", 512000)
        url = json.loads(response)["data"][0][f"downloadlink{slot}"]
        if not (urlsplit(url).hostname or "").endswith(".pling.com"):
            raise ValueError("Unexpected download host")
    raw = fetch(url, progress=progress) if progress else fetch(url)
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError("Unexpected release checksum")
    return raw


HLC = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,95}\.hlc")
# The preview shapes under the names Hyprcursor themes commonly give them.
HYPR_SHAPES = dict(left_ptr=("default", "left_ptr", "arrow"), hand2=("pointer", "hand2", "hand1"),
                   xterm=("text", "xterm", "ibeam"), sb_h_double_arrow=("ew-resize", "sb_h_double_arrow", "col-resize", "size_hor"))


def hyprcursor_directory(folder):
    """The shape directory of a Hyprcursor theme, or None for any other folder."""
    try:
        manifest = next((item for item in (folder / "manifest.hl", folder / "manifest.toml") if item.is_file()), None)
        if not manifest or manifest.stat().st_size > 65536:
            return None
        named = re.search(r'^\s*cursors_directory\s*=\s*["\']?([A-Za-z0-9_][A-Za-z0-9_.+-]{0,95})',
                          manifest.read_text(errors="replace"), re.MULTILINE)
        directory = folder / (named[1] if named else "hyprcursors")
        if directory.is_dir() and any(HLC.fullmatch(item.name) for item in directory.iterdir()):
            return directory
    except OSError:
        pass
    return None


def has_xcursor(name):
    return any((base / name / "cursors/left_ptr").is_file() for base in ICONS)


def installed(name):
    # Do not rediscover retired accent variants installed by earlier versions.
    if name.casefold().split("-", 1)[0] == "alkano":
        return None
    if NAME.fullmatch(name):
        for base in ICONS:
            if (base / name / "cursors/left_ptr").is_file() or hyprcursor_directory(base / name):
                return base / name


def pack_path(name):
    if name not in CATALOG:
        raise ValueError("Unknown theme")
    return PACKS / (name + ".tar.gz")


class ZipMember:
    def __init__(self, archive, info):
        self.name, self.size = info.filename, info.file_size
        link = stat.S_ISLNK(info.external_attr >> 16) and info.file_size < 256
        self.linkname = archive.read(info).decode(errors="replace") if link else ""
        self.regular = not link and not info.is_dir()

    def isfile(self):
        return self.regular

    def issym(self):
        return bool(self.linkname)


# zipfile reads a zip's whole directory when it opens one, so its size is checked first.
ZIP_DIRECTORY = 4 * 1024 * 1024
ARCHIVE_NAMES = 20_000
SHAPE_DIRECTORY = 256 * 1024


def zip_directory(handle, limit=None):
    """Locate a zip's directory from its end record alone. Return where it starts and its length.

    Only the last 64 KiB of the file are read. A directory above the limit is refused,
    and so are zip64 and multi-part archives, whose real sizes live in another record.
    """
    size = handle.seek(0, os.SEEK_END)
    handle.seek(max(0, size - 65557))
    tail = handle.read(65557)
    at = tail.rfind(b"PK\x05\x06")
    if at < 0 or len(tail) - at < 22:
        raise zipfile.BadZipFile("Missing end record")
    end = size - len(tail) + at
    disk, first, here, total, length, offset = struct.unpack_from("<4H2L", tail, at + 4)
    handle.seek(max(0, end - 20))
    if (handle.read(4) == b"PK\x06\x07" or disk or first or here != total or total == 0xFFFF
            or 0xFFFFFFFF in (length, offset)):
        raise ValueError("Unsupported zip")
    if length > (ZIP_DIRECTORY if limit is None else limit) or length > end:
        raise ValueError("Oversized archive")
    return end - length, length


def bounded_zip(handle, limit=None):
    """Open a zip only after its end record shows a directory within the limit."""
    zip_directory(handle, limit)
    return zipfile.ZipFile(handle)


class ZipRelease:
    """Read a zip release through the part of the tarfile interface that unpack uses."""
    def __init__(self, raw):
        self.archive = bounded_zip(io.BytesIO(raw))

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.archive.close()

    def __iter__(self):
        return (ZipMember(self.archive, info) for info in self.archive.infolist())

    def extractfile(self, member):
        return self.archive.open(member.name)


def release(raw):
    return ZipRelease(raw) if raw[:4] == b"PK\x03\x04" else tarfile.open(fileobj=io.BytesIO(raw))


def unpack(archive, prefixes, target):
    """Restrict output to flat cursor files and local aliases. Never write through links."""
    cursors = target / "cursors"
    cursors.mkdir(parents=True)
    folders = [Path(prefix) / "cursors" for prefix in prefixes]
    chosen = {}
    for member in archive:
        path = Path(member.name)
        if path.parent in folders and path.name not in (".", "..") and (member.isfile() or member.issym()):
            rank = folders.index(path.parent)
            if rank >= chosen.get(path.name, (rank,))[0]:
                chosen[path.name] = rank, member
    budget = 96 * 1024 * 1024
    for name, (_, member) in chosen.items():
        dest = cursors / name
        if member.isfile():
            budget -= member.size
            if budget < 0 or member.size > 32_000_000:
                raise ValueError("Oversized cursor")
            data = archive.extractfile(member).read()
            if data[:4] != b"Xcur":
                continue
            with dest.open("xb") as out:
                out.write(data)
        elif NAME.fullmatch(member.linkname):
            dest.symlink_to(member.linkname)
    if not (cursors / "left_ptr").is_file():
        raise ValueError("Missing pointer")
    (target / "index.theme").write_text(f"[Icon Theme]\nName={target.name}\nExample=left_ptr\n")


def prepare(source, raw):
    PACKS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=PACKS) as tmp, release(raw) as archive:
        for name, (_, key) in CATALOG.items():
            if source != key or pack_path(name).exists():
                continue
            prefixes = FOLDERS.get(name) or [name]
            if str(SOURCES[source]["source"]).endswith(".zst"):
                prefixes = ["usr/share/icons/" + name]
            folder = Path(tmp) / name
            unpack(archive, prefixes, folder)
            vector = keep_hyprcursors(archive, prefixes[-1], folder)
            output = folder / "ready.tar.gz"
            with tarfile.open(output, "w:gz", compresslevel=3) as pack:
                pack.add(folder / "cursors", "cursors")
                pack.add(folder / "index.theme", "index.theme")
                if vector:
                    pack.add(folder / "hyprcursors", "hyprcursors")
                    pack.add(folder / "manifest.hl", "manifest.hl")
            output.replace(pack_path(name))


def install(name):
    if installed(name):
        return
    pack = pack_path(name)
    target = ICONS[0] / name
    if target.exists() or target.is_symlink():
        raise FileExistsError("Existing directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        folder = Path(tmp) / name
        with tarfile.open(pack, "r:gz") as archive:
            unpack(archive, [""], folder)
            keep_hyprcursors(archive, "", folder)
        folder.rename(target)


IMPORT_LIMIT = 64 * 1024 * 1024
IMPORT_THEMES = 64
ARCHIVE_SUFFIXES = (".tar.gz", ".tgz", ".tar.xz", ".txz", ".tar.bz2", ".tbz2", ".tar.zst", ".tar", ".zip")
# Names with a meaning of their own in the icon theme search path.
RESERVED = ("default", "hicolor", "locolor")
ARCHIVE_ERRORS = (ValueError, OSError, EOFError, tarfile.TarError, zipfile.BadZipFile, zlib.error)


def downloads_folder():
    """The XDG download directory, read without running a shell."""
    config = Path(os.getenv("XDG_CONFIG_HOME") or HOME / ".config") / "user-dirs.dirs"
    try:
        match = re.search(r'^XDG_DOWNLOAD_DIR="(\$HOME/[^"$`\\]*|/[^"$`\\]*)"\s*$', config.read_text(), re.MULTILINE)
    except (OSError, UnicodeDecodeError):
        match = None
    if match:
        return Path(match[1].replace("$HOME", str(HOME), 1))
    return HOME / "Downloads"


def holds_cursors(path, deadline):
    """Peek at member names only. None means the archive was not fully scanned."""
    marks = ("cursors/left_ptr", "manifest.hl", "manifest.toml")
    try:
        if path.name.casefold().endswith(".zip"):
            # Names are read straight from the directory, whose size is known before any of it is read.
            with path.open("rb") as handle:
                start, length = zip_directory(handle)
                handle.seek(start)
                data = handle.read(length)
            wanted = tuple(mark.encode() for mark in marks)
            position = 0
            for count in range(ARCHIVE_NAMES):
                if data[position:position + 4] != b"PK\x01\x02" or position + 46 > len(data):
                    return False
                name, extra, comment = struct.unpack_from("<3H", data, position + 28)
                if data[position + 46:position + 46 + name].endswith(wanted):
                    return True
                if time.monotonic() > deadline:
                    return None
                position += 46 + name + extra + comment
            return None
        with tarfile.open(path) as archive:
            for count, member in enumerate(archive):
                if member.name.endswith(marks):
                    return True
                if count >= ARCHIVE_NAMES or time.monotonic() > deadline:
                    return None
        return False
    except ARCHIVE_ERRORS:
        return False


def import_candidates(limit=40, budget=1.5):
    """List the newest archives in the download directory that may hold cursors.

    Only member names are read. Archives known to hold no cursor theme are
    left out, and archives too slow to scan within the budget stay listed.
    """
    folder = downloads_folder()
    found = []
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                name = entry.name
                if (not name.casefold().endswith(ARCHIVE_SUFFIXES) or not name.isprintable()
                        or len(name) > 200 or not entry.is_file(follow_symlinks=False)):
                    continue
                info = entry.stat(follow_symlinks=False)
                if 0 < info.st_size <= IMPORT_LIMIT:
                    found.append((info.st_mtime, name, info.st_size))
    except OSError:
        pass
    found.sort(key=lambda item: (-item[0], item[1]))
    deadline = time.monotonic() + budget
    archives = []
    for _, name, size in found[:200]:
        if len(archives) < limit and holds_cursors(folder / name, deadline) is not False:
            archives.append(dict(path=str(folder / name), name=name, size=size))
    try:
        shown = "~/" + str(folder.relative_to(HOME))
    except ValueError:
        shown = str(folder)
    return dict(folder=shown, archives=archives)


def archive_stem(path):
    lower = path.name.casefold()
    suffix = next((item for item in ARCHIVE_SUFFIXES if lower.endswith(item)), "")
    return path.name[:len(path.name) - len(suffix)] if suffix else path.stem


def archive_themes(archive, fallback):
    """Map each theme name to the archive folder that holds its pointer or Hyprcursor manifest."""
    found = {}
    total = 0
    for count, member in enumerate(archive):
        total += member.size
        if count >= 20_000 or total > 1024 * 1024 * 1024:
            raise ValueError("Oversized archive")
        path = Path(member.name)
        if path.name == "left_ptr" and path.parent.name == "cursors" and (member.isfile() or member.issym()):
            folder = path.parent.parent
            found.setdefault(folder.name or fallback, str(folder))
        elif path.name in ("manifest.hl", "manifest.toml") and member.isfile():
            found.setdefault(path.parent.name or fallback, str(path.parent))
    return found


def import_conflict(name):
    """Say why an archive theme cannot be installed under its own name."""
    if not NAME.fullmatch(name) or name.casefold() in RESERVED or name.casefold().split("-", 1)[0] == "alkano":
        return "name"
    if name in CATALOG:
        return "curated"
    if any((base / name).exists() or (base / name).is_symlink() for base in ICONS):
        return "exists"
    return ""


def unpack_hyprcursors(archive, prefix, target):
    """Copy a theme's Hyprcursor shape files unopened and write a manifest of our own."""
    root = Path(prefix)
    members = {Path(member.name): member for member in archive if member.isfile()}
    manifest = members.get(root / "manifest.hl") or members.get(root / "manifest.toml")
    if not manifest or manifest.size > 65536:
        return False
    text = archive.extractfile(manifest).read().decode(errors="replace")
    named = re.search(r'^\s*cursors_directory\s*=\s*["\']?([A-Za-z0-9_][A-Za-z0-9_.+-]{0,95})', text, re.MULTILINE)
    source = root / (named[1] if named else "hyprcursors")
    shapes = [(path.name, member) for path, member in members.items()
              if path.parent == source and HLC.fullmatch(path.name)][:512]
    if not shapes:
        return False
    output = target / "hyprcursors"
    output.mkdir(parents=True)
    budget = 96 * 1024 * 1024
    for name, member in shapes:
        budget -= member.size
        if budget < 0 or member.size > 16_000_000:
            raise ValueError("Oversized cursor")
        data = archive.extractfile(member).read()
        if data[:4] == b"PK\x03\x04":
            with (output / name).open("xb") as out:
                out.write(data)
    if not any(output.iterdir()):
        raise ValueError("Missing shapes")
    (target / "manifest.hl").write_text(f"name = {target.name}\ncursors_directory = hyprcursors\n")
    return True


def keep_hyprcursors(archive, prefix, target):
    """Keep a theme's vector shapes beside its Xcursor files. A theme without usable ones stays Xcursor only."""
    try:
        return unpack_hyprcursors(archive, prefix, target)
    except ARCHIVE_ERRORS:
        shutil.rmtree(target / "hyprcursors", ignore_errors=True)
        (target / "manifest.hl").unlink(missing_ok=True)
        return False


def import_index(name, inherits=""):
    fallback = f"Inherits={inherits}\n" if inherits else ""
    return f"[Icon Theme]\nName={name}\nComment=Imported by Cursor Studio\nExample=left_ptr\n{fallback}"


def fallback_themes(text, name):
    """The themes an index.theme inherits from, as one clean value. Never the theme itself or "default"."""
    line = re.search(r"^[ \t]*Inherits[ \t]*=[ \t]*([^\r\n]*)", text, re.MULTILINE)
    wanted = []
    for item in re.split(r"[,;]", line[1] if line else ""):
        item = item.strip()
        if NAME.fullmatch(item) and item != name and item.casefold() not in RESERVED and item not in wanted:
            wanted.append(item)
    return ",".join(wanted[:4])


def archive_fallback(archive, prefix, name):
    """Read the Inherits line of a theme's own index.theme inside an archive."""
    wanted = Path(prefix) / "index.theme"
    try:
        for member in archive:
            if Path(member.name) == wanted and member.isfile() and member.size <= 65536:
                return fallback_themes(archive.extractfile(member).read().decode(errors="replace"), name)
    except ARCHIVE_ERRORS:
        pass
    return ""


def imported(name):
    """True only for a theme that this plugin imported for the user and nobody changed since."""
    if not NAME.fullmatch(name) or name in CATALOG:
        return False
    folder = ICONS[0] / name
    index = folder / "index.theme"
    try:
        entries = {entry.name for entry in folder.iterdir()} if folder.is_dir() and not folder.is_symlink() else set()
        if not ("index.theme" in entries and bool(entries & {"cursors", "hyprcursors"})
                and entries <= {"cursors", "index.theme", "hyprcursors", "manifest.hl"}
                and not any((folder / entry).is_symlink() for entry in entries)
                and index.stat().st_size < 1024):
            return False
        text = index.read_text()
        return text == import_index(name, fallback_themes(text, name))
    except (OSError, UnicodeDecodeError):
        return False


def remove_imported(name):
    """Delete an imported theme and its generated previews. Nothing else is removable."""
    if not imported(name):
        raise ValueError("Not an imported theme")
    with tempfile.TemporaryDirectory(dir=ICONS[0]) as tmp:
        # The theme disappears in one step. Cleanup never follows a link.
        (ICONS[0] / name).rename(Path(tmp) / name)
    cache = CACHE / name
    if cache.is_dir() and not cache.is_symlink():
        shutil.rmtree(cache, ignore_errors=True)


def import_archive(path):
    """Install every Xcursor theme in a local tar or zip archive."""
    path = Path(path).expanduser()
    if not path.is_absolute() or not path.is_file() or path.stat().st_size > IMPORT_LIMIT:
        raise ValueError("Unsupported archive")
    return import_bytes(path.read_bytes(), archive_stem(path))


def archive_url(url):
    """Accept only a plain HTTPS link and return it with the archive name it ends in."""
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.username or parts.password
            or len(url) > 2000 or not url.isprintable() or " " in url):
        raise ValueError("Unsupported link")
    return url, archive_stem(Path(Path(parts.path).name or "theme"))


def import_url(url, progress=None):
    """Download an archive over HTTPS into memory and import it like a local one."""
    url, fallback = archive_url(url)
    return import_bytes(fetch(url, IMPORT_LIMIT, progress), fallback)


def import_bytes(raw, fallback):
    """Install every Xcursor theme in a tar or zip archive held in memory.

    The archive is never executed and its paths are never followed. Only flat
    Xcursor files and local aliases reach the icons directory, exactly as for
    a curated download. A theme never replaces an installed or curated one.
    """
    imported, skipped = [], []
    target = ICONS[0]
    target.mkdir(parents=True, exist_ok=True)
    try:
        archive = release(raw)
    except ARCHIVE_ERRORS:
        raise ValueError("Unreadable archive") from None
    with tempfile.TemporaryDirectory(dir=target) as tmp, archive:
        try:
            themes = archive_themes(archive, fallback)
        except ARCHIVE_ERRORS:
            raise ValueError("Unreadable archive") from None
        if not themes:
            raise ValueError("No cursor theme in archive")
        for name, prefix in sorted(themes.items())[:IMPORT_THEMES]:
            reason = import_conflict(name)
            if not reason:
                folder = Path(tmp) / name
                kept = 0
                for part, extract in (("cursors", lambda: unpack(archive, [prefix], folder) or True),
                                      ("hyprcursors", lambda: unpack_hyprcursors(archive, prefix, folder))):
                    try:
                        kept += bool(extract())
                    except ARCHIVE_ERRORS:
                        # A theme may ship either format. Drop the incomplete one.
                        shutil.rmtree(folder / part, ignore_errors=True)
                        (folder / "manifest.hl").unlink(missing_ok=True)
                if kept:
                    (folder / "index.theme").write_text(import_index(name, archive_fallback(archive, prefix, name)))
                    folder.rename(target / name)
                    imported.append(name)
                    continue
                reason = "invalid"
            skipped.append(dict(name=name if NAME.fullmatch(name) else "", reason=reason))
    return imported, skipped


def png(data):
    """Render the first frame nearest 64 px. Xcursor pixels are premultiplied BGRA."""
    magic, header, _, count = struct.unpack_from("<4I", data)
    if magic != 0x72756358 or count > 4096:
        raise ValueError("Invalid Xcursor")
    entries = (struct.unpack_from("<3I", data, header + 12*i) for i in range(count))
    _, pos = min((abs(n - 64), p) for kind, n, p in entries if kind == 0xfffd0002)
    length, _, _, _, w, h = struct.unpack_from("<6I", data, pos)
    if not (0 < w <= 512 and 0 < h <= 512):
        raise ValueError("Invalid frame dimensions")
    start = pos + length
    pixels = data[start:start + 4*w*h]
    if len(pixels) != w*h*4:
        raise ValueError("Incomplete frame")
    rows = bytearray()
    for i, (b, g, r, a) in enumerate(struct.iter_unpack("4B", pixels)):
        if i % w == 0:
            rows.append(0)
        if 0 < a < 255:
            r, g, b = (min(255, v * 255 // a) for v in (r, g, b))
        rows.extend((r, g, b, a))

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def catalog_previews(name):
    """Return bundled static thumbnails, even on a clean offline installation."""
    if name not in CATALOG:
        return []
    directory = ROOT / "previews" / name
    return [path.as_uri() for shape in SHAPES
            if (path := directory / (shape + ".png")).is_file()]


def clean_png(data):
    """Rebuild a PNG from its essential chunks after checking its size and checksums."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a PNG")
    output, position, seen = [data[:8]], 8, []
    while position + 12 <= len(data):
        length, tag = struct.unpack_from(">I4s", data, position)
        body = data[position + 8:position + 8 + length]
        crc = data[position + 8 + length:position + 12 + length]
        if len(body) != length or len(crc) != 4 or struct.unpack(">I", crc)[0] != zlib.crc32(tag + body):
            raise ValueError("Damaged PNG")
        if tag == b"IHDR":
            width, height = struct.unpack_from(">2I", body)
            if seen or length != 13 or not (0 < width <= 1024 and 0 < height <= 1024):
                raise ValueError("Unsupported PNG")
        if tag in (b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND"):
            output.append(data[position:position + 12 + length])
            seen.append(tag)
        position += 12 + length
        if tag == b"IEND":
            break
    if seen[:1] != [b"IHDR"] or seen[-1:] != [b"IEND"] or b"IDAT" not in seen:
        raise ValueError("Incomplete PNG")
    return b"".join(output)


def hyprcursor_image(path):
    """Return one preview frame of a Hyprcursor shape as PNG bytes."""
    with path.open("rb") as handle, bounded_zip(handle, SHAPE_DIRECTORY) as shape:
        sizes = {info.filename: info.file_size for info in shape.infolist()[:256]}
        meta = next((name for name in ("meta.hl", "meta.toml") if sizes.get(name, 1 << 30) <= 65536), None)
        if not meta:
            raise ValueError("Missing shape description")
        text = shape.read(meta).decode(errors="replace")
        frames = re.findall(r"(\d{1,4})\s*,\s*([A-Za-z0-9_][A-Za-z0-9_.+-]{0,95}\.(?:png|svg))", text)
        frames = [(int(size), name) for size, name in frames if sizes.get(name, 1 << 30) <= 4_000_000]
        raster = [item for item in frames if item[1].endswith(".png")]
        if raster:
            image = clean_png(shape.read(min(raster, key=lambda item: abs(item[0] - 64))[1]))
        elif frames:
            # Vector shapes are drawn by librsvg in a separate process, never inside the shell.
            image = clean_png(subprocess.run(
                ["rsvg-convert", "--format=png", "--width=64", "--height=64", "--keep-aspect-ratio"],
                input=shape.read(frames[0][1]), capture_output=True, check=True, timeout=6).stdout)
        else:
            raise ValueError("Missing frames")
    return image


def hyprcursor_previews(name, directory):
    """Thumbnails for a theme that has no Xcursor files."""
    stamp = str(directory.stat().st_mtime_ns)
    cache = CACHE / name / ("hypr-" + stamp)
    done = cache / "ready"
    if not done.exists():
        cache.mkdir(parents=True, exist_ok=True)
        wanted = {alias: shape for shape, aliases in HYPR_SHAPES.items() for alias in reversed(aliases)}
        found = {}
        for path in sorted(directory.iterdir())[:512]:
            if not HLC.fullmatch(path.name) or path.is_symlink() or path.stat().st_size > 16_000_000:
                continue
            try:
                with path.open("rb") as handle, bounded_zip(handle, SHAPE_DIRECTORY) as shape:
                    listed = set(shape.namelist()[:256])
                    meta = next((item for item in ("meta.hl", "meta.toml") if item in listed), None)
                    text = shape.read(meta).decode(errors="replace") if meta and shape.getinfo(meta).file_size <= 65536 else ""
            except ARCHIVE_ERRORS:
                continue
            aliases = [path.name[:-4]] + [item.strip() for line in re.findall(r"^\s*define_override\s*=\s*(.+)$", text, re.MULTILINE)
                                           for item in line.strip("\"' ").split(";")]
            for position, alias in enumerate(aliases):
                shape_name = wanted.get(alias)
                if shape_name:
                    rank = (HYPR_SHAPES[shape_name].index(alias), position)
                    if rank < found.get(shape_name, ((99, 99), None))[0]:
                        found[shape_name] = (rank, path)
        for shape_name, (_, path) in found.items():
            try:
                (cache / (shape_name + ".png")).write_bytes(hyprcursor_image(path))
            except (*ARCHIVE_ERRORS, struct.error, subprocess.SubprocessError, KeyError):
                continue
        done.touch()
    return [path.as_uri() for shape in SHAPES if (path := cache / (shape + ".png")).is_file()]


def previews(name, folder):
    source = folder / "cursors/left_ptr" if folder else pack_path(name)
    if folder and not source.is_file():
        directory = hyprcursor_directory(folder)
        if directory:
            return hyprcursor_previews(name, directory)
    if not source.is_file():
        return catalog_previews(name)
    stamp = str(source.stat().st_mtime_ns)
    cache = CACHE / name / stamp
    done = cache / "ready"
    if not done.exists():
        cache.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            if not folder:
                folder = Path(tmp) / name
                with tarfile.open(source) as archive:
                    unpack(archive, [""], folder)
            for shape in SHAPES:
                path = folder / "cursors" / shape
                if path.is_file():
                    try:
                        with path.open("rb") as f:
                            image = png(f.read(16_000_000))
                        (cache / (shape + ".png")).write_bytes(image)
                    except (ValueError, struct.error, OSError):
                        continue
        done.touch()
    images = [p.as_uri() for shape in SHAPES if (p := cache / (shape + ".png")).is_file()]
    return images if (cache / "left_ptr.png").is_file() else catalog_previews(name) or images


# The family names cover the curated catalog and known locally installed variants.
# Unknown Xcursor themes keep their own identity.
FAMILY_PREFIXES = (
    ("bibata-modern-", "Bibata Modern"),
    ("bibata-original-", "Bibata Original"),
    ("phinger-cursors", "Phinger"),
    ("catppuccin-", "Catppuccin"),
    ("capitaine-cursors", "Capitaine"),
    ("macos-white", "Apple Cursor"),
    ("breezex-rosepine", "Rosé Pine"),
    ("nordzy", "Nordzy"),
    ("breezex", "BreezeX"),
    ("googledot", "GoogleDot"),
    ("vimix", "Vimix"),
    ("whitesur", "WhiteSur"),
    ("graphite", "Graphite"),
    ("qogir", "Qogir"),
    ("volantes", "Volantes"),
    ("layan", "Layan"),
    ("fluent", "Fluent"),
    ("oreo_", "Oreo"),
    ("future", "Future"),
    ("comixcursors-", "Comix"),
    ("banana", "Banana"),
    ("hackneyed", "Hackneyed"),
    ("lhackneyed", "Hackneyed"),
    # Tint: one group for each of its three families. Also groups builds in the user's own colours.
    ("tint-arc-", "Tint Arc"),
    ("tint-tail-", "Tint Tail"),
    ("tint-", "Tint"),
    # Retired from the catalog. Existing installations stay grouped.
    ("quintom_", "Quintom"),
    ("breeze", "Breeze"),
    ("material_", "Material"),
    ("sunity", "Sunity"),
)


def theme_metadata(name):
    lower = name.casefold()
    family = next((label for prefix, label in FAMILY_PREFIXES if lower.startswith(prefix)), "")
    if lower == "macos":
        family = "Apple Cursor"
    left = (
        (lower.startswith("bibata-") and lower.endswith("-right"))
        or (lower.startswith("nordzy-") and lower.endswith("-lefthand"))
        or (lower.startswith("phinger-") and lower.endswith("-left"))
        or lower.startswith("comixcursors-lh-")
        or lower.startswith("lhackneyed")
        or (lower.startswith("hackneyed-") and lower.endswith("-left"))
        or (lower.startswith("tint-") and lower.endswith("-left"))
    )
    label = CATALOG.get(name, (name,))[0]
    if name not in CATALOG and left:
        label = re.sub(r"-(Right|lefthand|left)$|(?<=^ComixCursors)-LH", "", label, flags=re.IGNORECASE)
        if lower.startswith("lhackneyed"):
            label = label[1:]
    if name not in CATALOG and lower.startswith("tint-"):
        label = label.replace("-", " ")
    return dict(label=label, family=family, leftHanded=left)


def listing(current):
    names = list(CATALOG)
    limit = len(names) + LOCAL_THEMES
    for base in ICONS:
        if base.is_dir():
            for d in sorted(base.iterdir()):
                if len(names) >= limit:
                    break
                if NAME.fullmatch(d.name) and d.name not in names and installed(d.name):
                    names.append(d.name)
    rows = []
    for key in names:
        folder = installed(key)
        status = "installed" if folder else ("offline" if pack_path(key).is_file() else "download")
        try:
            images = previews(key, folder)
        except (OSError, ValueError, tarfile.TarError):
            images = catalog_previews(key)
        rows.append(dict(key=key, status=status, current=key == current,
                         images=images, curated=key in CATALOG, imported=bool(folder) and imported(key),
                         hyprcursorOnly=bool(folder) and not (folder / "cursors/left_ptr").is_file(),
                         **theme_metadata(key)))
    return rows
