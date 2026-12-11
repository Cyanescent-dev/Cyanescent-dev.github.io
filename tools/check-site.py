#!/usr/bin/env python3
"""Check the isolated Cyanescent website v1.2 preview or commercial release.

  python3 tools/check-site.py
  python3 tools/check-site.py --stage commercial

Public URLs are not contacted. The commercial gate validates the evidence
recorded in tools/release-v12.json against the exact static page output.
"""

import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urlparse

from release_v12 import PRO_CHECKOUT, PUBLIC_HD_INSTALLERS, WITHDRAWN_CHECKOUT, read_manifest, render, validate

ROOT = Path(__file__).resolve().parent.parent
def _arg(name):
    if name in sys.argv:
        i = sys.argv.index(name)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else ""
    return None

STAGE = _arg("--stage") or ("commercial" if "--launch" in sys.argv else "preview")
if STAGE not in ("preview", "commercial"):
    sys.exit(f"unknown stage {STAGE!r}")
LAUNCH = STAGE != "preview"

PAGES = sorted(
    p for p in ROOT.rglob("*.html")
    if not {".git", "_source", "_launch"} & set(p.parts)
)
MAX_IMAGE_BYTES = 400_000
FREE_ZIP = "downloads/Cyanescent-Player-free-1.0.0-build-2-d10b51c-macOS-universal-FINAL.zip"
FREE_SHA256 = "5802855cd26564598fccecd40ba6baf24c9766ac6c12eab9bcd2253caa954664"

errors, warnings = [], []


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.refs, self.pending, self.links = set(), [], [], []
        self.stack = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        for key in ("href", "src", "data-full", "poster"):
            if a.get(key):
                self.refs.append((tag, a[key]))
        for key in ("srcset",):
            if a.get(key):
                for part in a[key].split(","):
                    self.refs.append((tag, part.strip().split()[0]))
        if "data-launch-pending" in a:
            self.pending.append(a["data-launch-pending"])
        if tag == "a":
            self.links.append((a.get("href", ""), list(self.stack)))
        if tag in ("section", "article"):
            self.stack.append(a.get("id", ""))

    def handle_endtag(self, tag):
        if tag in ("section", "article") and self.stack:
            self.stack.pop()


parsed = {}
for path in PAGES:
    p = Page()
    p.feed(path.read_text(encoding="utf-8"))
    parsed[path] = p

# 1. Internal links, anchors and media
for path, p in parsed.items():
    rel = path.relative_to(ROOT)
    for tag, ref in p.refs:
        url = urlparse(ref)
        if url.scheme in ("http", "https", "mailto", "data"):
            continue
        target_ref, frag = urldefrag(ref)
        if target_ref == "":
            target = path
        else:
            target = (path.parent / target_ref).resolve()
            if target.is_dir():
                target = target / "index.html"
        if not target.exists():
            errors.append(f"{rel}: broken {tag} reference {ref}")
            continue
        if frag and target.suffix == ".html":
            if frag not in parsed.get(target, Page()).ids:
                errors.append(f"{rel}: missing anchor #{frag} in {target.relative_to(ROOT)}")
        if target.suffix.lower() in (".mp4", ".m4v", ".mov", ".webm"):
            size = target.stat().st_size
            if size > 100_000_000:
                errors.append(f"{rel}: {ref} is {size:,} bytes; GitHub rejects files over 100 MB")
        if target.suffix.lower() in (".jpg", ".jpeg", ".png", ".avif", ".webp", ".gif"):
            size = target.stat().st_size
            if size > MAX_IMAGE_BYTES:
                warnings.append(f"{rel}: {ref} is {size:,} bytes (> {MAX_IMAGE_BYTES:,})")

# 2. Retired downloads and development builds must not be linked
RETIRED = [
    r"v0\.9preview", r"V0\.9-Fungal-Edition", r"Cyanescent-Player-0\.9", r"Fungal-0\.9",
    r"/build/", r"job1[23]-", r"submission\.zip", r"candidate", r"localhost", r"127\.0\.0\.1",
]
for path in PAGES:
    if path.parts[-2] == "psy-roller":
        continue
    text = path.read_text(encoding="utf-8")
    for href in re.findall(r'href="([^"]+)"', text):
        for pattern in RETIRED:
            if re.search(pattern, href):
                errors.append(f"{path.relative_to(ROOT)}: retired or development link {href}")

# 3. No public Pro Video purchase/installer routes, including historical URLs.
for path, p in parsed.items():
    raw = path.read_text(encoding="utf-8")
    rel = path.relative_to(ROOT)
    if WITHDRAWN_CHECKOUT in raw or PUBLIC_HD_INSTALLERS in raw:
        errors.append(f"{rel}: withdrawn product purchase or public installer route")
    for href, _ in p.links:
        if re.search(r"(cyanescent.player.pro|pro-video|hd-world).*\\.(zip|dmg|pkg)(?:$|[?#])", href, re.I):
            errors.append(f"{rel}: direct link to a paid or HD World archive {href}")
        if urlparse(href).hostname == "cyanescent.lemonsqueezy.com" and href != PRO_CHECKOUT:
            errors.append(f"{rel}: unapproved hosted store or checkout link {href}")
        if re.search(r"cyanescent.player.free.*(?:v1\\.0|1\\.0\\.0)", href, re.I):
            errors.append(f"{rel}: obsolete Free v1.0 package offered publicly")

# 4. Misleading licensing language (approved EULA wording is exempt)
MISLEADING = [
    r"licen[cs]e key (is )?required", r"enter your (licen[cs]e|serial|key)", r"activate (your|the) (copy|licen)",
    r"\bopen[- ]source software\b(?! license)", r"subscribe now", r"per[- ]seat", r"lifetime updates",
    r"free forever", r"unlimited users",
]
for path in PAGES:
    if "docs" in path.parts or path.parts[-2] == "psy-roller":
        continue
    text = re.sub(r"<[^>]+>", " ", path.read_text(encoding="utf-8"))
    for pattern in MISLEADING:
        if re.search(pattern, text, re.I):
            errors.append(f"{path.relative_to(ROOT)}: wording matches /{pattern}/")

# 5. Landing facts and generated-release integrity.
raw_index = (ROOT / "index.html").read_text(encoding="utf-8")
index = re.sub(r"\\s+", " ", re.sub(r"<[^>]+>", " ", raw_index))
FACTS = [
    "Cyanescent Player Free v1.2", "Cyanescent Player Pro v1.2", "Coming Soon",
    "$15", "$30", "$0", "up to 1080p", "up to 4K",
    "Buy once.", "Create forever.", "Lemon Squeezy", "Adaptive Synesthesia Engine",
    "inspired by mathematics", "Milkrunner", "Psy-Roller",
]
for fact in FACTS:
    if fact.lower() not in index.lower():
        errors.append(f"index.html: expected fact missing: {fact!r}")
for wrong in ("Pro Video — $", "Launch price $5", "Pro — $5", "1.0.0 (build 2)",
              "77 core", "up to 83", "4K transition", "disprove", "proof of the Poincaré"):
    if wrong.lower() in index.lower():
        errors.append(f"index.html: stale or unsupported marketing text {wrong!r}")
manifest_ready = False
try:
    manifest = read_manifest()
    manifest_ready = not validate(manifest)
    if raw_index != render(raw_index, manifest, LAUNCH):
        errors.append("index.html: release sections are stale; regenerate with tools/release_v12.py --write for this stage")
except (OSError, ValueError) as exc:
    errors.append(f"release gate: {exc}")

# 5b. Rejected or obsolete imagery must not return, and companion downloads must stay
raw_index = (ROOT / "index.html").read_text(encoding="utf-8")
for rejected in ("higher-dimensional-jellyfish", "smuggler-run", "kleinian-coral-cathedral",
                 "assets/img/", "fungal-preset"):
    if rejected in raw_index:
        errors.append(f"index.html: rejected/obsolete image referenced: {rejected}")
for required in (
    "https://github.com/Cyanescent-dev/milkrunner/releases/download/milk-runner-visuals/Milk.Runner.Visualizer.zip",
    "https://github.com/Cyanescent-dev/Cyanescent-dev.github.io/releases/download/psy-roller-v1.0.1/Psy-Roller-1.0.1-VST3.zip",
    'href="psy-roller/"',
):
    if required not in raw_index:
        errors.append(f"index.html: companion product link missing: {required}")

# 5c. Release artifacts: only the verified Free ZIP may be hosted here
import hashlib
free = ROOT / FREE_ZIP
if not free.exists():
    errors.append(f"missing hosted Free download {FREE_ZIP}")
elif hashlib.sha256(free.read_bytes()).hexdigest() != FREE_SHA256:
    errors.append(f"{FREE_ZIP} does not match the verified SHA-256")
for f in ROOT.rglob("*"):
    if ".git" in f.parts or not f.is_file():
        continue
    name = f.name.lower()
    if re.search(r"(pro|pro-video|hd-world|submission).*\.(zip|dmg|pkg)$", name) or name.endswith(".dmg"):
        errors.append(f"paid or unreleased artifact present in the site: {f.relative_to(ROOT)}")
    if f.stat().st_size > 100_000_000:
        errors.append(f"{f.relative_to(ROOT)} exceeds GitHub's 100 MB file limit")

# 5d. Only those exact v1.2 endpoints are allowed in the commercial page.
payment_links, free_links = [], []
for path, p in parsed.items():
    for href, stack in p.links:
        if href == PRO_CHECKOUT:
            payment_links.append((path, href, stack))
        if "github.com" in href and "cyanescent-player-free" in href.lower():
            free_links.append((path, href, stack))
if LAUNCH and manifest_ready:
    home = ROOT / "index.html"
    expected = [(home, PRO_CHECKOUT, ["download", "buy-pro"])]
    if payment_links != expected or 'data-checkout="pro"' not in raw_index:
        errors.append("index.html: expected one approved live Pro checkout on its download card")
    if free_links != [(home, manifest["free"]["url"], ["download", ""])]:
        errors.append("index.html: expected one direct link to the verified v1.2 Free asset")
elif payment_links or free_links:
    errors.append("Preview or incomplete release contains enabled Player commerce links")

# 6. Launch-pending controls
for path, p in parsed.items():
    for name in p.pending:
        msg = f"{path.relative_to(ROOT)}: launch-pending control '{name}'"
        (errors if LAUNCH else warnings).append(msg)

# 7. Psy-Roller and its shared assets unchanged from main
try:
    diff = subprocess.run(
        ["git", "diff", "--stat", "main", "--", "psy-roller", "style.css", "script.js"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()
    if diff:
        errors.append("Psy-Roller page or its shared style.css/script.js differ from main:\n" + diff)
except (subprocess.CalledProcessError, FileNotFoundError) as exc:
    warnings.append(f"could not compare Psy-Roller with main: {exc}")

for w in warnings:
    print(f"warning: {w}")
for e in errors:
    print(f"ERROR: {e}")
print(f"\n{len(PAGES)} pages checked · {len(errors)} errors · {len(warnings)} warnings"
      f" · stage: {STAGE}")
sys.exit(1 if errors else 0)
