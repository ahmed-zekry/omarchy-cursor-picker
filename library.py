"""User-local Xcursor collection. No package scripts or archive paths are executed."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tarfile
import tempfile
from urllib.parse import urlsplit
import zlib

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
DATA = Path(os.getenv("XDG_DATA_HOME") or HOME / ".local/share")
PACKS = DATA / "cursor-picker/packs"
CACHE = Path(os.getenv("XDG_CACHE_HOME") or HOME / ".cache") / "cursor-picker/previews"
ICONS = (DATA / "icons", HOME / ".icons", Path("/usr/local/share/icons"), Path("/usr/share/icons"))
CATALOG = {}
for line in (ROOT / "themes.tsv").read_text().splitlines():
    name, label, source = line.split("\t")
    CATALOG[name] = (label, source)
SOURCES = json.loads((ROOT / "sources.json").read_text())
NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,95}")
SIZES = (16, 20, 24, 28, 32, 36, 40, 48, 56, 64, 72, 96)
SHAPES = ("left_ptr", "hand2", "xterm", "sb_h_double_arrow")


def fetch(url, limit=16_000_000):
    return subprocess.check_output(["curl", "--fail", "--silent", "--show-error",
        "--location", "--proto", "=https", "--max-time", "75", "--connect-timeout", "12",
        "--max-filesize", str(limit), url], timeout=80)


def download(source):
    entry = SOURCES[source]
    url = entry["source"]
    if isinstance(url, list):
        project, slot = url
        response = fetch(f"https://api.opendesktop.org/ocs/v1/content/data/{project}?format=json", 512000)
        url = json.loads(response)["data"][0][f"downloadlink{slot}"]
        if not (urlsplit(url).hostname or "").endswith(".pling.com"):
            raise ValueError("Unexpected download host")
    raw = fetch(url)
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError("Unexpected release checksum")
    return raw


# https://store.kde.org/p/999933/ lists the nominal size offsets for each accent.
OFFSETS = {"Amber": 1, "Emerald": 4, "Plum": 5, "Scarlet": 6, "Sky": 7}
def split_cursor(data, offset):
    # Xcursor stores the nominal size in both the TOC and each frame header.
    # Retain every animation frame, hotspot and delay for the chosen accent.
    sizes = {16 + offset: 32, 28 + offset: 48, 39 + offset: 64}
    count = struct.unpack_from("<I", data, 12)[0]
    frames = []
    for i in range(count):
        kind, nominal, pos = struct.unpack_from("<III", data, 16 + i * 12)
        if nominal not in sizes:
            continue
        size = sizes[nominal]
        frame = bytearray(data[pos:pos + 36 + size * size * 4])
        struct.pack_into("<I", frame, 8, size)
        frames.append((kind, size, frame))
    header = bytearray(data[:12]) + struct.pack("<I", len(frames))
    body = bytearray()
    for kind, size, frame in frames:
        header.extend(struct.pack("<III", kind, size, 16 + 12 * len(frames) + len(body)))
        body.extend(frame)
    return header + body


def installed(name):
    if NAME.fullmatch(name):
        for base in ICONS:
            if (base / name / "cursors/left_ptr").is_file():
                return base / name


def pack_path(name):
    if name not in CATALOG:
        raise ValueError("Unknown theme")
    return PACKS / (name + ".tar.gz")


def unpack(archive, prefix, target, accent=None):
    """Restrict output to flat cursor files and local aliases. Never write through links."""
    cursors = target / "cursors"
    cursors.mkdir(parents=True)
    budget = 96 * 1024 * 1024
    for member in archive:
        path = Path(member.name)
        if path.parent != Path(prefix) / "cursors" or path.name in (".", ".."):
            continue
        dest = cursors / path.name
        if member.isfile():
            budget -= member.size
            if budget < 0 or member.size > 32_000_000:
                raise ValueError("Oversized cursor")
            data = archive.extractfile(member).read()
            if data[:4] != b"Xcur":
                continue
            with dest.open("xb") as out:
                out.write(split_cursor(data, accent) if accent is not None else data)
        elif member.issym() and NAME.fullmatch(member.linkname):
            dest.symlink_to(member.linkname)
    if not (cursors / "left_ptr").is_file():
        raise ValueError("Missing pointer")
    (target / "index.theme").write_text(f"[Icon Theme]\nName={target.name}\nExample=left_ptr\n")


def prepare(source, raw):
    PACKS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=PACKS) as tmp, tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        for name, (_, key) in CATALOG.items():
            if source != key or pack_path(name).exists():
                continue
            prefix = name
            accent = None
            if source == "alkano":
                prefix = "Alkano-aio"
                accent = OFFSETS[name.split("-")[1]]
            elif source == "Quintom":
                prefix = f"quintom-cursor-theme-d23e573/{name} Cursors/{name}"
            elif source == "Qogir-cursors":
                prefix = "Qogir-icon-theme-2025-02-15/src/cursors/dist"
            elif str(SOURCES[source]["source"]).endswith(".zst"):
                prefix = "usr/share/icons/" + name
            folder = Path(tmp) / name
            unpack(archive, prefix, folder, accent)
            output = folder / "ready.tar.gz"
            with tarfile.open(output, "w:gz", compresslevel=3) as pack:
                pack.add(folder / "cursors", "cursors")
                pack.add(folder / "index.theme", "index.theme")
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
            unpack(archive, "", folder)
        folder.rename(target)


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


def previews(name, folder):
    source = folder / "cursors/left_ptr" if folder else pack_path(name)
    if not source.is_file():
        return []
    stamp = str(source.stat().st_mtime_ns)
    cache = CACHE / name / stamp
    done = cache / "ready"
    if not done.exists():
        cache.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            if not folder:
                folder = Path(tmp) / name
                with tarfile.open(source) as archive:
                    unpack(archive, "", folder)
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
    return [p.as_uri() for shape in SHAPES if (p := cache / (shape + ".png")).is_file()]


def listing(current):
    names = list(CATALOG)
    for base in ICONS:
        if base.is_dir():
            for d in sorted(base.iterdir()):
                if len(names) >= 256:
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
            images = []
        rows.append(dict(key=key, label=CATALOG.get(key, (key,))[0], status=status,
                         current=key == current, images=images, curated=key in CATALOG))
    return rows
