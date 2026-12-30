"""Core local magic-byte validation & supplemental photo metadata/ELA checks.

Zero external egress. Supplemental photo checks explicitly disclose that marketplaces
strip EXIF/C2PA metadata and re-encode uploaded JPEGs.
"""

from __future__ import annotations

import hashlib
import io
from typing import Any

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MIN_VIDEO_BYTES = 4096  # Reject trivial spoofed headers

AI_SOFTWARE_MARKERS = (
    b"midjourney",
    b"dall-e",
    b"dalle",
    b"firefly",
    b"stable diffusion",
    b"stablediffusion",
    b"comfyui",
    b"automatic1111",
    b"photoshop",
    b"generative fill",
    b"imagen",
    b"gemini",
    b"chatgpt",
    b"openai",
    b"flux",
    b"ideogram",
    b"canva",
    b"gimp",
    b"lightroom",
)

SUPPLEMENTAL_DISCLAIMER = (
    "SUPPLEMENTAL SIGNAL ONLY: Etsy, eBay, Airbnb, Shopify helpdesks, and messaging apps "
    "commonly strip EXIF/C2PA metadata and re-encode uploaded JPEGs. Missing metadata or "
    "re-compression artifacts alone are NOT proof of fraud. Always rely on a 5-second "
    "live-camera nonce video or physical item return before denying a legitimate claim."
)


def is_valid_video_magic(data: bytes, claimed_content_type: str = "") -> tuple[bool, str]:
    """Strict magic-byte verification for camera-recorded WebM/MP4 only.

    Rejects static JPEG, PNG, GIF, WebP, SVG, HTML, HEIC/AVIF, and arbitrary binaries.
    """
    if len(data) < 16:
        return False, "payload_too_short"
    ct = (claimed_content_type or "").split(";")[0].strip().lower()
    if ct.startswith(("image/", "text/", "application/pdf", "application/json")):
        return False, "static_media_rejected"
    if data.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a", b"<svg", b"<!do", b"<htm")):
        return False, "static_media_rejected"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return False, "static_media_rejected"
    if data.startswith(b"\x1a\x45\xdf\xa3"):
        return True, "video/webm"
    if len(data) >= 12 and data[4:8] == b"ftyp":
        brand = data[8:12]
        if brand in (b"heic", b"heix", b"hevc", b"hevx", b"avif", b"avis", b"mif1", b"msf1"):
            return False, "static_media_rejected"
        return True, "video/mp4"
    return False, "unsupported_video_container"


def is_valid_image_magic(data: bytes) -> bool:
    if len(data) < 12:
        return False
    if data.startswith(b"\xff\xd8\xff"):
        return True
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return True
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return True
    return False


def _dhash_bits(img: Any) -> int:
    from PIL import Image

    gray = img.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    px = list(gray.getdata())
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (1 if px[row * 9 + col] > px[row * 9 + col + 1] else 0)
    return bits


def _hist_cosine(img_a: Any, img_b: Any) -> float:
    ha = img_a.convert("RGB").resize((64, 64)).histogram()
    hb = img_b.convert("RGB").resize((64, 64)).histogram()
    dot = sum(a * b for a, b in zip(ha, hb))
    na = sum(a * a for a in ha) ** 0.5
    nb = sum(b * b for b in hb) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return round(dot / (na * nb), 4)


def analyze_photo_bytes(claim_bytes: bytes, sku_bytes: bytes | None = None) -> dict[str, Any]:
    """Inspect a claim photo for EXIF/C2PA/AI-editor markers and optional ELA / SKU diff."""
    if len(claim_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("claim_photo_too_large")
    if not is_valid_image_magic(claim_bytes):
        raise ValueError("invalid_claim_image_format")

    claim_sha256 = hashlib.sha256(claim_bytes).hexdigest()
    raw_lower = claim_bytes[:262144].lower()
    found_markers = sorted({m.decode("ascii") for m in AI_SOFTWARE_MARKERS if m in raw_lower})
    has_c2pa = (b"c2pa" in raw_lower) or (b"jumb" in raw_lower)

    fmt: str | None = None
    dimensions: str | None = None
    exif_present: bool | None = None
    software_tag = ""
    ela: dict[str, float] | None = None
    sku_comparison: dict[str, Any] | None = None

    try:
        from PIL import Image, ImageChops, ImageStat

        with Image.open(io.BytesIO(claim_bytes)) as img:
            fmt = (img.format or "UNKNOWN").upper()
            width, height = img.size
            dimensions = f"{width}x{height}"
            exif = img.getexif()
            exif_present = len(exif) > 0
            software_tag = str(exif.get(305, "") or "").strip()[:120]

            rgb = img.convert("RGB")
            if max(rgb.size) > 1024:
                rgb.thumbnail((1024, 1024))
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=90)
            buf.seek(0)
            with Image.open(buf) as resaved:
                diff = ImageChops.difference(rgb, resaved.convert("RGB"))
                stat = ImageStat.Stat(diff)
                ela = {
                    "mean": round(sum(stat.mean) / 3.0, 2),
                    "stddev": round(sum(stat.stddev) / 3.0, 2),
                    "max": max(hi for _, hi in stat.extrema),
                }

            if sku_bytes is not None:
                if len(sku_bytes) > MAX_UPLOAD_BYTES:
                    raise ValueError("sku_photo_too_large")
                if not is_valid_image_magic(sku_bytes):
                    raise ValueError("invalid_sku_image_format")
                with Image.open(io.BytesIO(sku_bytes)) as sku_img:
                    hamming = bin(_dhash_bits(rgb) ^ _dhash_bits(sku_img)).count("1")
                    hash_sim = round(1.0 - (hamming / 64.0), 4)
                    color_sim = _hist_cosine(rgb, sku_img)
                    sku_comparison = {
                        "dhashHammingDistance": hamming,
                        "dhashSimilarity": hash_sim,
                        "colorHistogramCosine": color_sim,
                        "packagingMismatchSignal": bool(hash_sim < 0.55 and color_sim < 0.65),
                    }
    except ImportError:
        pass

    flags: list[str] = []
    if found_markers:
        flags.append(f"editor_or_ai_marker:{','.join(found_markers)}")
    if software_tag:
        flags.append(f"exif_software:{software_tag}")
    if has_c2pa:
        flags.append("c2pa_jumbf_marker_present")
    if exif_present is False:
        flags.append("exif_absent_common_on_marketplaces")
    if ela is not None and (ela["stddev"] >= 6.5 or ela["max"] >= 95):
        flags.append("elevated_ela_compression_variance")
    if sku_comparison and sku_comparison["packagingMismatchSignal"]:
        flags.append("low_similarity_vs_reference_sku")

    recommend_live_video = bool(
        found_markers
        or has_c2pa
        or (ela is not None and ela["stddev"] >= 6.5)
        or (sku_comparison and sku_comparison["packagingMismatchSignal"])
    )

    return {
        "claimSha256": claim_sha256,
        "format": fmt,
        "dimensions": dimensions,
        "exifPresent": exif_present,
        "exifSoftware": software_tag or None,
        "c2paMarkerPresent": has_c2pa,
        "softwareMarkersFound": found_markers,
        "ela": ela,
        "skuComparison": sku_comparison,
        "flags": flags,
        "recommendation": "REQUEST_LIVE_VIDEO_NONCE" if recommend_live_video else "OPTIONAL_LIVE_VIDEO_OR_RETURN",
        "disclaimer": SUPPLEMENTAL_DISCLAIMER,
    }
