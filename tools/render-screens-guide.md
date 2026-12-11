# render_screens.sh

Saves every screen IONOK draws as a PNG in `docs/screens/`, using the firmware's own drawing code on the Mac,
so each image is exactly what the FM-1 shows.

```sh
sh tools/render_screens.sh
```

It takes about a minute, most of it compiling. Run it again after any change to the screen
(`firmware/src/m2k_ui.c`, `m2k_gfx.c`, fonts, icons).

## What it does

1. Makes `.venv` with Pillow if there is none, and the generated headers in `firmware/gen/` if they are missing.
2. Builds the host renderer (`host/m2k_host.c` → `build/host/m2k_host`) and `tools/screens/names.c`, which prints
   the machine and page names in the order the sweep visits them.
3. `m2k_host --text-sweep` with `M2K_SWEEP_DIR` set: every machine on track 1 × every page and sub-page
   (590 frames). It also checks every text on screen and fails if any two touch or one is cut.
4. `m2k_host build/screens/tour`: the scripted tour (boot, HOME, GRID, PERFORM, menus, CPU warnings...), 78 named
   frames. It also renders the factory patterns to WAV in the same folder; those are a side effect.
5. `tools/screens/to_png.py` turns the PBMs into 480×480 PNGs, keeps each identical screen once, and writes the index.

## Output

| Path | What |
|---|---|
| `docs/screens/tour/<shot>.png` | The tour's named screens |
| `docs/screens/machines/<MACHINE>/<NN>-<PAGE>-<label>-<sub>.png` | Each machine's pages. `NN` is page and sub-page number; a screen identical to an earlier machine's is kept only there (its caption lists the others) |
| `docs/screens/common/` | Pages identical on every machine. Empty today: every page names the track's machine |
| `docs/screens/index.json` | Every screen: file, group, page, label, caption |
| `docs/screens/README.md` | The same list as links |

Intermediate PBMs, the WAVs and `names.txt` stay in `build/screens/` (ignored by git).

## Notes

- Everything is LIGHT mode. DARK (GLO › SET › SCRN) is the exact bitwise negative of the same frame
  (`present()` in `firmware/src/m2k_ui.c`), so invert a PNG to see it dark.
- Four tour shots (`21_set_light` … `24_syn_dark`) are named for screens the tour no longer reaches since GLO's pages
  were reordered upstream. `TOUR_FIX` in `to_png.py` captions them by what they show. If the tour script in
  `host/m2k_host.c` changes, check those captions.
- The repo also has `tools/montage.py` (CLAUDE.md), which tiles the host's frames into one sheet for a quick look.
