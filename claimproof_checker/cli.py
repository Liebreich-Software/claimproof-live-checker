"""Command-line entry point for claimproof-live-checker."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
from collections.abc import Sequence

from .checks import MAX_UPLOAD_BYTES, MIN_VIDEO_BYTES, analyze_photo_bytes, is_valid_video_magic


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="claimproof-check",
        description="Local magic-byte WebM/MP4 validator & supplemental EXIF/C2PA/ELA claim photo inspector.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    vid = sub.add_parser("video", help="Validate a camera-recorded WebM/MP4 clip via magic bytes & size bounds.")
    vid.add_argument("file", help="Path to recorded clip.")
    vid.add_argument("--content-type", default="", help="Optional claimed HTTP Content-Type header.")
    vid.add_argument("--json", action="store_true")

    pho = sub.add_parser("photo", help="Inspect a claim photo for EXIF/C2PA/AI-editor markers & optional ELA/SKU diff.")
    pho.add_argument("file", help="Path to claim photo (JPEG/PNG/WebP).")
    pho.add_argument("--sku", default="", help="Optional reference SKU photo for packaging diff (requires Pillow).")
    pho.add_argument("--json", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "video":
        path = pathlib.Path(args.file)
        data = path.read_bytes()
        valid, detail = is_valid_video_magic(data, args.content_type)
        size_ok = MIN_VIDEO_BYTES <= len(data) <= MAX_UPLOAD_BYTES
        ok = valid and size_ok
        out = {
            "ok": ok,
            "file": path.name,
            "bytes": len(data),
            "sizeOk": size_ok,
            "mimeOrReason": detail if valid else detail,
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        if args.json:
            print(json.dumps(out, indent=2))
        else:
            print(f"{'PASS' if ok else 'REJECT'}  {path.name}  bytes={len(data)}  type={detail}")
        return 0 if ok else 1

    if args.cmd == "photo":
        claim = pathlib.Path(args.file).read_bytes()
        sku = pathlib.Path(args.sku).read_bytes() if args.sku else None
        try:
            report = analyze_photo_bytes(claim, sku)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"Recommendation: {report['recommendation']}")
            print(f"SHA-256:        {report['claimSha256']}")
            print(f"C2PA / AI tags: c2pa={report['c2paMarkerPresent']} markers={report['softwareMarkersFound']}")
            if report["flags"]:
                print("Flags:          " + ", ".join(report["flags"]))
            print(f"\n{report['disclaimer']}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
