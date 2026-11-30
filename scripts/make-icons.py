#!/usr/bin/env python3
# Copyright (c) 2026 Michele Dipace <michele.dipace@kaffeine.net>
# SPDX-License-Identifier: GPL-3.0-or-later
"""Writes the Workbench icons of the archives:

    scripts/make-icons.py <directory> <drawer name>

<directory>/<drawer name>.info          the drawer of the archive
<directory>/<drawer name>/Install.info  runs Install through IconX
<directory>/<drawer name>/ReadMe.info   opens ReadMe in MultiView
<directory>/<drawer name>/Extras.info   the drawer with dtprobe
<directory>/<drawer name>/Devs/DataTypes/WebP.info
                                        the descriptor's own icon
and in Extras the drawer of sample pictures, a MultiView icon for each.

Classic icons, two bitplanes in the four Workbench colours (0 grey,
1 black, 2 white, 3 blue), drawn here: every Workbench from 2.0 on
shows them, and AmigaOS 4 and MorphOS too.

Every descriptor in DEVS:DataTypes has an icon of its own: a project
icon whose default tool is C:AddDataTypes, which adds the type when the
icon is double-clicked (so on the AmigaOS 4.1 CD and on Workbench 3.1).
WebP.info is that icon, and goes to DEVS:DataTypes with the descriptor.
The descriptors of MorphOS have none, so scripts/package-release.sh
leaves it out of the MorphOS archive.

Install is a Shell script, because Easy2Install on MorphOS starts it
with Execute: its icon is a project icon whose default tool is IconX,
and the script starts the Installer. The console of IconX opens only
if something is written to it, which happens only where there is no
Installer and the script does the copy itself.

Layout of a classic .info file:
  DiskObject (78 bytes, big-endian), DrawerData (56) for a drawer,
  Image (20) and its planes, default tool (LONG length with the NUL,
  then the text), tooltypes (LONG (n+1)*4, then each as a string).
"""
import os
import struct
import sys

W, H, DEPTH = 40, 32, 2


def canvas():
    return [[0] * W for _ in range(H)]


def rect(c, x0, y0, x1, y1, pen):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c[y][x] = pen


def frame(c, x0, y0, x1, y1, pen):
    for x in range(x0, x1 + 1):
        c[y0][x] = c[y1][x] = pen
    for y in range(y0, y1 + 1):
        c[y][x0] = c[y][x1] = pen


def install_art():
    """An arrow going down into an open box."""
    c = canvas()
    # the box: white, black outline, a blue band for its open top
    rect(c, 4, 18, 35, 30, 2)
    frame(c, 4, 18, 35, 30, 1)
    rect(c, 5, 19, 34, 20, 3)
    for x in range(4, 36):
        c[21][x] = 1
    # the arrow: blue, outlined in black
    for y in range(1, 13):
        for x in range(16, 24):
            c[y][x] = 3
        c[y][15] = c[y][24] = 1
    for x in range(15, 25):
        c[0][x] = 1
    for i in range(10):
        y = 12 + i
        for x in range(10 + i, 30 - i):
            c[y][x] = 3
        c[y][9 + i] = c[y][30 - i] = 1
    for x in range(9, 31):
        if c[12][x] != 3:
            c[12][x] = 1
    return c


def readme_art():
    """A page with lines of text and a folded corner."""
    c = canvas()
    x0, y0, x1, y1 = 7, 1, 32, 30
    rect(c, x0, y0, x1, y1, 2)
    frame(c, x0, y0, x1, y1, 1)
    # the folded corner, top right
    for i in range(7):
        for x in range(x1 - 6 + i, x1 + 1):
            c[y0 + i][x] = 0
        c[y0 + i][x1 - 6 + i] = 1
        c[y0 + 6][x1 - 6 + i] = 1
        c[y0 + i][x1 - 6] = 1
    for x in range(x1 - 6, x1 + 1):
        c[y0 + 6][x] = 1
    # lines of text
    for n, y in enumerate(range(10, 28, 3)):
        end = x1 - 4 if n % 3 != 2 else x1 - 11
        for x in range(x0 + 4, end):
            c[y][x] = 3
    for x in range(x0 + 4, x1 - 10):
        c[5][x] = 3
    return c


def drawer_art():
    """A drawer of a cabinet, with its handle."""
    c = canvas()
    rect(c, 2, 4, 37, 29, 2)
    frame(c, 2, 4, 37, 29, 1)
    rect(c, 3, 5, 36, 8, 3)
    for x in range(2, 38):
        c[9][x] = 1
    # the handle
    rect(c, 14, 15, 25, 18, 3)
    frame(c, 14, 15, 25, 18, 1)
    # a shadow along the bottom and the right
    for x in range(4, 39):
        c[30][x] = 1
    for y in range(6, 31):
        c[y][38] = 1
    return c


def picture_art():
    """A framed picture: a sun over two hills."""
    c = canvas()
    rect(c, 3, 3, 36, 28, 2)
    frame(c, 3, 3, 36, 28, 1)
    frame(c, 5, 5, 34, 26, 1)
    for y in range(6, 26):
        for x in range(6, 34):
            # two hills in blue, the sky left white
            if (x - 13) ** 2 + (y - 31) ** 2 < 120 or \
               (x - 27) ** 2 + (y - 33) ** 2 < 150:
                c[y][x] = 3
    # the sun, in black
    for y in range(8, 15):
        for x in range(24, 32):
            if (x - 27.5) ** 2 + (y - 11) ** 2 < 10:
                c[y][x] = 1
    return c


def planes(art):
    words = (W + 15) // 16
    out = bytearray()
    for plane in range(DEPTH):
        for row in art:
            bits = 0
            for x in range(words * 16):
                val = row[x] if x < W else 0
                bits = (bits << 1) | ((val >> plane) & 1)
            out += bits.to_bytes(words * 2, "big")
    return bytes(out)


def amiga_string(text):
    data = text.encode("latin-1") + b"\x00"
    return struct.pack(">I", len(data)) + data


WBDRAWER = 2
WBPROJECT = 4
NO_ICON_POSITION = -0x80000000


def drawer_data(left, top, width, height):
    """The window Workbench opens for the drawer (a NewWindow and the
    scroll offsets)."""
    nw = struct.pack(">hhhh", left, top, width, height)
    nw += struct.pack(">BB", 0, 1)                 # DetailPen, BlockPen
    nw += struct.pack(">I", 0)                     # IDCMPFlags
    nw += struct.pack(">I", 0x0000024F)            # Flags
    nw += struct.pack(">IIIII", 0, 0, 0, 0, 0)     # gadget .. bitmap
    nw += struct.pack(">hhHH", 90, 40, 0xFFFF, 0xFFFF)  # min, max size
    nw += struct.pack(">H", 1)                     # Type: WBENCHSCREEN
    return nw + struct.pack(">ii", 0, 0)           # CurrentX, CurrentY


def icon(art, kind, tool, tooltypes, stack, pos=None, window=None):
    image = struct.pack(">hhhhhIBBI", 0, 0, W, H, DEPTH, 1, 0x03, 0x00, 0)
    gadget = struct.pack(">IhhhhHHHIIIIIHI",
                         0,               # NextGadget
                         0, 0, W, H,      # LeftEdge, TopEdge, Width, Height
                         0x0004,          # Flags: GADGIMAGE, GADGHCOMP
                         0x0003,          # Activation: RELVERIFY, GADGIMMEDIATE
                         0x0001,          # GadgetType: BOOLGADGET
                         1,               # GadgetRender: an image follows
                         0, 0, 0, 0,      # SelectRender .. SpecialInfo
                         0,               # GadgetID
                         0)               # UserData
    x, y = pos if pos else (NO_ICON_POSITION, NO_ICON_POSITION)
    do = struct.pack(">HH", 0xE310, 1)
    do += gadget
    do += struct.pack(">BB", kind, 0)
    do += struct.pack(">II", 1 if tool else 0, 1 if tooltypes else 0)
    do += struct.pack(">ii", x, y)
    do += struct.pack(">II", 1 if kind == WBDRAWER else 0, 0)
    do += struct.pack(">I", stack)
    out = bytearray(do)
    if kind == WBDRAWER:
        out += drawer_data(*window)
    out += image + planes(art)
    if tool:
        out += amiga_string(tool)
    if tooltypes:
        out += struct.pack(">I", (len(tooltypes) + 1) * 4)
        for t in tooltypes:
            out += amiga_string(t)
    return bytes(out)


def main():
    if len(sys.argv) != 3:
        print("usage: make-icons.py <directory> <drawer name>", file=sys.stderr)
        return 1
    top, name = sys.argv[1], sys.argv[2]
    inside = os.path.join(top, name)
    if not os.path.isdir(inside):
        print("no drawer %s" % inside, file=sys.stderr)
        return 1
    files = {
        os.path.join(top, name + ".info"):
            icon(drawer_art(), WBDRAWER, "", [], 0,
                 window=(60, 40, 300, 110)),
        os.path.join(inside, "Install.info"):
            icon(install_art(), WBPROJECT, "C:IconX",
                 ["WINDOW=CON:20/40/580/140/webp.datatype/AUTO/WAIT/CLOSE"],
                 65536, pos=(16, 10)),
        os.path.join(inside, "ReadMe.info"):
            icon(readme_art(), WBPROJECT, "SYS:Utilities/MultiView", [],
                 16384, pos=(96, 10)),
        os.path.join(inside, "Extras.info"):
            icon(drawer_art(), WBDRAWER, "", [], 0, pos=(176, 10),
                 window=(80, 60, 300, 110)),
        os.path.join(inside, "Devs", "DataTypes", "WebP.info"):
            icon(picture_art(), WBPROJECT, "C:AddDataTypes", [], 8192),
    }
    # In Extras, the drawer of sample pictures; each picture opens in
    # MultiView once the datatype is installed. dtprobe is a Shell
    # command and has no icon.
    pictures = os.path.join(inside, "Extras", "pictures")
    if os.path.isdir(pictures):
        files[os.path.join(inside, "Extras", "pictures.info")] = \
            icon(drawer_art(), WBDRAWER, "", [], 0, pos=(16, 10),
                 window=(100, 60, 400, 250))
        names = sorted(n for n in os.listdir(pictures) if n.endswith(".webp"))
        for i, n in enumerate(names):
            files[os.path.join(pictures, n + ".info")] = \
                icon(picture_art(), WBPROJECT, "SYS:Utilities/MultiView", [],
                     16384, pos=(16 + (i % 2) * 180, 8 + (i // 2) * 52))
    for path, data in files.items():
        with open(path, "wb") as fh:
            fh.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
