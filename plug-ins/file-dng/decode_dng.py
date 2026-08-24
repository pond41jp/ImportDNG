#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 pond41jp
"""Decode a DNG with rawpy (MSVC CPython helper, not GIMP's MinGW Python)."""

import argparse
import os
import struct
import sys

MAGIC = b"GIMP-DNG"
VERSION = 1
KIND_RGB = 0
KIND_JPEG = 1

_HERE = os.path.dirname(os.path.abspath(__file__))
_VENDOR = os.path.join(_HERE, "vendor")


def _prepare_vendor():
    if not os.path.isdir(_VENDOR):
        raise RuntimeError("Vendor packages are missing. Run scripts/vendor-deps.ps1.")
    if _VENDOR not in sys.path:
        sys.path.insert(0, _VENDOR)
    if hasattr(os, "add_dll_directory"):
        os.add_dll_directory(_VENDOR)
        for name in os.listdir(_VENDOR):
            path = os.path.join(_VENDOR, name)
            if os.path.isdir(path) and name.endswith(".libs"):
                os.add_dll_directory(path)


def _libraw_message(exc):
    text = str(exc)
    lowered = text.lower()
    if "jxl" in lowered or "jpeg xl" in lowered or "jpegxl" in lowered:
        text += (
            " JPEG-XL compressed DNG (some phone ProRAW files) is not supported by this LibRaw build."
        )
    return text


def _write_payload(path, width, height, full_w, full_h, bps, kind, payload):
    header = struct.pack(
        "<8s7I",
        MAGIC,
        VERSION,
        int(width),
        int(height),
        int(full_w),
        int(full_h),
        int(bps),
        int(kind),
    )
    with open(path, "wb") as handle:
        handle.write(header)
        handle.write(payload)


def decode(src, dest, thumb_size):
    _prepare_vendor()
    import numpy as np
    import rawpy

    with rawpy.imread(src) as raw:
        sizes = raw.sizes
        full_w = int(getattr(sizes, "width", 0) or 0)
        full_h = int(getattr(sizes, "height", 0) or 0)

        if thumb_size:
            thumb = None
            try:
                thumb = raw.extract_thumb()
            except Exception:
                thumb = None

            if thumb is not None and thumb.format == rawpy.ThumbFormat.JPEG:
                _write_payload(
                    dest, 0, 0, full_w, full_h, 8, KIND_JPEG, bytes(thumb.data)
                )
                return
            if thumb is not None and thumb.format == rawpy.ThumbFormat.BITMAP:
                rgb = np.ascontiguousarray(thumb.data, dtype=np.uint8)
                height, width = rgb.shape[:2]
                _write_payload(
                    dest, width, height, full_w, full_h, 8, KIND_RGB, rgb.tobytes()
                )
                return
            rgb = raw.postprocess(
                use_camera_wb=True,
                output_bps=8,
                half_size=True,
                output_color=rawpy.ColorSpace.sRGB,
            )
        else:
            rgb = raw.postprocess(
                use_camera_wb=True,
                output_bps=16,
                output_color=rawpy.ColorSpace.sRGB,
            )

        rgb = np.ascontiguousarray(rgb)
        height, width = rgb.shape[:2]
        bps = 16 if rgb.dtype == np.uint16 else 8
        _write_payload(
            dest, width, height, full_w, full_h, bps, KIND_RGB, rgb.tobytes()
        )


def main(argv):
    parser = argparse.ArgumentParser(description="Decode DNG for the GIMP file-dng plug-in.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--thumb", type=int, default=0)
    args = parser.parse_args(argv)
    try:
        decode(args.input, args.output, args.thumb)
    except Exception as exc:
        sys.stderr.write(_libraw_message(exc) + "\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
