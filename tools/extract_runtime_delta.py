#!/usr/bin/env python3
"""Build runtime.delta.zip from the modified runtime.so alone.

The delta is a chunked binary overlay: 11 ELF regions that differ between the
stock (PairIP-protected) libminecraftpe.so and the modified one. Region offsets
are derived purely from the modified ELF's own headers, so the stock APK/SO is
not required to produce the delta. Passing --original additionally fills in the
baseline SHA-256 and verifies that applying the delta reproduces --modified.

Usage:
    python tools/extract_runtime_delta.py --modified runtime.so \
        --out runtime.delta.zip [--original stock_libminecraftpe.so] \
        [--version 1.27.0.22] [--release-note-out delta-note.md]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
import zipfile

FORMAT = "mcpe-so-chunk-patch-v1"
SECTIONS = [
    ".dynstr", ".data", ".dynsym", ".gnu.version",
    ".gnu.version_r", ".rela.plt", ".dynamic",
]
MB = 1024 * 1024


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def regions_from_elf(data: bytes) -> list[tuple[int, int, str]]:
    (_, _, _, _, e_phoff, e_shoff, _, e_ehsize, e_phentsize, e_phnum,
     e_shentsize, e_shnum, e_shstrndx) = struct.unpack_from("<HHIQQQIHHHHHH", data, 16)
    phs = [struct.unpack_from("<IIQQQQQQ", data, e_phoff + i * e_phentsize) for i in range(e_phnum)]
    raw = [struct.unpack_from("<IIQQQQIIQQ", data, e_shoff + i * e_shentsize) for i in range(e_shnum)]
    stroff = raw[e_shstrndx][4]
    secs = []
    for nm, typ, _fl, _addr, off, sz, *_ in raw:
        end = data.index(b"\x00", stroff + nm)
        secs.append(dict(name=data[stroff + nm:end].decode("latin1"),
                         type=typ, off=off, size=sz))
    by_name = {s["name"]: s for s in secs}
    ordered = sorted(
        [s for s in secs if s["name"] and s["type"] != 8 and s["size"] > 0],
        key=lambda s: s["off"],
    )
    next_off = {
        s["name"]: ordered[i + 1]["off"] if i + 1 < len(ordered) else len(data)
        for i, s in enumerate(ordered)
    }

    regions = [
        (0, e_ehsize, "ELF header"),
        (e_phoff, e_phoff + e_phnum * e_phentsize, "Program header table"),
    ]
    # Second small R|X PT_LOAD (PH5), 4 KB.
    ph5 = [p for p in phs if p[0] == 1 and p[1] == 5 and p[2] > 0 and p[5] <= 65536]
    if len(ph5) != 1:
        raise ValueError(f"expected exactly one small R|X PT_LOAD, found {len(ph5)}")
    p = ph5[0]
    regions.append((p[2], p[2] + p[5], "PH5"))
    for name in SECTIONS:
        if name not in by_name:
            raise ValueError(f"missing ELF section {name}")
        s = by_name[name]
        # Extend to the next section so the bytes the stock SO has beyond the
        # shortened section are overwritten too.
        regions.append((s["off"], next_off[name], name))
    # Extend to EOF: the stock ELF may have extra section header entries
    # (e.g. two .note.* headers) dropped from the modified ELF.
    regions.append((e_shoff, len(data), "Section header table"))
    regions.sort()
    return regions


def build_delta(modified_path: str, out_path: str, original_path: str | None) -> tuple[dict, bytes]:
    modified = open(modified_path, "rb").read()
    original = open(original_path, "rb").read() if original_path else None
    if original is not None and len(original) != len(modified):
        raise ValueError(f"SO size mismatch: original {len(original)}, modified {len(modified)}")

    regions = regions_from_elf(modified)
    manifest = {
        "format": FORMAT,
        "description": "Overlay chunks at absolute offsets onto the stock runtime.so to obtain the modified one.",
        "target": {
            "name": "runtime.so",
            "size": len(modified),
            "sha256": sha256(original) if original is not None else None,
        },
        "result": {
            "name": "runtime.so",
            "size": len(modified),
            "sha256": sha256(modified),
        },
        "chunk_count": len(regions),
        "total_chunk_bytes": sum(hi - lo for lo, hi, _ in regions),
        "chunks": [],
    }
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for idx, (lo, hi, label) in enumerate(regions):
            part = modified[lo:hi]
            fname = f"chunks/{idx:02d}_0x{lo:08x}_0x{hi:08x}.bin"
            z.writestr(fname, part)
            entry = {"file": fname, "label": label, "offset": lo,
                     "length": hi - lo, "sha256": sha256(part)}
            if original is not None:
                entry["original_sha256"] = sha256(original[lo:hi])
            manifest["chunks"].append(entry)
        manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")
        z.writestr("manifest.json", manifest_bytes)

    if original is not None:
        patched = bytearray(original)
        for c in manifest["chunks"]:
            start = c["offset"]
            patched[start:start + c["length"]] = modified[start:start + c["length"]]
        if sha256(bytes(patched)) != manifest["result"]["sha256"]:
            raise ValueError("delta does not reproduce the modified SO")
    return manifest, manifest_bytes


def release_note(version: str, delta_path: str, manifest: dict) -> str:
    data = open(delta_path, "rb").read()
    lines = [
        "",
        "## Runtime Delta (Incremental)",
        "",
        f"`runtime.delta.zip` contains only the {manifest['chunk_count']} changed ELF regions; "
        "overlay them onto the stock `runtime.so` to obtain the modified runtime.",
        "",
        "| File | Size | MD5 |",
        "|------|------|-----|",
        f"| `runtime.delta.zip` | {len(data)} bytes ({len(data)/MB:.2f} MB) | `{md5(data)}` |",
        "",
        f"runtime.delta.zip MD5: {md5(data)}",
        f"runtime.delta.zip size: {len(data)} bytes",
        f"runtime.so size: {manifest['result']['size']} bytes",
        f"runtime.so SHA256: {manifest['result']['sha256']}",
    ]
    if manifest["target"].get("sha256"):
        lines.append(f"runtime.so baseline SHA256: {manifest['target']['sha256']}")
    lines.append(f"runtime.delta.zip version: {version}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--modified", required=True, help="modified runtime.so")
    ap.add_argument("--out", required=True, help="output runtime.delta.zip")
    ap.add_argument("--original", help="stock libminecraftpe.so (optional, enables baseline hash + verify)")
    ap.add_argument("--version", default="", help="release version for metadata")
    ap.add_argument("--release-note-out", help="write Release body metadata block to this file")
    args = ap.parse_args()

    manifest, _ = build_delta(args.modified, args.out, args.original)
    size = os.path.getsize(args.out)
    print(f"built {args.out}: {size} bytes ({size/MB:.3f} MB), "
          f"{manifest['chunk_count']} chunks, raw {manifest['total_chunk_bytes']/MB:.3f} MB")
    print(f"result sha256: {manifest['result']['sha256']}")
    if manifest["target"].get("sha256"):
        print(f"baseline sha256: {manifest['target']['sha256']}")
    if args.release_note_out:
        note = release_note(args.version, args.out, manifest)
        with open(args.release_note_out, "w", encoding="utf-8") as f:
            f.write(note)
        print(f"release note written to {args.release_note_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
