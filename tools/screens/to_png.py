"""Turns the host renderer's PBM screens into PNGs under docs/screens, with names and an index.

Usage: .venv/bin/python tools/screens/to_png.py BUILD OUT
  BUILD  build/screens: sweep/*.pbm (every machine's every page), tour/*.pbm (named screens), names.txt
  OUT    docs/screens

Writes:
  OUT/tour/<shot>.png                        the tour's named screens (HOME, menus, GRID, PERFORM, dark mode ...)
  OUT/common/<NN>-<PAGE>-<sub>.png           page screens that look the same whatever machine is on track 1
  OUT/machines/<MACHINE>/<NN>-<PAGE>-<sub>.png  page screens that differ by machine (each identical one kept once)
  OUT/index.json, OUT/README.md             every screen with its group and caption
All at 2x (480 x 480), black ink on white as the FM-1 shows it in LIGHT mode (dark mode shots are in tour/).
"""
import hashlib, json, os, re, shutil, sys
from collections import OrderedDict
from PIL import Image

build, out = sys.argv[1], sys.argv[2]
SCALE = 2
# tour shots whose names in host/m2k_host.c's script no longer match the screen (GLO's pages moved since): what they show
TOUR_FIX = {"21_set_light": "GLO > MIDI (named set light in the tour)",
            "22_set_dark": "GLO > MIDI, CHAN turned (named set dark in the tour)",
            "23_home_dark": "HOME on track 2 (named home dark in the tour)",
            "24_syn_dark": "SYN, DRM-HATS (named syn dark in the tour)"}
PAGES = ["HOME", "SYN", "AMP", "FILT", "FX", "LFO", "ARP", "GLO"]


def load(path):
    return Image.open(path).convert("1")


def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.convert("L").resize((img.width * SCALE, img.height * SCALE), Image.NEAREST).save(path, optimize=True)


def slug(s):
    return re.sub(r"[^A-Za-z0-9+]+", "-", s).strip("-")


machines, labels = {}, {}
for line in open(os.path.join(build, "names.txt")):
    kind, rest = line.split(" ", 1)
    if kind == "M":
        m, name = rest.rstrip("\n").split(" ", 1)
        machines[int(m)] = name
    else:
        m, pg, sub, label = rest.rstrip("\n").split(" ", 3)
        labels[(int(m), int(pg), int(sub))] = label

for d in ("tour", "common", "machines"):
    shutil.rmtree(os.path.join(out, d), ignore_errors=True)

# the sweep: group identical screens
groups = OrderedDict()            # hash -> [(m, pg, sub)]
images = {}
for (m, pg, sub) in sorted(labels):
    p = os.path.join(build, "sweep", f"m{m:02d}_p{pg}_{sub}.pbm")
    img = load(p)
    h = hashlib.sha1(img.tobytes()).hexdigest()
    groups.setdefault(h, []).append((m, pg, sub))
    images.setdefault(h, img)

index = []
nm = len(machines)
for h, where in groups.items():
    m, pg, sub = where[0]
    label = labels[(m, pg, sub)]
    base = f"{pg}{sub}-{slug(PAGES[pg])}-{slug(label)}-{sub + 1}"
    on = sorted({machines[w[0]] for w in where})
    if len(on) == nm:
        rel = f"common/{base}.png"
        caption = f"{PAGES[pg]} page {sub + 1} ({label}), any machine"
        group = "common"
    else:
        rel = f"machines/{slug(machines[m])}/{base}.png"
        caption = f"{machines[m]}: {PAGES[pg]} page {sub + 1} ({label})"
        if len(on) > 1:
            caption += f"; same on {', '.join(x for x in on if x != machines[m])}"
        group = machines[m]
    if os.path.exists(os.path.join(out, rel)):              # two different screens, one name: number them
        k = 2
        while os.path.exists(os.path.join(out, rel.replace(".png", f"_{k}.png"))):
            k += 1
        rel = rel.replace(".png", f"_{k}.png")
    save(images[h], os.path.join(out, rel))
    index.append({"file": rel, "group": group, "page": PAGES[pg], "label": label, "sub": sub + 1, "caption": caption})

# the tour: every named shot
for f in sorted(os.listdir(os.path.join(build, "tour"))):
    if not f.endswith(".pbm"):
        continue
    name = f[:-4]
    rel = f"tour/{name}.png"
    save(load(os.path.join(build, "tour", f)), os.path.join(out, rel))
    index.append({"file": rel, "group": "tour", "page": "", "label": name,
                  "caption": TOUR_FIX.get(name) or re.sub(r"^\d+[a-z]?_", "", name).replace("_", " ")})

with open(os.path.join(out, "index.json"), "w") as fh:
    json.dump(index, fh, indent=1)

with open(os.path.join(out, "README.md"), "w") as fh:
    fh.write("# Every screen\n\nRendered by `tools/render_screens.sh` from the firmware's own drawing code "
             "(host build, `host/m2k_host.c`), 480 x 480. Regenerate after any UI change.\n\n"
             "All are LIGHT mode. DARK (GLO > SET > SCRN) is the exact negative: every pixel inverted (`present()` in "
             "m2k_ui.c). Tour names come from the tour script in host/m2k_host.c; four no longer match their screen "
             "and are captioned by what they show.\n\n")
    order = ["tour", "common"] + [machines[m] for m in sorted(machines)]
    for g in order:
        rows = [e for e in index if e["group"] == g]
        if not rows:
            continue
        title = {"tour": "Tour (named screens)", "common": "Pages the same on every machine"}.get(g, g)
        fh.write(f"## {title}\n\n")
        for e in rows:
            fh.write(f"- [{e['caption']}]({e['file']})\n")
        fh.write("\n")

counts = {}
for e in index:
    counts[e["group"] if e["group"] in ("tour", "common") else "machines"] = counts.get(
        e["group"] if e["group"] in ("tour", "common") else "machines", 0) + 1
print(f"{len(index)} screens ({counts}) from {sum(len(w) for w in groups.values())} sweep frames -> {out}")
