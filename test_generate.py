import copy
import json
import unittest
from pathlib import Path
from generate import beta_channel, build_entry, choose_entry, select_release, validate_sources
from refresh_icons import valid_png_icon

ROOT = Path(__file__).resolve().parent

class CatalogueTests(unittest.TestCase):
    def test_patchdl_stable_only(self):
        source = next(s for s in self.sources if s["id"] == "patchdl")
        self.assertEqual(source["update_policy"], "auto")
        asset = dict(self.release["assets"][0], name="patchdl_0.3.20.elf",
                     browser_download_url="https://github.com/knutwurst/ps5-patchdl/releases/download/v0.3.20/patchdl_0.3.20.elf")
        release = dict(self.release, tag_name="v0.3.20", assets=[asset])
        self.assertEqual(build_entry(source, release)["icon_key"], "patchdl")
        for change in (dict(prerelease=True), dict(assets=[dict(asset, name="other.elf")]),
                       dict(tag_name="v0.3.21-beta"), dict(assets=[dict(asset, digest=None)])):
            with self.assertRaises(ValueError):
                build_entry(source, dict(release, **change))

    def test_debrid_service_only(self):
        source = next(s for s in self.sources if s["id"] == "debrid-manager")
        asset = dict(self.release["assets"][0], name="debrid-manager.elf",
                     browser_download_url="https://github.com/JohninNL1/Debrid-Manager/releases/download/v2.5.2/debrid-manager.elf")
        app = dict(asset, name="PPSA83626.zip")
        release = dict(self.release, tag_name="v2.5.2", assets=[app, asset])
        self.assertEqual(build_entry(source, release)["filename"], asset["name"])
        for change in (dict(prerelease=True), dict(assets=[app]), dict(tag_name="v2.6.0-beta")):
            with self.assertRaises(ValueError):
                build_entry(source, dict(release, **change))

    def test_prosperodrop_stable_ps5_only(self):
        source = next(s for s in self.sources if s["id"] == "prosperodrop")
        name = "ProsperoDrop-PS5-v2.2.6.elf"
        asset = dict(self.release["assets"][0], name=name,
                     browser_download_url=f"https://github.com/G8Faelz/ProsperoDrop/releases/download/v2.2.6/{name}")
        good = dict(self.release, tag_name="v2.2.6", assets=[asset])
        self.assertEqual(build_entry(source, good)["filename"], name)
        for change in (dict(prerelease=True), dict(tag_name="v2.2.7-beta.1"),
                       dict(assets=[dict(asset, name=name.replace("PS5", "PS4"))])):
            with self.assertRaises(ValueError):
                build_entry(source, dict(good, **change))

    def test_openleonida_channel(self):
        from generate import version
        source = next(s for s in self.sources if s["id"] == "openleonida")
        self.assertEqual(version(source, "v0.6.2-menu"), (0, 6, 2))
        for tag in ("v0.6.3", "v0.6.3-beta-menu"):
            with self.assertRaises(ValueError):
                version(source, tag)

    def test_stable_firmware_selection(self):
        source = next(s for s in self.sources if s["id"] == "ftpsrv")
        asset = dict(self.release["assets"][0], name="ftpsrv-ps5.elf",
                     browser_download_url="https://github.com/" + source["repo"] + "/releases/download/v1.07/ftpsrv-ps5.elf")
        good = dict(self.release, assets=[asset], body="Supported firmware: 14.00, 14.10")
        for change in [dict(body="Requires firmware 14.11"), dict(body="Supported FW: 14.11"),
                       dict(body="Supported FW: 14.10\nBroken on 14.10"),
                       dict(tag_name="v2-test1"), dict(prerelease=True), dict(name="Beta")]:
            bad = dict(good, published_at="2027-01-01T00:00:00Z", **change)
            self.assertEqual(select_release(source, [bad, good]), good)
        with self.assertRaises(ValueError):
            choose_entry(source, good, dict(build_entry(source, good), version="v2.0"))

    def setUp(self):
        self.sources = json.loads((ROOT / "sources.json").read_text())
        self.seed = json.loads((ROOT / "payloads.json").read_text())["payloads"]
        self.echo = next(s for s in self.sources if s["id"] == "kstuff-ng-14xx")
        self.old = self.echo
        self.release = {
            "tag_name": "v1.07", "draft": False, "prerelease": False,
            "published_at": "2026-12-28T00:00:00Z", "body": "Supports 14.10",
            "assets": [
                {"name": "kstuff.elf", "size": 100, "state": "uploaded",
                 "digest": "sha256:" + "a" * 64, "browser_download_url": "https://github.com/EchoStretch/kstuff-ng/releases/download/v1.07/kstuff.elf"},
                {"name": "kstuff-14xx.elf", "size": 100, "state": "uploaded",
                 "digest": "sha256:" + "b" * 64, "browser_download_url": "https://github.com/EchoStretch/kstuff-ng/releases/download/v1.07/kstuff-14xx.elf"},
            ],
        }

    def test_seed_matches_source_config(self):
        validate_sources(self.sources)
        self.assertTrue({p["id"] for p in self.seed} <= {s["id"] for s in self.sources})
        for item in self.seed:
            self.assertRegex(item["checksum"], r"^[0-9a-f]{64}$")
            self.assertTrue(item["filename"].endswith(".elf"))

    def test_correct_firmware_asset(self):
        entry = build_entry(self.echo, self.release)
        self.assertEqual(entry["filename"], "kstuff-14xx.elf")
        self.assertEqual(entry["id"], self.old["id"])

    def test_optional_firmware_notes(self):
        for body in (None, "", "Fix for 14.10", "Fixed crash in settings", "Supported FW: 14.xx"):
            build_entry(self.echo, dict(self.release, body=body))
        for body in ("14.10 unsupported", "FW 14.11+", "Minimum firmware: 14.42", "Supported FW: 1.00-13.60"):
            with self.assertRaises(ValueError):
                build_entry(self.echo, dict(self.release, body=body))

    def test_missing_digest_rejected(self):
        self.release["assets"][1]["digest"] = None
        with self.assertRaises(ValueError):
            build_entry(self.echo, self.release)

    def test_prerelease_rejected(self):
        self.release["prerelease"] = True
        with self.assertRaises(ValueError):
            build_entry(self.echo, self.release)

    def test_preview_channel_is_opt_in_and_manual(self):
        self.release["tag_name"] = "v1.07beta1"
        self.release["prerelease"] = True
        with self.assertRaises(ValueError):
            build_entry(self.echo, self.release)
        source = dict(self.echo, update_policy="manual", allow_preview=True)
        self.assertEqual(build_entry(source, self.release)["version"], "v1.07beta1")
        with self.assertRaises(ValueError):
            validate_sources([dict(source, update_policy="auto")])

    def test_stable_channels(self):
        from generate import version
        for source in self.sources:
            if source.get("pinned_tag"):
                continue
            self.assertEqual(source["update_policy"], "auto")
            self.assertFalse(source.get("allow_preview"))
        self.assertEqual(version({"id": "kstuff-ng-p2k"}, "v1.06-p2k.1"), (1, 6, 1))
        self.assertEqual(version({"id": "elnino-autoloader"}, "elnino-v1.0.7"), (1, 0, 7))

    def test_only_shadowmount_can_accept_beta(self):
        sources = json.loads(Path(__file__).with_name("sources.json").read_text())
        validate_sources(sources)
        self.assertEqual([s["id"] for s in sources if beta_channel(s)], ["shadowmountplus"])
        for source in sources:
            if beta_channel(source):
                continue
            with self.subTest(source=source["id"]):
                with self.assertRaises(ValueError):
                    validate_sources([dict(source, allow_beta=True)])
                with self.assertRaisesRegex(ValueError, "channel"):
                    build_entry(source, {"tag_name": "v1.9beta2", "prerelease": True})

    def test_shadow_transition(self):
        source = next(s for s in self.sources if s["id"] == "shadowmountplus")
        asset = dict(self.release["assets"][0], name="shadowmountplus.elf",
                     browser_download_url="https://github.com/" + source["repo"] + "/releases/download/1.17/shadowmountplus.elf")
        release = dict(self.release, assets=[asset], tag_name="1.17", body="Supported FW: 1.00-14.42")
        self.assertEqual(choose_entry(source, release, {"version": "1.17beta13b", "last_update": "2026-12-01"})["version"], "20261228.000000-1.17")
        beta = dict(release, tag_name="1.7beta14a", prerelease=True, name="ShadowMountPlus 1.7beta14a")
        prior = dict(build_entry(source, dict(beta, tag_name="1.17beta13b")))
        updated = choose_entry(source, beta, prior)
        self.assertEqual(updated["version"], "20261228.000000-1.7beta14a")
        self.assertEqual(choose_entry(source, beta, updated), updated)
        with self.assertRaisesRegex(ValueError, "downgrade"):
            choose_entry(source, dict(beta, tag_name="1.17beta13b"), updated)
        with self.assertRaises(ValueError):
            validate_sources([dict(self.echo, allow_beta=True)])
        for change in [dict(tag_name="1.18alpha1"), dict(prerelease=True), dict(name="nightly"), dict(body="Supported FW: 14.11-14.42")]:
            with self.assertRaises(ValueError):
                build_entry(source, dict(release, **change))

    def test_dump_forge_ps5_only(self):
        source = next(s for s in self.sources if s["id"] == "ps5-dump-forge")
        asset = dict(self.release["assets"][0], name="ps5-dump-forge-1.2.3-ps5.elf",
                     browser_download_url="https://github.com/quer3q/ps5-dump-forge/releases/download/v1.2.3/ps5-dump-forge-1.2.3-ps5.elf")
        release = dict(self.release, tag_name="v1.2.3", assets=[asset, dict(asset, name="desktop.exe")])
        self.assertEqual(build_entry(source, release)["icon_key"], source["id"])
        with self.assertRaises(ValueError):
            build_entry(source, dict(release, prerelease=True))

    def test_on_demand_releases(self):
        for key, filename in [("ps5cleanup", "ps5cleanup_v1.9.elf"), ("rdr2-ps5-port", "rdr2-ps5-port.elf")]:
            source = next(s for s in self.sources if s["id"] == key)
            asset = dict(self.release["assets"][0], name=filename,
                         browser_download_url=f"https://github.com/{source['repo']}/releases/download/v1.9/{filename}")
            archive = dict(asset, name="launcher.zip")
            release = dict(self.release, tag_name="v1.9", assets=[asset, archive])
            self.assertEqual(build_entry(source, release)["filename"], filename)
            for change in [dict(prerelease=True), dict(assets=[archive]), dict(tag_name="v1.9beta1")]:
                with self.assertRaises(ValueError):
                    build_entry(source, dict(release, **change))

    def test_icon_catalogue(self):
        icons = json.loads((ROOT / "icons.json").read_text())["icons"]
        self.assertEqual(set(icons), {item["id"] for item in self.sources})
        for entry in self.seed:
            self.assertEqual(entry["icon_key"], entry["id"])
            self.assertLessEqual(len(icons[entry["id"]].encode()), 12288)
        from refresh_icons import valid_cleanup_icon
        self.assertTrue(valid_cleanup_icon(icons["ps5cleanup"]) or valid_png_icon(icons["ps5cleanup"]))
        self.assertTrue(valid_png_icon(icons["vicetuner"]))
        self.assertFalse(valid_png_icon("data:image/png;base64,broken"))
        self.assertFalse(valid_png_icon("https://example.org/icon.png"))

    def test_preview_pin_cannot_jump_to_newer_test(self):
        source = dict(self.echo, update_policy="manual", allow_preview=True, pinned_tag="v1.07-test1")
        self.release["tag_name"] = "v1.07-test2"
        self.release["prerelease"] = True
        with self.assertRaises(ValueError):
            build_entry(source, self.release)

    def test_preview_skips_zip_only_release(self):
        source = dict(self.echo, update_policy="manual", allow_preview=True)
        self.release["tag_name"] = "v1.07beta1"
        self.release["prerelease"] = True
        newer = copy.deepcopy(self.release)
        newer["published_at"] = "2026-12-29T00:00:00Z"
        newer["assets"] = [{"name": "payload.zip", "size": 100, "state": "uploaded"}]
        self.assertEqual(select_release(source, [newer, self.release])["tag_name"], "v1.07beta1")

    def test_same_version_changed_digest_rejected(self):
        old = build_entry(self.echo, self.release)
        self.release["assets"][1]["digest"] = "sha256:" + "c" * 64
        with self.assertRaises(ValueError):
            choose_entry(self.echo, self.release, old)

    def test_unexpected_download_origin_rejected(self):
        self.release["assets"][1]["browser_download_url"] = "https://example.org/kstuff-14xx.elf"
        with self.assertRaises(ValueError):
            build_entry(self.echo, self.release)

if __name__ == "__main__":
    unittest.main()
