"""Offline regression test for the v1.2 generation and commerce safety gate."""
import copy
import unittest

from release_v12 import FREE_RELEASE_BASE, PRO_CHECKOUT, WITHDRAWN_CHECKOUT, ROOT, read_manifest, render, validate


def synthetic():
    # Deliberately fictitious artifact metadata for tests only; never write to the live manifest.
    data = copy.deepcopy(read_manifest())
    data["pro_video_test_order_only"] = False
    for key in ("features_match_rc", "documentation_matches_rc", "pro_video_new_checkout_blocked", "pro_video_existing_download_preserved"):
        data[key] = True
    for kind, count, key, mark in (("free", 18, "published_download_sha256", "a"),
                                   ("pro", 75, "fulfilled_download_sha256", "b")):
        d = data[kind] = {
            "version": "1.2.0", "build": 10, "preset_count": count, "bytes": 12345,
            "sha256": mark * 64, key: mark * 64, "source_commit": "c" * 40,
            "macos_minimum": "12.0", "architectures": ["arm64", "x86_64"],
            "developer_id_notarized_gatekeeper_verified": True,
            "filename": f"Cyanescent-Player-{kind}-1.2.0-build-10-synthetic-fixture.zip",
        }
        if kind == "free":
            d["url"] = FREE_RELEASE_BASE + "cyanescent-player-free-v1.2.0/" + d["filename"]
        else:
            d["checkout_url"] = PRO_CHECKOUT
    return data


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (ROOT / "index.html").read_text(encoding="utf-8")

    def test_preview_is_fail_closed_even_with_complete_manifest(self):
        self.assertNotIn(PRO_CHECKOUT, render(self.page, synthetic(), False))
        self.assertNotIn(FREE_RELEASE_BASE + "cyanescent-player-free-", render(self.page, synthetic(), False))
        self.assertNotIn(WITHDRAWN_CHECKOUT, render(self.page, synthetic(), False))

    def test_generated_commercial_sections_use_only_expected_endpoints(self):
        data = synthetic()
        self.assertEqual(validate(data), [])
        page = render(self.page, data, True)
        self.assertEqual(page.count(PRO_CHECKOUT), 1)
        self.assertEqual(page.count(data["free"]["url"]), 1)
        self.assertNotIn(WITHDRAWN_CHECKOUT, page)
        self.assertNotIn("data-launch-pending", page)
        self.assertIn("18 curated music-responsive presets", page)
        self.assertIn("75 music-responsive presets", page)
        self.assertEqual(render(page, data, True), page)
        self.assertEqual(render(page, data, False), render(self.page, data, False))

    def test_wrong_release_or_unverified_distribution_is_blocked(self):
        changes = (
            ("free", "version", "1.0.0"), ("free", "url", "https://example.com/incorrect.zip"),
            ("free", "filename", "Cyanescent-Player-free-1.0.0-build-2-legacy.zip"),
            ("pro", "fulfilled_download_sha256", "d" * 64), ("pro", "checkout_url", WITHDRAWN_CHECKOUT),
            ("pro", "source_commit", "b" * 40), ("pro", "developer_id_notarized_gatekeeper_verified", False),
            (None, "pro_video_new_checkout_blocked", False), (None, "pro_video_existing_download_preserved", False),
        )
        for section, key, value in changes:
            with self.subTest(section=section, key=key):
                data = synthetic()
                (data[section] if section else data)[key] = value
                with self.assertRaises(ValueError):
                    render(self.page, data, True)

    def test_confirmed_test_order_only_can_clear_preservation_gate(self):
        data = synthetic()
        data["pro_video_existing_download_preserved"] = False
        data["pro_video_test_order_only"] = True
        self.assertEqual(validate(data), [])
        data["pro_video_new_checkout_blocked"] = False
        with self.assertRaises(ValueError):
            render(self.page, data, True)

    def test_missing_slot_is_blocked(self):
        with self.assertRaises(ValueError):
            render(self.page.replace("<!-- /v12:pro_panel -->", ""), synthetic(), True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
