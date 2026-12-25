#!/usr/bin/env python3
"""Apply runtime.delta.zip to a stock runtime.so and verify the result.

Usage:
    python tools/apply_runtime_delta.py --original stock_libminecraftpe.so \
        --delta runtime.delta.zip --out runtime.so
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import zipfile

FORMAT = "mcpe-so-chunk-patch-v1"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def apply_delta(original_path: str, delta_path: str, out_path: str | None) -> str:
    original = open(original_path, "rb").read()
    with zipfile.ZipFile(delta_path) as z:
        manifest = json.loads(z.read("manifest.json"))
        if manifest.get("format") != FORMAT:
            raise ValueError(f"unsupported delta format: {manifest.get('format')}")
        target, result = manifest["target"], manifest["result"]
        if len(original) != target["size"]:
            raise ValueError(f"baseline size mismatch: expected {target['size']}, got {len(original)}")
        if target.get("sha256") and sha256(original) != target["sha256"]:
            raise ValueError("baseline SHA-256 mismatch: wrong version or modified stock SO")

        out = bytearray(original)
        for c in manifest["chunks"]:
            part = z.read(c["file"])
            if len(part) != c["length"] or sha256(part) != c["sha256"]:
                raise ValueError(f"corrupt chunk {c['file']}")
            start = c["offset"]
            if start < 0 or start + c["length"] > len(out):
                raise ValueError(f"chunk out of bounds: {c['file']}")
            out[start:start + c["length"]] = part

        digest = sha256(bytes(out))
        if digest != result["sha256"]:
            raise ValueError(f"result SHA-256 mismatch: expected {result['sha256']}, got {digest}")
        if out_path:
            with open(out_path, "wb") as f:
                f.write(out)
        return digest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--original", required=True, help="stock runtime.so")
    ap.add_argument("--delta", required=True, help="runtime.delta.zip")
    ap.add_argument("--out", help="output complete runtime.so (optional)")
    args = ap.parse_args()
    digest = apply_delta(args.original, args.delta, args.out)
    print(f"delta applied, verified SHA-256: {digest}")
    if args.out:
        print(f"written {args.out} ({os.path.getsize(args.out)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
