#!/usr/bin/env python3
"""esptool wrapper that survives non-UTF8 USB IOKit names on macOS.

esptool's bundled pyserial calls IORegistryEntryGetName which raises
UnicodeDecodeError when a USB device has invalid UTF-8 in its IOKit name
(seen on Apple Silicon with FTDI clones, USB-C hubs, KB monitors, etc.).
We monkey-patch the helper to decode with errors='replace' so port
enumeration doesn't crash on the offending device.

The Makefile invokes this with the matching esptool's bundled python so
we share its module path (esptool, click, rich_click, ...).

Usage:  esptool-utf8-safe.py <esptool-arg> [<esptool-arg> ...]
"""
import ctypes
import sys

import serial.tools.list_ports_osx as _lpo


_orig = _lpo.IORegistryEntryGetName


def _safe(dev):
    try:
        return _orig(dev)
    except UnicodeDecodeError:
        buf = ctypes.create_string_buffer(512)
        _lpo.iokit.IORegistryEntryGetName(dev, ctypes.byref(buf))
        return buf.value.decode("utf-8", errors="replace")


_lpo.IORegistryEntryGetName = _safe

import esptool  # noqa: E402  imported after the monkey-patch is in place

sys.argv = ["esptool"] + sys.argv[1:]
esptool._main()
