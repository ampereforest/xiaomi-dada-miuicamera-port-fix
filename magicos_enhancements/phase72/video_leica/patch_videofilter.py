#!/usr/bin/env python3
"""Xiaomi 15 video filter: colour tables without a built-in name are read from /odm/etc/camera/videofilter/<number>.png.
Before, such a number gave an empty file name and a black picture, unless the "cloud film" flag was set (then /data/vendor/camera).
Both copies of the code are covered (plugin used by Video, node of the camera pipeline). Usage: patch_videofilter.py IN.so OUT.so"""
import struct
import sys
from pathlib import Path

NOP = 0xD503201F
FOLDER = b'/odm/etc/camera/videofilter/\0'
OLD_FOLDER = b'/data/vendor/camera/\0'
#                                        "cloud film" test, its instruction, two halves of the folder's address (= file offsets)
PLACES = {
    'com.mi.node.videofilter.so': (0x1068C, 0x340000C4, 0x108BC, 0x108C0),
    'com.xiaomi.plugin.videofilter.so': (0x5BD4, 0x340000C8, 0x5C1C, 0x5C20),
}


def adrp(register, at, target):
    pages = (target >> 12) - (at >> 12)
    return 0x90000000 | (pages & 3) << 29 | ((pages >> 2) & 0x7FFFF) << 5 | register


def add(register, target):
    return 0x91000000 | (target & 0xFFF) << 10 | register << 5 | register


def patches(name, library):
    test, instruction, page, offset = PLACES[name]
    new, old = library.index(FOLDER), library.index(OLD_FOLDER)
    return ((test, instruction, NOP),
            (page, adrp(4, page, old), adrp(4, page, new)),
            (offset, add(4, old), add(4, new)))


def patched(name, library):
    data = bytearray(library)
    for address, before, after in patches(name, library):
        found = struct.unpack_from('<I', data, address)[0]
        if found != before:
            raise ValueError(f'{name} {address:#x}: {found:#x}, expected {before:#x}')
        struct.pack_into('<I', data, address, after)
    return bytes(data)


def main():
    source, target = map(Path, sys.argv[1:])
    target.write_bytes(patched(source.name, source.read_bytes()))


if __name__ == '__main__':
    main()
