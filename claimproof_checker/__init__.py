"""Magic-byte video validator & supplemental EXIF/C2PA/ELA claim photo inspector."""

from .checks import (
    MAX_UPLOAD_BYTES,
    MIN_VIDEO_BYTES,
    SUPPLEMENTAL_DISCLAIMER,
    analyze_photo_bytes,
    is_valid_image_magic,
    is_valid_video_magic,
)

__all__ = [
    "MAX_UPLOAD_BYTES",
    "MIN_VIDEO_BYTES",
    "SUPPLEMENTAL_DISCLAIMER",
    "analyze_photo_bytes",
    "is_valid_image_magic",
    "is_valid_video_magic",
]
