"""Render and verify release-gated static sections of index.html. No network I/O."""
import argparse
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "tools" / "release-v12.json"
PRO_CHECKOUT = "https://cyanescent.lemonsqueezy.com/checkout/buy/1d36466c-93bf-4019-ba51-ee53cd6b783d"
WITHDRAWN_CHECKOUT = "https://cyanescent.lemonsqueezy.com/checkout/buy/e1ccdd99-cb67-4d79-9869-3b983bb1122e"
PUBLIC_HD_INSTALLERS = "https://132.145.31.40.sslip.io/downloads/cyanescent/"
FREE_RELEASE_BASE = "https://github.com/Cyanescent-dev/Cyanescent-dev.github.io/releases/download/"
APPROVALS = (
    "features_match_rc",
    "documentation_matches_rc",
    "pro_video_new_checkout_blocked",
)


def read_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def version_label(edition):
    return escape(f"{edition['version']} (build {edition['build']})")


def validate(data):
    errors = []
    if data.get("schema") != 1:
        errors.append("release-v12.json has an unknown schema")
    for key in APPROVALS:
        if data.get(key) is not True:
            errors.append(f"unverified: {key}")
    if data.get("pro_video_existing_download_preserved") is not True and data.get("pro_video_test_order_only") is not True:
        errors.append("unverified: preserve existing Pro Video downloads or confirm test-only orders")
    editions = []
    for kind, observed_key in (("free", "published_download_sha256"), ("pro", "fulfilled_download_sha256")):
        d = data.get(kind)
        if not isinstance(d, dict):
            errors.append(f"required: {kind} verified v1.2 artifact manifest")
            continue
        editions.append(d)
        version, build = d.get("version"), d.get("build")
        if not isinstance(version, str) or not re.fullmatch(r"1\.2\.[0-9]+", version):
            errors.append(f"{kind}: exact v1.2.x version required")
        if type(build) is not int or build <= 0:
            errors.append(f"{kind}: positive exact build number required")
        filename = d.get("filename")
        if not (
            isinstance(filename, str)
            and re.fullmatch(rf"Cyanescent-Player-{kind}-{re.escape(str(version))}-build-{re.escape(str(build))}-[A-Za-z0-9._-]+\.zip", filename)
            and re.search(r"(candidate|submission|debug|test)", filename, re.I) is None
        ):
            errors.append(f"{kind}: final release ZIP filename must match edition, v1.2.x version and build")
        if type(d.get("bytes")) is not int or d["bytes"] <= 0:
            errors.append(f"{kind}: positive verified byte size required")
        if type(d.get("preset_count")) is not int or d["preset_count"] <= 0:
            errors.append(f"{kind}: positive verified catalogue count required")
        sha = d.get("sha256")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            errors.append(f"{kind}: verified artifact SHA-256 required")
        elif d.get(observed_key) != sha:
            errors.append(f"{kind}: {observed_key} must match release ZIP")
        commit = d.get("source_commit")
        if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
            errors.append(f"{kind}: full verified source commit required")
        min_os = d.get("macos_minimum")
        if not isinstance(min_os, str) or not re.fullmatch(r"\d{2}(?:\.\d{1,2}){0,2}", min_os):
            errors.append(f"{kind}: verified minimum macOS as a version number required")
        architectures = d.get("architectures")
        if not isinstance(architectures, list) or sorted(str(item) for item in architectures) not in (
            ["arm64"], ["x86_64"], ["arm64", "x86_64"]
        ):
            errors.append(f"{kind}: app architectures must be verified")
        if d.get("developer_id_notarized_gatekeeper_verified") is not True:
            errors.append(f"{kind}: Developer ID signing, notarisation and Gatekeeper still unverified")
        if kind == "free":
            prefix = re.escape(FREE_RELEASE_BASE)
            pattern = rf"{prefix}cyanescent-player-free-v{re.escape(str(version))}/{re.escape(str(filename))}"
            url = d.get("url")
            if not isinstance(url, str) or not re.fullmatch(pattern, url):
                errors.append("free: URL must point to that exact v1.2 asset in the official GitHub release")
        elif d.get("checkout_url") != PRO_CHECKOUT:
            errors.append("pro: only the existing approved hosted checkout is permitted")
    if len(editions) == 2:
        free, pro = editions
        if (free.get("version"), free.get("source_commit")) != (pro.get("version"), pro.get("source_commit")):
            errors.append("free/pro: both builds must share the v1.2 version and audited source commit")
        if type(free.get("preset_count")) is int and type(pro.get("preset_count")) is int and pro["preset_count"] <= free["preset_count"]:
            errors.append("pro: expanded collection claim requires a larger verified catalogue than Free")
    return errors


def requirements(edition):
    labels = {"arm64": "Apple Silicon", "x86_64": "Intel"}
    return f"macOS {escape(edition['macos_minimum'])} or later · {' and '.join(labels[item] for item in sorted(edition['architectures']))}"


def package_details(edition):
    return (
        '<dl class="release-facts">'
        f'<dt>Version</dt><dd>{version_label(edition)}</dd>'
        f'<dt>Requires</dt><dd>{requirements(edition)}</dd>'
        f'<dt>File</dt><dd class="release-filename"><code>{escape(edition["filename"])}</code></dd>'
        f'<dt>Size</dt><dd>{edition["bytes"]:,} bytes</dd>'
        f'<dt>SHA-256</dt><dd class="hash">{escape(edition["sha256"])}</dd></dl>'
    )


def fragments(data, commercial):
    if not commercial:
        return {
            "hero_release": "v1.2 release preview",
            "release_intro": "Free and Pro v1.2 are being prepared. This preview does not provide downloads or checkout.",
            "free_count": "A curated collection of music-responsive presets",
            "pro_count": "An expanded collection of music-responsive presets",
            "free_table": "Curated collection",
            "pro_table": "Expanded collection",
            "free_panel": '<p class="fine" data-launch-pending="free">The v1.2 download will appear after the release package is verified.</p>',
            "pro_panel": '<p id="pro-checkout" class="fine" data-launch-pending="pro">Checkout will open once delivery of the verified v1.2 build is confirmed.</p>',
            "mac_requirements": "Requirements will be listed with each verified v1.2 download.",
            "free_availability": "See download section",
            "pro_availability": "See purchase section",
        }
    errors = validate(data)
    if errors:
        raise ValueError("\n".join(errors))
    free, pro = data["free"], data["pro"]
    return {
        "hero_release": "v1.2",
        "release_intro": "Free and Pro v1.2 are available for macOS. Developer ID signed and notarised by Apple.",
        "free_count": f'{free["preset_count"]:,} curated music-responsive presets',
        "pro_count": f'{pro["preset_count"]:,} music-responsive presets',
        "free_table": f'{free["preset_count"]:,} curated',
        "pro_table": f'{pro["preset_count"]:,}',
        "free_panel": package_details(free) + f'<a class="btn btn-primary" id="free-download" href="{escape(free["url"], quote=True)}" download type="application/zip">Download Free for macOS</a>',
        "pro_panel": package_details(pro) + f'<a class="btn btn-pro" id="pro-checkout" href="{PRO_CHECKOUT}" data-checkout="pro">Get Pro — $15</a><p class="fine">Download Pro from Lemon Squeezy after purchase. Your receipt includes the link.</p>',
        "mac_requirements": f"Free: {requirements(free)}. Pro: {requirements(pro)}.",
        "free_availability": "Available as v1.2",
        "pro_availability": "Available as v1.2",
    }


def render(page, data, commercial):
    for key, value in fragments(data, commercial).items():
        start, end = f"<!-- v12:{key} -->", f"<!-- /v12:{key} -->"
        if page.count(start) != 1 or page.count(end) != 1:
            raise ValueError(f"index.html must contain exactly one pair of {key} release markers")
        page = re.sub(re.escape(start) + ".*?" + re.escape(end), lambda _: start + value + end, page, flags=re.S)
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commercial", action="store_true", help="requires exact RC metadata and positive delivery/withdrawal evidence")
    parser.add_argument("--write", action="store_true", help="write generated sections to index.html, locally only")
    args = parser.parse_args()
    index = ROOT / "index.html"
    current = index.read_text(encoding="utf-8")
    try:
        edited = render(current, read_manifest(), args.commercial)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Release gate blocked:\n{error}\n")
    if args.write:
        index.write_text(edited, encoding="utf-8")
    elif edited != current:
        parser.exit(1, "index.html is stale; rerun with --write for the intended stage.\n")
    print("Commercial sections verified." if args.commercial else "Safe, non-commercial preview sections verified.")


if __name__ == "__main__":
    main()
