"""download (if missing) + parse the three public EVA transliterations.

sources (voynich.nu, CC0): ZL3b Zandbergen-Landini, IT2a Takahashi,
RF1b reference (derived from ZL + Claston, NOT independent of ZL).
output: data/processed/lines.jsonl, one row per locus per source.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from voynich import parse_ivtff, write_jsonl  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SOURCES = {
    "ZL3b": "ZL3b-n.txt",
    "IT2a": "IT2a-n.txt",
    "RF1b": "RF1b-er.txt",
}
BASE = "https://www.voynich.nu/data/"


def main():
    all_lines = []
    for source, fname in SOURCES.items():
        path = ROOT / "data" / "raw" / fname
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            print(f"downloading {BASE}{fname}")
            urllib.request.urlretrieve(BASE + fname, path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines = parse_ivtff(path, source)
        print(f"{source}: {len(lines)} loci, sha256 {digest}")
        all_lines += lines
    out = ROOT / "data" / "processed" / "lines.jsonl"
    write_jsonl(all_lines, out)
    print(f"wrote {len(all_lines)} rows -> {out}")


if __name__ == "__main__":
    main()
