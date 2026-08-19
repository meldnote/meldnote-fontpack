# meldnote-fontpack

The bundled-font pack for [Meldnote](https://github.com/stolsvik/meldnote): the curated typefaces baked
into the app so its font roles and themes (UI sans / prose serif / code mono / color emoji) resolve **by
family name on every OS**, independent of what the host system has installed.

```
fonts/
├── index.txt        ← manifest: one .ttf filename per line (Meldnote's FontRegistry reads this)
├── *.ttf            ← the curated faces (66) — upstream files + locally-instanced statics, all committed
└── licenses/        ← per-family SIL OFL + Noto/JetBrains licenses
tools/
├── fetch-upstream-fonts.py   ← pack maintenance: fetch the curated upstream files, rewrite index.txt
└── make-bold-statics.py      ← pack maintenance: instance real Bold/BoldItalic statics (needs fontTools)
```

## How Meldnote consumes it

Meldnote's `gui/build.gradle` (`fetchFontpack` task) downloads a **tagged release tarball** of this repo
into `~/.cache/meldnote-build/fontpack-<tag>/` and declares its `fonts/` as a resources source dir — the
files land in the app jar under `/fonts/`, and `FontRegistry` registers every face listed in
`/fonts/index.txt` at startup. Tags are treated as immutable: the cache never re-fetches a tag.

**Changing the font set** = edit here → commit → new tag → push → bump the `fontpackTag` string in
Meldnote's `gui/build.gradle`.

## Why these faces (the empirical story)

- **Regular / Italic**: shipped as the real variable files — Java's synthetic italic is a crude
  slant-shear, so the true italic file must be present; registering it links it as the family's italic so
  `new Font(family, ITALIC)` resolves real cursive glyphs.
- **Bold / BoldItalic**: instanced to real static faces by `tools/make-bold-statics.py` — Java's
  synthetic bold is noticeably too light, especially on serifs. The script also sets the RIBBI name
  records + `head.macStyle`/`OS/2.fsSelection` bits so `new Font(family, BOLD)` actually resolves to the
  static instead of synthesizing.
- **Light**: authored statics (Lato Light, IBM Plex \*, JetBrains Mono Light) — light cannot be
  synthesized at all.
- **Newsreader**: never taken from the upstream variable file directly — its default instance registers
  as the junk family "Newsreader 16pt"; the generator emits clean-named R/I/B/BI statics instead.
- **Color emoji**: `Noto Color Emoji` (CBDT bitmap) — the JetBrains Runtime ships no emoji font, and
  Meldnote pins this exact family name in its HTML emoji routing, so the same family must exist on
  Windows/macOS/Linux alike.

## Maintaining the pack

```bash
python3 tools/fetch-upstream-fonts.py   # fetch/refresh the curated upstream files (skips present ones)
python3 tools/make-bold-statics.py      # regenerate the static instances (pip install fonttools)
# review, commit, tag, push — then bump fontpackTag in Meldnote's gui/build.gradle
```

Both tools rewrite `fonts/index.txt` from the resulting `.ttf` listing — it is always committed in sync
with the files.

## Licenses

Every face is redistributable: SIL Open Font License (most families), Apache/OFL (Noto Color Emoji),
OFL (JetBrains Mono). The verbatim license texts ship in `fonts/licenses/` and travel into the app jar
with the fonts.
