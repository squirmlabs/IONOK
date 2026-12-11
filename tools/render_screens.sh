#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Every screen IONOK draws, as PNGs in docs/screens (see tools/render-screens-guide.md).
#   sh tools/render_screens.sh
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
B=build/screens
mkdir -p build/host "$B"
rm -rf "$B/sweep" "$B/tour"
mkdir -p "$B/sweep" "$B/tour"

[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -c "import PIL" 2>/dev/null || .venv/bin/pip -q install pillow
[ -f firmware/gen/m2k_tables.h ] || .venv/bin/python tools/gen_tables.py
[ -f firmware/gen/m2k_fonts.h ] || .venv/bin/python tools/gen_font.py
[ -f firmware/gen/m2k_icons.h ] || .venv/bin/python tools/gen_icons.py

echo "building the host renderer (about 30 s)"
cc -O2 -Wall -Wno-unused-function -Ifirmware/src -Ifirmware/gen -o build/host/m2k_host host/m2k_host.c -lm
cc -O1 -w -Ifirmware/src -Ifirmware/gen -o build/host/names tools/screens/names.c -lm

echo "every machine's every page"
M2K_SWEEP_DIR="$B/sweep" build/host/m2k_host --text-sweep
echo "the tour's named screens"
build/host/m2k_host "$B/tour" > "$B/tour.log"
tail -1 "$B/tour.log"
build/host/names > "$B/names.txt"

.venv/bin/python tools/screens/to_png.py "$B" docs/screens
