from __future__ import annotations

import io
import json
import pathlib
import unittest

from claimproof_checker.checks import (
    SUPPLEMENTAL_DISCLAIMER,
    analyze_photo_bytes,
    is_valid_video_magic,
)


class ClaimProofCheckerTests(unittest.TestCase):
    def test_accepts_webm_and_mp4(self) -> None:
        webm = b"\x1a\x45\xdf\xa3" + b"\x00" * 4096
        mp4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 4096
        self.assertEqual(is_valid_video_magic(webm), (True, "video/webm"))
        self.assertEqual(is_valid_video_magic(mp4), (True, "video/mp4"))

    def test_rejects_static_images_html_and_heic_polyglots(self) -> None:
        samples = [
            (b"\xff\xd8\xff\xe0" + b"\x00" * 64, "image/jpeg"),
            (b"\x89PNG\r\n\x1a\n" + b"\x00" * 64, "video/webm"),
            (b"GIF89a" + b"\x00" * 64, "video/mp4"),
            (b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 64, "video/webm"),
            (b"<svg xmlns='http://www.w3.org/2000/svg'></svg>", ""),
            (b"<!doctype html><html></html>", ""),
            (b"\x00\x00\x00\x18ftypheic" + b"\x00" * 64, "video/mp4"),
            (b"\x1a\x45\xdf\xa3" + b"\x00" * 64, "image/jpeg"),
        ]
        for data, ct in samples:
            ok, reason = is_valid_video_magic(data, ct)
            self.assertFalse(ok, f"Should reject {data[:12]!r} ({ct})")
            self.assertEqual(reason, "static_media_rejected")

    def test_photo_markers_and_disclaimer(self) -> None:
        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (64, 64), (200, 30, 30)).save(buf, format="JPEG")
        raw = buf.getvalue() + b" c2pa midjourney "
        report = analyze_photo_bytes(raw)
        self.assertTrue(report["c2paMarkerPresent"])
        self.assertIn("midjourney", report["softwareMarkersFound"])
        self.assertEqual(report["recommendation"], "REQUEST_LIVE_VIDEO_NONCE")
        self.assertEqual(report["disclaimer"], SUPPLEMENTAL_DISCLAIMER)

    def test_sku_mismatch_signal(self) -> None:
        from PIL import Image

        b1, b2 = io.BytesIO(), io.BytesIO()
        img1 = Image.new("RGB", (64, 64))
        img2 = Image.new("RGB", (64, 64))
        for y in range(64):
            for x in range(64):
                img1.putpixel((x, y), (min(255, x * 4), 20, 10))
                img2.putpixel((x, y), (10, min(255, (63 - x) * 4), min(255, (63 - y) * 4)))
        img1.save(b1, format="PNG")
        img2.save(b2, format="PNG")
        report = analyze_photo_bytes(b1.getvalue(), b2.getvalue())
        self.assertIsNotNone(report["skuComparison"])
        self.assertLess(report["skuComparison"]["colorHistogramCosine"], 0.65)
        self.assertTrue(report["skuComparison"]["packagingMismatchSignal"])

    def test_mv3_manifest_minimal_permissions(self) -> None:
        manifest_path = pathlib.Path(__file__).resolve().parent.parent / "extension" / "manifest.json"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(data["manifest_version"], 3)
        self.assertNotIn("host_permissions", data)
        self.assertEqual(sorted(data["permissions"]), ["sidePanel", "storage"])


if __name__ == "__main__":
    unittest.main()
