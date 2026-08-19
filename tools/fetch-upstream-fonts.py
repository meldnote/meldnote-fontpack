#!/usr/bin/env python3
# PACK MAINTENANCE (not a Meldnote build step): fetches the curated upstream font files into ../fonts/ and
# rewrites ../fonts/index.txt from the resulting .ttf listing. Skips files already present, so it is safe to
# re-run; delete a file to force a re-fetch.
#
# The full pack = this script's downloads PLUS the generated statics from make-bold-statics.py (real
# Bold/BoldItalic instances + clean-named Newsreader — run it AFTER this one; it also rewrites index.txt).
# Both outputs are COMMITTED — Meldnote consumes tagged releases of this repo and never runs these tools.

import os
import urllib.request

GF = "https://github.com/google/fonts/raw/main/ofl"
JB = "https://github.com/JetBrains/JetBrainsMono/raw/master/fonts/ttf"

DOWNLOADS = {
    # Color emoji (CBDT bitmap) — the JBR ships NO emoji font; Meldnote pins the family name
    # "Noto Color Emoji" in its HTML routing, so the same family must resolve on EVERY OS.
    "NotoColorEmoji.ttf":           "https://github.com/googlefonts/noto-emoji/raw/main/fonts/NotoColorEmoji.ttf",

    # ----- UI / sans : variable upright + italic (real Regular + real Italic) -----
    "Inter.ttf":                    f"{GF}/inter/Inter%5Bopsz,wght%5D.ttf",
    "Inter-Italic.ttf":             f"{GF}/inter/Inter-Italic%5Bopsz,wght%5D.ttf",
    "Geist.ttf":                    f"{GF}/geist/Geist%5Bwght%5D.ttf",
    "Geist-Italic.ttf":             f"{GF}/geist/Geist-Italic%5Bwght%5D.ttf",
    "IBMPlexSans.ttf":              f"{GF}/ibmplexsans/IBMPlexSans%5Bwdth,wght%5D.ttf",
    "IBMPlexSans-Italic.ttf":       f"{GF}/ibmplexsans/IBMPlexSans-Italic%5Bwdth,wght%5D.ttf",
    "PlusJakartaSans.ttf":          f"{GF}/plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf",
    "PlusJakartaSans-Italic.ttf":   f"{GF}/plusjakartasans/PlusJakartaSans-Italic%5Bwght%5D.ttf",

    # ----- Prose / serif : variable upright + italic -----
    # (Newsreader is NOT fetched here: its variable default registers as the junk family
    # "Newsreader 16pt" — make-bold-statics.py self-fetches it and emits clean-named R/I/B/BI statics.)
    "Literata.ttf":                 f"{GF}/literata/Literata%5Bopsz,wght%5D.ttf",
    "Literata-Italic.ttf":          f"{GF}/literata/Literata-Italic%5Bopsz,wght%5D.ttf",
    "SourceSerif4.ttf":             f"{GF}/sourceserif4/SourceSerif4%5Bopsz,wght%5D.ttf",
    "SourceSerif4-Italic.ttf":      f"{GF}/sourceserif4/SourceSerif4-Italic%5Bopsz,wght%5D.ttf",
    "Lora.ttf":                     f"{GF}/lora/Lora%5Bwght%5D.ttf",
    "Lora-Italic.ttf":              f"{GF}/lora/Lora-Italic%5Bwght%5D.ttf",

    # ----- Mono / code : variable upright + italic (Fira Code ships no italic) -----
    "GeistMono.ttf":                f"{GF}/geistmono/GeistMono%5Bwght%5D.ttf",
    "GeistMono-Italic.ttf":         f"{GF}/geistmono/GeistMono-Italic%5Bwght%5D.ttf",
    "FiraCode.ttf":                 f"{GF}/firacode/FiraCode%5Bwght%5D.ttf",
    "CascadiaCode.ttf":             f"{GF}/cascadiacode/CascadiaCode%5Bwght%5D.ttf",
    "CascadiaCode-Italic.ttf":      f"{GF}/cascadiacode/CascadiaCode-Italic%5Bwght%5D.ttf",

    # ----- Authored STATIC faces (real Light + crisp weights). Lato/Plex are static-only on GF. -----
    "Lato-Light.ttf":               f"{GF}/lato/Lato-Light.ttf",
    "Lato-LightItalic.ttf":         f"{GF}/lato/Lato-LightItalic.ttf",
    "Lato-Regular.ttf":             f"{GF}/lato/Lato-Regular.ttf",
    "Lato-Italic.ttf":              f"{GF}/lato/Lato-Italic.ttf",
    "Lato-Bold.ttf":                f"{GF}/lato/Lato-Bold.ttf",
    "Lato-BoldItalic.ttf":          f"{GF}/lato/Lato-BoldItalic.ttf",
    "IBMPlexSerif-Light.ttf":       f"{GF}/ibmplexserif/IBMPlexSerif-Light.ttf",
    "IBMPlexSerif-LightItalic.ttf": f"{GF}/ibmplexserif/IBMPlexSerif-LightItalic.ttf",
    "IBMPlexSerif-Regular.ttf":     f"{GF}/ibmplexserif/IBMPlexSerif-Regular.ttf",
    "IBMPlexSerif-Italic.ttf":      f"{GF}/ibmplexserif/IBMPlexSerif-Italic.ttf",
    "IBMPlexSerif-Bold.ttf":        f"{GF}/ibmplexserif/IBMPlexSerif-Bold.ttf",
    "IBMPlexSerif-BoldItalic.ttf":  f"{GF}/ibmplexserif/IBMPlexSerif-BoldItalic.ttf",
    "IBMPlexMono-Light.ttf":        f"{GF}/ibmplexmono/IBMPlexMono-Light.ttf",
    "IBMPlexMono-LightItalic.ttf":  f"{GF}/ibmplexmono/IBMPlexMono-LightItalic.ttf",
    "IBMPlexMono-Regular.ttf":      f"{GF}/ibmplexmono/IBMPlexMono-Regular.ttf",
    "IBMPlexMono-Italic.ttf":       f"{GF}/ibmplexmono/IBMPlexMono-Italic.ttf",
    "IBMPlexMono-Bold.ttf":         f"{GF}/ibmplexmono/IBMPlexMono-Bold.ttf",
    "IBMPlexMono-BoldItalic.ttf":   f"{GF}/ibmplexmono/IBMPlexMono-BoldItalic.ttf",
    # JetBrains Mono from the JB repo (GF has only the variable) — gives a real Light.
    "JetBrainsMono-Light.ttf":        f"{JB}/JetBrainsMono-Light.ttf",
    "JetBrainsMono-LightItalic.ttf":  f"{JB}/JetBrainsMono-LightItalic.ttf",
    "JetBrainsMono-Regular.ttf":      f"{JB}/JetBrainsMono-Regular.ttf",
    "JetBrainsMono-Italic.ttf":       f"{JB}/JetBrainsMono-Italic.ttf",
    "JetBrainsMono-Bold.ttf":         f"{JB}/JetBrainsMono-Bold.ttf",
    "JetBrainsMono-BoldItalic.ttf":   f"{JB}/JetBrainsMono-BoldItalic.ttf",

    # ----- Licenses (OFL per family + Noto + JB) -----
    "licenses/OFL-Inter.txt":              f"{GF}/inter/OFL.txt",
    "licenses/OFL-Geist.txt":              f"{GF}/geist/OFL.txt",
    "licenses/OFL-IBMPlexSans.txt":        f"{GF}/ibmplexsans/OFL.txt",
    "licenses/OFL-PlusJakartaSans.txt":    f"{GF}/plusjakartasans/OFL.txt",
    "licenses/OFL-Literata.txt":           f"{GF}/literata/OFL.txt",
    "licenses/OFL-Newsreader.txt":         f"{GF}/newsreader/OFL.txt",
    "licenses/OFL-SourceSerif4.txt":       f"{GF}/sourceserif4/OFL.txt",
    "licenses/OFL-Lora.txt":               f"{GF}/lora/OFL.txt",
    "licenses/OFL-GeistMono.txt":          f"{GF}/geistmono/OFL.txt",
    "licenses/OFL-FiraCode.txt":           f"{GF}/firacode/OFL.txt",
    "licenses/OFL-CascadiaCode.txt":       f"{GF}/cascadiacode/OFL.txt",
    "licenses/OFL-Lato.txt":               f"{GF}/lato/OFL.txt",
    "licenses/OFL-IBMPlexSerif.txt":       f"{GF}/ibmplexserif/OFL.txt",
    "licenses/OFL-IBMPlexMono.txt":        f"{GF}/ibmplexmono/OFL.txt",
    "licenses/OFL-JetBrainsMono.txt":      "https://github.com/JetBrains/JetBrainsMono/raw/master/OFL.txt",
    "licenses/LICENSE-NotoColorEmoji.txt": "https://github.com/googlefonts/noto-emoji/raw/main/LICENSE",
}

FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts")


def main():
    fetched = skipped = 0
    for name, url in DOWNLOADS.items():
        target = os.path.join(FONTS_DIR, name)
        if os.path.exists(target) and os.path.getsize(target) > 0:
            skipped += 1
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        print(f"Fetching {name} ...")
        urllib.request.urlretrieve(url, target)
        fetched += 1
    # Rewrite the manifest FontRegistry reads — single source of truth for "what is bundled".
    ttfs = sorted(f for f in os.listdir(FONTS_DIR) if f.endswith(".ttf"))
    with open(os.path.join(FONTS_DIR, "index.txt"), "w") as fh:
        fh.write("\n".join(ttfs) + ("\n" if ttfs else ""))
    print(f"Done: {fetched} fetched, {skipped} already present; index.txt lists {len(ttfs)} ttf.")


if __name__ == "__main__":
    main()
