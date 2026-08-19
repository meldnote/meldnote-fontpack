#!/usr/bin/env python3
# PACK MAINTENANCE (asset prep, NOT a Meldnote build step). Generates the real-weight static faces the
# upstream variable files can't give us cleanly: real Bold/BoldItalic for the variable-only curated fonts
# (Java's synthetic bold is too light on serifs), plus a clean-named Newsreader R/I/B/BI (the variable
# default registers as the useless family "Newsreader 16pt").
#
# WHY a script and not the consumer's build: there is no pure-Java variable-font instancer; instancing is
# fontTools/HarfBuzz territory and an ASSET-PREP step (like exporting a PNG). The output lands in ../fonts/
# and is COMMITTED — Meldnote consumes tagged releases of this repo and never runs this.
# Requires: pip install --break-system-packages fonttools.
#
#   python3 tools/fetch-upstream-fonts.py   # fetch the variable sources into fonts/ first
#   python3 tools/make-bold-statics.py
#
# The key correctness bits: after instancing wght=700 we must (a) set RIBBI name records (IDs 1/2/4/6/16/17)
# to "<Family>" + "Bold"/"Bold Italic" so Java groups them under the family, and (b) set head.macStyle +
# OS/2.fsSelection bold/italic bits + usWeightClass so new Font(family, BOLD) actually resolves to this face
# (not synthetic). Verified by 2026-05-25-verify-bold-statics (Font(fam,BOLD).getFontName()).

import os
import urllib.request
from fontTools import ttLib
from fontTools.varLib.instancer import instantiateVariableFont

# Sources NOT fetched by fetch-upstream-fonts.py (which deliberately skips Newsreader — its variable default
# registers as the junk family "Newsreader 16pt"). We fetch them here, instance clean statics, then delete them.
SOURCE_URLS = {
    "Newsreader.ttf":
        "https://github.com/google/fonts/raw/main/ofl/newsreader/Newsreader%5Bopsz,wght%5D.ttf",
    "Newsreader-Italic.ttf":
        "https://github.com/google/fonts/raw/main/ofl/newsreader/Newsreader-Italic%5Bopsz,wght%5D.ttf",
}

# Read the variable sources from, and write the generated statics back into, this repo's fonts/ dir.
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts")
OUT = SRC

# (upright_file, italic_file_or_None, family, also_make_regular_italic)
JOBS = [
    ("Inter.ttf",           "Inter-Italic.ttf",           "Inter",             False),
    ("Geist.ttf",           "Geist-Italic.ttf",           "Geist",             False),
    ("IBMPlexSans.ttf",     "IBMPlexSans-Italic.ttf",     "IBM Plex Sans",     False),
    ("PlusJakartaSans.ttf", "PlusJakartaSans-Italic.ttf", "Plus Jakarta Sans", False),
    ("Literata.ttf",        "Literata-Italic.ttf",        "Literata",          False),
    ("SourceSerif4.ttf",    "SourceSerif4-Italic.ttf",    "Source Serif 4",    False),
    ("Lora.ttf",            "Lora-Italic.ttf",            "Lora",              False),
    ("GeistMono.ttf",       "GeistMono-Italic.ttf",       "Geist Mono",        False),
    ("CascadiaCode.ttf",    "CascadiaCode-Italic.ttf",    "Cascadia Code",     False),
    ("FiraCode.ttf",        None,                         "Fira Code",         False),  # no italic source
    ("Newsreader.ttf",      "Newsreader-Italic.ttf",      "Newsreader",        True),   # clean R/I too
]

WIN = (3, 1, 0x409)  # platformID, platEncID, langID — the record Java reads
MAC = (1, 0, 0)


def _set_names(font, family, style):
    full = f"{family} {style}"
    ps = f"{family.replace(' ', '')}-{style.replace(' ', '')}"
    name = font["name"]
    for (pid, eid, lid) in (WIN, MAC):
        name.setName(family, 1, pid, eid, lid)
        name.setName(style, 2, pid, eid, lid)
        name.setName(full, 4, pid, eid, lid)
        name.setName(ps, 6, pid, eid, lid)
        name.setName(family, 16, pid, eid, lid)  # typographic family
        name.setName(style, 17, pid, eid, lid)   # typographic subfamily


def _set_style_bits(font, wght, bold, italic):
    head = font["head"]
    mac = head.macStyle & ~0x03
    if bold:
        mac |= 0x01
    if italic:
        mac |= 0x02
    head.macStyle = mac
    os2 = font["OS/2"]
    fs = os2.fsSelection & ~(0x01 | 0x20 | 0x40)  # clear ITALIC|BOLD|REGULAR
    if bold:
        fs |= 0x20
    if italic:
        fs |= 0x01
    if not bold and not italic:
        fs |= 0x40
    os2.fsSelection = fs
    os2.usWeightClass = wght


def _ensure_source(name):
    # Most variable sources are already in fonts/ (fetch-upstream-fonts.py put them there). Newsreader isn't — fetch it.
    path = os.path.join(SRC, name)
    if not os.path.exists(path) and name in SOURCE_URLS:
        print(f"  fetching source {name}")
        urllib.request.urlretrieve(SOURCE_URLS[name], path)


def make(src_file, wght, family, style, bold, italic, out_name):
    font = ttLib.TTFont(os.path.join(SRC, src_file))
    axes = {"wght": wght}
    # Pin opsz/wdth to their fvar defaults so the result is FULLY static (no leftover axes).
    if "fvar" in font:
        for a in font["fvar"].axes:
            if a.axisTag in ("opsz", "wdth"):
                axes[a.axisTag] = a.defaultValue
    instantiateVariableFont(font, axes, inplace=True, updateFontNames=False)
    _set_names(font, family, style)
    _set_style_bits(font, wght, bold, italic)
    font.save(os.path.join(OUT, out_name))
    print(f"  wrote {out_name:34s} ({family} / {style}, wght={wght})")


def main():
    os.makedirs(OUT, exist_ok=True)
    for upright, italic, family, also_reg in JOBS:
        slug = family.replace(" ", "")
        print(f"{family}:")
        _ensure_source(upright)
        if italic:
            _ensure_source(italic)
        make(upright, 700, family, "Bold", True, False, f"{slug}-Bold.ttf")
        if italic:
            make(italic, 700, family, "Bold Italic", True, True, f"{slug}-BoldItalic.ttf")
        # Newsreader: the variable default registers as the junk family "Newsreader 16pt" — emit clean
        # Regular/Italic too, then DELETE the variable sources so only the clean statics remain in the jar.
        if also_reg:
            make(upright, 400, family, "Regular", False, False, f"{slug}-Regular.ttf")
            if italic:
                make(italic, 400, family, "Italic", False, True, f"{slug}-Italic.ttf")
            os.remove(os.path.join(OUT, upright))
            if italic:
                os.remove(os.path.join(OUT, italic))
            print(f"  removed variable sources {upright}, {italic} (superseded by clean statics)")
    # Refresh the manifest FontRegistry reads (fetch-upstream-fonts.py also writes it, but we ran AFTER it).
    ttf = sorted(n for n in os.listdir(OUT) if n.endswith(".ttf"))
    with open(os.path.join(OUT, "index.txt"), "w") as fh:
        fh.write("\n".join(ttf) + "\n")
    print(f"\nDone -> {OUT}  ({len(ttf)} ttf in index.txt)")


if __name__ == "__main__":
    main()
