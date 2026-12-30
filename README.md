# Amagami Ebikore+ Addendum (PS Vita, PCSG00291)

English translation of the Ebikore+-exclusive content that
Amagami Vita English Patcher v1.2.1 leaves in Japanese:

- heroine events: Kaoru, Sae, Ai, Rihoko, Haruka, Tsukasa
- mahjong scenarios `n0nka_kd*` and `n0ski_kd*`, all endings
- mahjong mode menus, stage list and opponent profiles (in `AMAGAMI.IMG`)

It is an add-on xdelta patch for the v1.2.1 `SCENARIO.CPK` and `AMAGAMI.IMG`. It works on a PS Vita with rePatch
and on Vita3K. Players download the release zip and follow `INSTRUCTIONS.txt`.

## Layout

| Path | Contents |
|---|---|
| `text/scenario/<script>.en` | translation of scripts in `SCENARIO.CPK` |
| `text/amagami_img/<script>.en` | translation of scripts in `AMAGAMI.IMG` |
| `tools/build.py` | builds `SCENARIO.CPK` and the release zip |
| `tools/SCENARIO.csv` | CPK file IDs (the game needs the original IDs) |
| `patcher/` | release template: scripts, xdelta3, instructions |
| `VERSION` | release version |

`.en` format: `d<index>\t<English>`. The index is the `<text index>` of the decoded SCF;
when several entries share an index, `d<index>@<n>` is the n-th of them.
`{...}` control codes are kept as they are; `#` lines are comments. The build converts
the text to full width.

## Building

Requirements:
- Python 3
- wine
- [YACpkTool](https://github.com/Brolijah/YACpkTool) (`YACPK`)
- `amg_codec_tool` from
  [amg-codec-tool-new](https://gitlab.com/amg-tools/amg-codec-tool-new), branch `C_tool-yxml`, built 32-bit (`AMG_CODEC`):

```sh
make release CC="gcc -m32" CFLAGS="-O2 -std=gnu99 -w -I." RELEASEFLAGS="-O2 -s -DNDEBUG" OBJECT_ASM=
```

Build:

```sh
AMG_CODEC=/path/amg_codec_tool YACPK=/path/YACpkTool.exe tools/build.py v1.2.1/SCENARIO.CPK v1.2.1/AMAGAMI.IMG
```

Output:
- `build/SCENARIO.CPK`, `build/AMAGAMI.IMG`
- `dist/Amagami Ebikore+ Addendum v<VERSION>.zip`

`tools/build.py <cpk> <img> --test-scene <script>` writes a test-only `build/test/AMAGAMI.IMG` in which
Mahjong > Story Mode > Prologue plays `<script>` (any SCF in `SCENARIO.CPK`, e.g. `n1ski_ev07A`).

`tools/build.py <cpk> <img> --dump` writes the Japanese text of every translated script to `ref/` (not committed).

Game files are never committed. Everything is built from the player's own copy.
