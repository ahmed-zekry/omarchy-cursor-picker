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
from threading import Thread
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
    args = ["curl", "--fail", "--show-error", "--location", "--proto", "=https",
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


def installed(name):
    # Do not rediscover retired accent variants installed by earlier versions.
    if name.casefold().split("-", 1)[0] == "alkano":
        return None
    if NAME.fullmatch(name):
        for base in ICONS:
            if (base / name / "cursors/left_ptr").is_file():
                return base / name


def pack_path(name):
    if name not in CATALOG:
        raise ValueError("Unknown theme")
    return PACKS / (name + ".tar.gz")


def unpack(archive, prefix, target):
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
                out.write(data)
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
            if source == "Quintom":
                prefix = f"quintom-cursor-theme-d23e573/{name} Cursors/{name}"
            elif source == "Qogir-cursors":
                prefix = "Qogir-icon-theme-2025-02-15/src/cursors/dist"
            elif str(SOURCES[source]["source"]).endswith(".zst"):
                prefix = "usr/share/icons/" + name
            folder = Path(tmp) / name
            unpack(archive, prefix, folder)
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


def catalog_previews(name):
    """Return bundled static thumbnails, even on a clean offline installation."""
    if name not in CATALOG:
        return []
    directory = ROOT / "previews" / name
    return [path.as_uri() for shape in SHAPES
            if (path := directory / (shape + ".png")).is_file()]


def previews(name, folder):
    source = folder / "cursors/left_ptr" if folder else pack_path(name)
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
    images = [p.as_uri() for shape in SHAPES if (p := cache / (shape + ".png")).is_file()]
    return images if (cache / "left_ptr.png").is_file() else catalog_previews(name) or images


# The family names cover the curated catalog and known locally installed variants.
# Unknown Xcursor themes keep their own identity.
FAMILY_PREFIXES = (
    ("bibata-modern-", "Bibata Modern"),
    ("bibata-original-", "Bibata Original"),
    ("vimix", "Vimix"),
    ("nordzy", "Nordzy"),
    ("capitaine-cursors", "Capitaine"),
    ("comixcursors-", "Comix"),
    ("quintom_", "Quintom"),
    ("breeze", "Breeze"),
    ("qogir", "Qogir"),
    ("material_", "Material"),
    ("sunity", "Sunity"),
    ("hackneyed", "Hackneyed"),
    ("lhackneyed", "Hackneyed"),
)


def theme_metadata(name):
    lower = name.casefold()
    family = next((label for prefix, label in FAMILY_PREFIXES if lower.startswith(prefix)), "")
    left = (
        (lower.startswith("bibata-") and lower.endswith("-right"))
        or (lower.startswith("nordzy-") and lower.endswith("-lefthand"))
        or lower.startswith("lhackneyed")
        or (lower.startswith("hackneyed-") and lower.endswith("-left"))
    )
    label = CATALOG.get(name, (name,))[0]
    if name not in CATALOG and left:
        label = re.sub(r"-(Right|lefthand|left)$", "", label, flags=re.IGNORECASE)
        if lower.startswith("lhackneyed"):
            label = label[1:]
    return dict(label=label, family=family, leftHanded=left)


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
            images = catalog_previews(key)
        rows.append(dict(key=key, status=status, current=key == current,
                         images=images, curated=key in CATALOG, **theme_metadata(key)))
    return rows
