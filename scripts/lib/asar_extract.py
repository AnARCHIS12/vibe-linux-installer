"""Extract an Electron asar archive (and its .unpacked sibling) into a directory.

Format: a Chromium "pickle" header (uint32 sizes) followed by a JSON index whose
entries give each file's offset and size relative to the end of the header.
Files flagged "unpacked" live in <archive>.unpacked/ instead.
Every extracted path is checked to stay inside the destination directory.
"""

from __future__ import annotations

import argparse
import json
import shutil
import struct
import sys
from pathlib import Path
from typing import Any


class AsarError(Exception):
    """Raised when the archive is malformed or unsafe."""


def read_index(archive: Path) -> tuple[dict[str, Any], int]:
    """Return (JSON index, absolute offset where file data begins)."""
    with archive.open("rb") as fh:
        head = fh.read(16)
        if len(head) < 16:
            raise AsarError("truncated header")
        _, header_size, _, json_size = struct.unpack("<IIII", head)
        raw = fh.read(json_size)
    if len(raw) != json_size:
        raise AsarError("truncated index")
    return json.loads(raw.decode("utf-8")), 8 + header_size


def safe_join(root: Path, relative: str) -> Path:
    target = (root / relative).resolve()
    if target != root and root not in target.parents:
        raise AsarError(f"unsafe path in archive: {relative}")
    return target


def copy_range(archive: Path, offset: int, size: int, dest: Path) -> None:
    with archive.open("rb") as src, dest.open("wb") as out:
        src.seek(offset)
        remaining = size
        while remaining:
            chunk = src.read(min(remaining, 1 << 20))
            if not chunk:
                raise AsarError(f"truncated data for {dest.name}")
            out.write(chunk)
            remaining -= len(chunk)


def extract_entry(ctx: dict[str, Any], rel: str, node: dict[str, Any]) -> None:
    dest = safe_join(ctx["root"], rel)
    if "files" in node:
        dest.mkdir(parents=True, exist_ok=True)
        for name, child in node["files"].items():
            extract_entry(ctx, f"{rel}/{name}" if rel else name, child)
        return
    if "link" in node:
        return  # symlinks are not needed by the application and are skipped on purpose
    dest.parent.mkdir(parents=True, exist_ok=True)
    if node.get("unpacked"):
        source = safe_join(ctx["unpacked"], rel)
        if source.exists():
            shutil.copy2(source, dest)
        return  # missing unpacked files belong to other platforms
    copy_range(
        ctx["archive"], ctx["base"] + int(node["offset"]), int(node["size"]), dest
    )
    if node.get("executable"):
        dest.chmod(0o755)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    root = args.destination.resolve()
    root.mkdir(parents=True, exist_ok=True)
    try:
        index, base = read_index(args.archive)
        ctx = {
            "root": root,
            "archive": args.archive,
            "base": base,
            "unpacked": Path(str(args.archive) + ".unpacked").resolve(),
        }
        extract_entry(ctx, "", index)
    except (AsarError, OSError, ValueError, KeyError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
