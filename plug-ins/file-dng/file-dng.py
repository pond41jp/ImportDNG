#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 pond41jp

# GIMP 3 plug-in: load Adobe DNG via a LibRaw (rawpy) helper process.
# GIMP's Windows Python is MinGW, so official rawpy wheels run in a bundled
# MSVC embeddable CPython instead of in-process.

import array
import os
import struct
import subprocess
import sys
import tempfile

_PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
_RUNTIME_PYTHON = os.path.join(_PLUGIN_DIR, "runtime", "python.exe")
_DECODER = os.path.join(_PLUGIN_DIR, "decode_dng.py")

MAGIC = b"GIMP-DNG"
KIND_RGB = 0
KIND_JPEG = 1

import gi
gi.require_version("Gimp", "3.0")
from gi.repository import Gimp
gi.require_version("Gegl", "0.4")
from gi.repository import Gegl
from gi.repository import GObject
from gi.repository import GLib
from gi.repository import Gio


def N_(message):
    return message


def _(message):
    return GLib.dgettext(None, message)


def _fail(procedure, message):
    return procedure.new_return_values(
        Gimp.PDBStatusType.EXECUTION_ERROR,
        GLib.Error(str(message)),
    )


def _rectangle(x, y, width, height):
    if hasattr(Gegl.Rectangle, "new"):
        try:
            return Gegl.Rectangle.new(x, y, width, height)
        except TypeError:
            pass
    rect = Gegl.Rectangle()
    rect.x = int(x)
    rect.y = int(y)
    rect.width = int(width)
    rect.height = int(height)
    return rect


def _buffer_set(buf, rect, babl_format, data):
    try:
        buf.set(rect, babl_format, data)
        return
    except TypeError:
        if "u16" in babl_format:
            buf.set(rect, babl_format, array.array("H", data))
        else:
            buf.set(rect, babl_format, list(data))


def _image_from_pixels(width, height, bps, payload, layer_name):
    if bps == 16:
        precision = Gimp.Precision.U16_NON_LINEAR
        babl_format = "R'G'B' u16"
        expected = width * height * 6
    else:
        precision = Gimp.Precision.U8_NON_LINEAR
        babl_format = "R'G'B' u8"
        expected = width * height * 3

    if len(payload) < expected:
        raise RuntimeError("Decoded DNG pixel payload is truncated.")

    image = Gimp.Image.new_with_precision(
        width, height, Gimp.ImageBaseType.RGB, precision
    )
    layer = Gimp.Layer.new(
        image,
        layer_name,
        width,
        height,
        Gimp.ImageType.RGB_IMAGE,
        100.0,
        Gimp.LayerMode.NORMAL,
    )
    image.insert_layer(layer, None, 0)

    buf = layer.get_buffer()
    _buffer_set(buf, _rectangle(0, 0, width, height), babl_format, payload[:expected])
    buf.flush()
    layer.update(0, 0, width, height)
    return image


def _load_jpeg_bytes(payload):
    fd, path = tempfile.mkstemp(suffix=".jpg")
    os.close(fd)
    try:
        with open(path, "wb") as handle:
            handle.write(payload)
        jpeg_file = Gio.File.new_for_path(path)
        pdb_proc = Gimp.get_pdb().lookup_procedure("file-jpeg-load")
        if pdb_proc is None:
            raise RuntimeError("file-jpeg-load is not available.")
        pdb_config = pdb_proc.create_config()
        pdb_config.set_property("run-mode", Gimp.RunMode.NONINTERACTIVE)
        pdb_config.set_property("file", jpeg_file)
        result = pdb_proc.run(pdb_config)
        if result.index(0) != Gimp.PDBStatusType.SUCCESS:
            raise RuntimeError("Could not load DNG JPEG thumbnail.")
        return result.index(1)
    finally:
        if os.path.exists(path):
            os.remove(path)


def _scale_to_fit(image, size):
    width = image.get_width()
    height = image.get_height()
    longest = max(width, height)
    if longest <= 0 or longest <= size:
        return image
    scale = float(size) / float(longest)
    new_w = max(1, int(round(width * scale)))
    new_h = max(1, int(round(height * scale)))
    image.scale(new_w, new_h)
    return image


def _run_decoder(src, thumb_size=0):
    if not os.path.isfile(_RUNTIME_PYTHON):
        raise RuntimeError(
            "Bundled CPython runtime is missing. Run scripts/vendor-deps.ps1, then reinstall the plug-in."
        )
    if not os.path.isfile(_DECODER):
        raise RuntimeError("decode_dng.py is missing from the plug-in folder.")

    fd, dest = tempfile.mkstemp(suffix=".dngbin")
    os.close(fd)
    cmd = [
        _RUNTIME_PYTHON,
        _DECODER,
        "--input",
        src,
        "--output",
        dest,
    ]
    if thumb_size:
        cmd.extend(["--thumb", str(int(thumb_size))])

    flags = 0
    if sys.platform == "win32":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            creationflags=flags,
        )
        if completed.returncode != 0:
            err = (completed.stderr or completed.stdout or "").strip()
            raise RuntimeError(err or "DNG decoder failed.")
        with open(dest, "rb") as handle:
            blob = handle.read()
    finally:
        if os.path.exists(dest):
            os.remove(dest)

    header_size = struct.calcsize("<8s7I")
    if len(blob) < header_size:
        raise RuntimeError("DNG decoder returned an empty payload.")
    magic, version, width, height, full_w, full_h, bps, kind = struct.unpack_from(
        "<8s7I", blob
    )
    if magic != MAGIC or version != 1:
        raise RuntimeError("DNG decoder returned an unknown payload format.")
    return {
        "width": width,
        "height": height,
        "full_w": full_w,
        "full_h": full_h,
        "bps": bps,
        "kind": kind,
        "payload": blob[header_size:],
    }


def _image_from_decoded(decoded, layer_name):
    if decoded["kind"] == KIND_JPEG:
        return _load_jpeg_bytes(decoded["payload"])
    if decoded["kind"] != KIND_RGB:
        raise RuntimeError("DNG decoder returned an unsupported image kind.")
    return _image_from_pixels(
        decoded["width"],
        decoded["height"],
        decoded["bps"],
        decoded["payload"],
        layer_name,
    )


def load_dng(procedure, run_mode, file, metadata, flags, config, data):
    path = file.peek_path()
    Gimp.progress_init(_("Loading DNG"))
    try:
        Gimp.progress_update(0.2)
        decoded = _run_decoder(path)
        Gimp.progress_update(0.8)
        image = _image_from_decoded(decoded, os.path.basename(path))
        Gimp.progress_update(1.0)
    except Exception as exc:
        Gimp.progress_end()
        return _fail(procedure, exc)

    Gimp.progress_end()
    return Gimp.ValueArray.new_from_values([
        GObject.Value(Gimp.PDBStatusType, Gimp.PDBStatusType.SUCCESS),
        GObject.Value(Gimp.Image, image),
    ]), flags


def load_dng_thumb(procedure, file, thumb_size, config, data):
    path = file.peek_path()
    try:
        decoded = _run_decoder(path, thumb_size=thumb_size)
        image = _image_from_decoded(decoded, "DNG thumbnail")
        image = _scale_to_fit(image, thumb_size)
    except Exception as exc:
        return _fail(procedure, exc)

    return Gimp.ValueArray.new_from_values([
        GObject.Value(Gimp.PDBStatusType, Gimp.PDBStatusType.SUCCESS),
        GObject.Value(Gimp.Image, image),
        GObject.Value(GObject.TYPE_INT, decoded["full_w"]),
        GObject.Value(GObject.TYPE_INT, decoded["full_h"]),
        GObject.Value(Gimp.ImageType, Gimp.ImageType.RGB_IMAGE),
        GObject.Value(GObject.TYPE_INT, 1),
    ])


class FileDng(Gimp.PlugIn):
    def do_set_i18n(self, procname):
        return False

    def do_query_procedures(self):
        return ["file-dng-load-thumb", "file-dng-load"]

    def do_create_procedure(self, name):
        if name == "file-dng-load":
            procedure = Gimp.LoadProcedure.new(
                self, name, Gimp.PDBProcType.PLUGIN, load_dng, None
            )
            procedure.set_menu_label(_("Digital Negative"))
            procedure.set_documentation(
                _("Load an Adobe DNG (.dng) file"),
                _("Load an Adobe DNG (.dng) file using LibRaw"),
                name,
            )
            procedure.set_mime_types("image/x-adobe-dng")
            procedure.set_extensions("dng")
            # Do not set_handles_raw: GIMP would send every DNG through the
            # Raw Image Importer (file-darktable here), which fails on Windows
            # with "(NULL) plug-in could not open the image".
            procedure.set_priority(-100)
            procedure.set_thumbnail_loader("file-dng-load-thumb")
        else:
            procedure = Gimp.ThumbnailProcedure.new(
                self, name, Gimp.PDBProcType.PLUGIN, load_dng_thumb, None
            )
            procedure.set_documentation(
                _("Load a thumbnail from an Adobe DNG (.dng) file"),
                _("Load a thumbnail from an Adobe DNG (.dng) file"),
                name,
            )
        procedure.set_attribution("gimp-file-dng", "gimp-file-dng", "2026")
        return procedure


Gimp.main(FileDng.__gtype__, sys.argv)
