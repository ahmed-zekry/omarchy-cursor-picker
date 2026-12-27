"""Generate static, non-installable preview PNGs from verified offline packs."""
import argparse
from pathlib import Path
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import library


def generate(packs, output):
    for name in library.CATALOG:
        archive_path = packs / (name + ".tar.gz")
        with tempfile.TemporaryDirectory() as temp, tarfile.open(archive_path, "r:gz") as archive:
            folder = Path(temp) / name
            library.unpack(archive, [""], folder)
            destination = output / name
            destination.mkdir(parents=True, exist_ok=True)
            for shape in library.SHAPES:
                path = folder / "cursors" / shape
                if path.is_file():
                    with path.open("rb") as handle:
                        (destination / (shape + ".png")).write_bytes(library.png(handle.read(16_000_000)))
            if not (destination / "left_ptr.png").is_file():
                raise ValueError(f"Missing pointer preview for {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packs", required=True, type=Path, help="Path to locally prepared offline packs")
    parser.add_argument("--output", type=Path, default=library.ROOT / "previews")
    args = parser.parse_args()
    generate(args.packs, args.output)
