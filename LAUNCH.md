# Website v1.2 relaunch preparation

**Staging record.** The sequence below documents the launch checks; the release manifest records the final package facts. This branch is based on the website at `6114924` (including the previous V1 launch runbook). No live setting, page, checkout, licence, artifact or price was changed.

## Historical production and preview

- The current public website still promotes Free v1.0.0 and has four buttons each for Pro ($5 introductory, $15 regular) and Pro Video ($30). On 10 December 2026 UK, both checkout URLs resolved to hosted carts, the legacy GitHub Free release asset and separate HD World index responded, and the public Lemon Squeezy store listed Pro Video. No payment was attempted, and Pro delivery contents and prior customer entitlements were not accessed.
- This preview never links to a Player package or live checkout. The future commercial build can link only to the exact verified Free v1.2 GitHub asset and the approved existing Pro checkout. The historic Free v1.0 ZIP/checksum remain in place for old links, but are not offered as v1.2.
- Pro Video is **Coming Soon** with no date, checkout or public installer link. Existing owners get purchase recovery and installation help. This does not disable saved checkout links or change the separate HD add-on host.
- Prices, licence text, existing customer entitlements and paid/HD downloads were not changed. V1 images and Quick Start are marked as earlier material. Only add v1.2 screenshots or named preset examples from verified actual RC builds. Use mathematical inspiration, not claims of a proof.

## Release sequence (each live step needs Sam’s approval)

1. Obtain the final Free and Pro ZIPs from the **same verified develop/v1.2 commit**. Record exact versions/builds, catalogues, sizes, checksums, minimum macOS and architectures. Verify Developer ID signatures, notarisation, Gatekeeper, advertised features and applicable packaged documentation. Update any online legal/notices/Quick Start material from the approved package if different; do not pass the V1 archive off as v1.2.
2. Withdraw only new Pro Video purchases. [Lemon Squeezy documents](https://docs.lemonsqueezy.com/help/products/variants) that turning off purchasable variants blocks new checkout while preserving past owners’ access. Disable, do not delete, the applicable variant(s); hide the storefront listing as well if needed. Hiding a listing alone is not a purchase block. With approval, verify in a clean browser that any saved Pro Video checkout and storefront path cannot be used to buy. Separately verify an authorised prior receipt or My Orders still provides the intended file, without accessing another customer’s order or making an unauthorised purchase. If the single-variant setup cannot be disabled safely or owner access cannot be demonstrated, stop.
3. With approval, publish the exact Free ZIP on the official GitHub Release and verify the served checksum. Separately approve updating the Pro checkout’s file delivery and verifying an authorised receipt yields the exact v1.2 ZIP. Keep the approved Pro price at checkout and on the website in sync. Preserve any prior package or provide approved legacy access; [deleting files can remove existing buyers’ downloads](https://docs.lemonsqueezy.com/help/online-store/my-orders). Do not spend money without explicit approval.
4. Fill the manifest only from this evidence, generate and check the commercial site locally, then obtain approval to deploy. After deployment, verify both intended routes, Pro Video withdrawal and the existing-owner path before separately approving publication of the artwork.

The HD add-on site is not the Pro Video application. If access to those separate hosted files needs restricting, arrange and verify an owner-only route first; don't break existing downloads to hide a storefront link.

## Local checks

```sh
python3 tools/test_release_v12.py
python3 tools/check-site.py                         # preview: two expected pending warnings
python3 tools/release_v12.py --commercial --write  # refuses incomplete or invalid evidence
python3 tools/check-site.py --stage commercial     # rejects stale links and any Pro Video checkout
```

In `tools/release-v12.json`, each edition requires `version` (1.2.x), `build`, `filename`, `bytes`, `sha256`, `preset_count`, full `source_commit` (40-char hash), `macos_minimum`, `architectures` (e.g. `["arm64","x86_64"]` only if verified) and `developer_id_notarized_gatekeeper_verified`. Free also requires official GitHub asset `url` and `published_download_sha256`; Pro requires approved `checkout_url` and `fulfilled_download_sha256`. Both observed checksums must match the corresponding release package. Set top-level verification flags only with independent evidence; store no receipts, signed order URLs or customer details in Git.
