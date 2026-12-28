# PS5 PayloadHub

A small, curated PS5 Payload Manager catalogue targeting the PS5 14.10 workflow. This community catalogue is not affiliated with the upstream developers or Sony. It links to original release assets; no binaries are redistributed.

## Add to Payload Manager

Settings → Manage Sources → Add Source:

```
https://raw.githubusercontent.com/CurtisB123/PS5-PayloadHub/main/payloads.json
```

Install a payload through the catalogue once to associate it with a stable ID and source. Locally imported ELF files won't acquire a source automatically. Remove old duplicate autoload entries before choosing a replacement.

## Included payloads

| Payload | Upstream | Update policy |
|---|---|---|
| Kstuff NG - Pharaoh2k | [Pharaoh2k/kstuff-ng-p2k](https://github.com/Pharaoh2k/kstuff-ng-p2k) | Manual review |
| Kstuff NG - EchoStretch (14.xx) | [EchoStretch/kstuff-ng](https://github.com/EchoStretch/kstuff-ng) | Manual review |
| ps5debug-NG | [Pharaoh2k/ps5debug-NG](https://github.com/Pharaoh2k/ps5debug-NG) | Manual review |
| FTP Server | [ps5-payload-dev/ftpsrv](https://github.com/ps5-payload-dev/ftpsrv) | Allowlisted |
| Web Server | [ps5-payload-dev/websrv](https://github.com/ps5-payload-dev/websrv) | Allowlisted |
| Payload Updater | [Knutwurst/ps5-plmgr-autoupdate](https://github.com/Knutwurst/ps5-plmgr-autoupdate) | Allowlisted |
| Payload Manager | [itsPLK/ps5-payload-manager](https://github.com/itsPLK/ps5-payload-manager) | Manual review |
| nexHEN (PS5) | [ItsJokerZz/nexHEN](https://github.com/ItsJokerZz/nexHEN) | Manual review |
| ViceFX for GTA VI | [windystrife/ps5-vicefx](https://github.com/windystrife/ps5-vicefx) | Manual review |
| ViceTuner | [HSgod/ViceTuner](https://github.com/HSgod/ViceTuner) | Manual review |
| ElNino WebKit Autoloader (Installer) | [eymenhuda/elnino-autoloader](https://github.com/eymenhuda/elnino-autoloader) | Manual review |
| ShadowMountPlus (Preview) | [drakmor/ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus) | Manual review |
| Garlic SaveMgr | [earthonion/garlic-savemgr](https://github.com/earthonion/garlic-savemgr) | Manual review |
| ViceFX (14.10 Test 1) | [windystrife/ps5-vicefx](https://github.com/windystrife/ps5-vicefx/releases/tag/v1.1.3-test1) | Pinned; manual review |

Only load one kstuff implementation. EchoStretch's source uses the 14.xx ELF, not the 13.60-and-earlier ELF. Review firmware and game-version compatibility before every core/mod update. Catalog inclusion is not a guarantee of runtime compatibility. ViceFX release notes describe a known frame generation crash risk on 14.10. Do not combine overlapping game modifications.

ElNino is an installer, not a boot-list payload. Run it only when intentionally updating your WebKit autoloader. ShadowMountPlus explicitly opts in to beta releases with a matching standalone ELF; newer ZIP-only releases require upstream installation instructions. Neither is approved for automatic installation.

The ViceFX test1 entry is deliberately pinned to the build intended for 14.00/14.10, not newer test builds. Do not load both ViceFX variants. Garlic SaveMgr is tracked from the original upstream; back up saves before updating.

## Icons

PayloadHub uses Payload Manager's separate `icons.json` catalogue, with stable keys for each payload. Developer-published ViceTuner and ViceFX PNGs are refreshed from their original GitHub icon catalogues; the official ElNino installer SVG is sourced from its upstream assets. Other icons are original PayloadHub SVGs. Upstream artwork remains credited to [HSgod](https://github.com/HSgod/ViceTuner) (GPL-3.0), [windystrife](https://github.com/windystrife/ps5-vicefx) (GPL-3.0), and [eymenhuda](https://github.com/eymenhuda/elnino-autoloader) (see upstream licence); no claim of ownership or endorsement is made. The copied upstream icons are distributed with the upstream GPL-3.0 [licence text](licenses/GPL-3.0.txt) and can be obtained in their original icon files in the linked repositories. Original icons remain as fallbacks if an upstream download fails. Clients may cache the icon catalogue for up to seven days.

## Automatic updates on the console

Requires itsPLK Payload Manager 0.6.5+ with its Payload API enabled. Install Payload Updater from this catalogue and run it manually once. Review its log and copy [updater-config.txt](updater-config.txt) to `/data/ps5-plmgr-autoupdate/config.txt` before adding it to the end of your autoload sequence. Make sure the config has `mode = only` (not the upstream default `mode = all`). The allowlist contains the two network utilities and the updater itself. Run the updater manually first and check its log. New payload versions take effect on the next launch; it does not update Payload Manager itself. Manual-review exclusions are enforced by the updater's installed config, not by this catalogue.

See [Payload Updater upstream documentation](https://github.com/Knutwurst/ps5-plmgr-autoupdate).

## Firmware checks and rollback

For the three unattended utilities, the generator checks the 20 most recent releases in publication order. It requires a stable numeric tag and an explicit support line such as “Supported firmware: 14.00, 14.10”, “Supported FW: 14.xx” or “Firmware support: 14.00–14.42”. Unrecognised wording or warnings can cause a release to be skipped. This is a release-note filter, not hardware testing. Existing catalogue entries are retained when no candidate qualifies and have not been revalidated. Manual channels retain their own rules.

To pause a utility, set `"hold": true` on its source in `sources.json`. This freezes the published entry. For rollback, also restore that entry from a known-good revision of `payloads.json` with its original checksum. Reinstall manually on affected consoles. Remove the hold when ready to resume. Removing a source does not uninstall local files. The console config is a local copy and must be updated separately if the allowlist changes.

## Automatic catalogue refresh

The workflow checks GitHub stable releases (plus explicitly opted-in ShadowMountPlus previews) every two hours, plus manual runs and changes to the generator or source list. The generator requires a single matching ELF and GitHub's SHA-256 asset digest; Payload Manager checks that digest on download. It preserves the last-known-good entry on missing compatibility evidence, ambiguous assets, missing digests, changed same-tag assets, or upstream request failures. Compatibility-note checks are conservative and may require maintainer review. GitHub Actions schedules can be delayed and may be automatically disabled after prolonged repository inactivity.

Edit `sources.json` to add or adjust payloads. Stable IDs must stay unchanged. Run `python3 -m unittest -v test_generate` before changing the workflow; `python3 generate.py` refreshes the catalogue. A GitHub token is optional for local runs and injected by Actions for API rate limits. No personal token is required.

BlackBox's current release is an EXFAT/ZIP package rather than an ELF; Pegasus DL's current native release is FFPFSC rather than an ELF. Neither is included here. Manage them via their supported installers/updaters. Other unverified or pre-release assets are intentionally omitted unless explicitly allowed by a manual-review source.

All payloads remain subject to their respective upstream licences and are used at your own risk.
