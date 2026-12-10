# Cyanescent — Website

The official website for **Cyanescent Player** and **Psy-Roller**. GitHub Pages serves static HTML/CSS/JS from the root of `main`. The v1.2 preparation branch stays local; its preview does not enable Player downloads or checkout.

## Project Structure

```
Cyanescent Website/
├── index.html              ← Cyanescent Player relaunch landing page
├── v1.css / v1.js          ← Styles and progressive-enhancement scripts for the V1 pages
├── support.html, privacy.html
├── docs/                   ← Quick Start, EULA, notices, HD World guide (generated)
│   └── _source/            ← Approved release Markdown (byte-identical, checksummed)
├── assets/v1/              ← Optimised V1 renderer captures, Cosmic Eye, icons
├── psy-roller/             ← Psy-Roller page (uses style.css + script.js)
├── style.css / script.js   ← Original site styles; still used by psy-roller/
├── assets/img/, screenshots/ ← 0.9-era media, no longer linked from the V1 pages
├── tools/                  ← release_v12.py, checks, build-docs.py, image/capture helpers
└── LAUNCH.md               ← Exact publication steps
```

Before publishing, follow the evidence and approval sequence in [LAUNCH.md](LAUNCH.md). Run `python3 tools/check-site.py` for the local preview; commercial checks are deliberately blocked until verified release data is supplied.

## Local Preview

No build step is needed. Serve the directory with any local HTTP server:

```bash
# Python 3
cd "Cyanescent Website v1.2 Prep"
python3 -m http.server 8000 --bind 127.0.0.1

# Then open http://localhost:8000
```

Or use the VS Code Live Server extension, or any equivalent.

> **Note:** Opening `index.html` directly from the filesystem (`file://`) may block some features in certain browsers. A local server is recommended.
