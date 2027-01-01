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
| Kstuff NG - Pharaoh2k | [Pharaoh2k/kstuff-ng-p2k](https://github.com/Pharaoh2k/kstuff-ng-p2k) | Automatic when eligible |
| Kstuff NG - EchoStretch (14.xx) | [EchoStretch/kstuff-ng](https://github.com/EchoStretch/kstuff-ng) | Automatic when eligible |
| ps5debug-NG | [Pharaoh2k/ps5debug-NG](https://github.com/Pharaoh2k/ps5debug-NG) | Automatic when eligible |
| FTP Server | [ps5-payload-dev/ftpsrv](https://github.com/ps5-payload-dev/ftpsrv) | Automatic when eligible |
| Web Server | [ps5-payload-dev/websrv](https://github.com/ps5-payload-dev/websrv) | Automatic when eligible |
| Payload Updater | [Knutwurst/ps5-plmgr-autoupdate](https://github.com/Knutwurst/ps5-plmgr-autoupdate) | Automatic when eligible |
| Payload Manager | [itsPLK/ps5-payload-manager](https://github.com/itsPLK/ps5-payload-manager) | Automatic when eligible |
| nexHEN (PS5) | [ItsJokerZz/nexHEN](https://github.com/ItsJokerZz/nexHEN) | Automatic when eligible |
| ViceTuner | [HSgod/ViceTuner](https://github.com/HSgod/ViceTuner) | Automatic when eligible |
| ElNino WebKit Autoloader (Installer) | [eymenhuda/elnino-autoloader](https://github.com/eymenhuda/elnino-autoloader) | Automatic when eligible |
| ShadowMountPlus | [drakmor/ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus) | Automatic stable and numbered beta releases |
| PS5 Cleanup | [da_Chris86](https://github.com/xXBneutzerNameXx/PS5-Cleanup) | Stable ELF, on demand. [v2.0](https://github.com/xXBneutzerNameXx/PS5-Cleanup/releases/tag/v2.0) supports scanning, deletion, backup and restore on 14.00–14.42 with Kstuff. The developer tested 14.23 and 14.42 on PS5 Pro. Keep a separate backup of important saves. |
| OpenLeonidaMenu | [jamesst20](https://github.com/jamesst20/OpenLeonidaMenu) | Automatic stable full menu releases only. R3 + D-pad Right in GTA VI story mode. |
| RDR2 PS5 Port (mod) | [theghostonline1](https://github.com/theghostonline1/RDR2-PS5-PORT) | Stable standalone ELF. Requires your own plain 1.32 game. Untested on 14.10. |
| PS5 Dump Forge | [quer3q/ps5-dump-forge](https://github.com/quer3q/ps5-dump-forge) | Automatic stable PS5 ELF |
| PatchDL | [Knutwurst](https://github.com/knutwurst/ps5-patchdl) | Stable ELF, on demand. Updating PatchDL does not queue game updates. |
| Debrid Manager | [JohninNL](https://github.com/JohninNL1/Debrid-Manager) | Stable service ELF only. The dashboard app includes its own service and updates separately. |
| ProsperoDrop PS5 | [G8Faelz/ProsperoDrop](https://github.com/G8Faelz/ProsperoDrop) | Automatic stable PS5 ELF only. Launch on demand. |
| Garlic SaveMgr | [earthonion/garlic-savemgr](https://github.com/earthonion/garlic-savemgr) | Automatic when eligible |

Only load one Kstuff implementation. Updating an installer does not run it. The [pre-migration snapshot](legacy.json) preserves the original catalogue for recovery only. Never use that snapshot as an unattended source. Installed items remain on the console even when absent from the feed.

## Icons

PatchDL uses [Knutwurst’s PNG and fallback SVG](https://github.com/knutwurst/ps5-patchdl/tree/main/assets). Debrid Manager uses the [upstream dashboard icon](https://github.com/JohninNL1/Debrid-Manager/blob/main/title/ps5/sce_sys/icon0.png). PS5 Cleanup uses [da_Chris86’s original icon catalogue](https://github.com/xXBneutzerNameXx/PS5-Cleanup/blob/main/icons.json). RDR2 uses an original landscape icon. PayloadHub uses Payload Manager's separate `icons.json` catalogue, with stable keys for each payload. Developer-published ViceTuner artwork is refreshed from its GitHub icon catalogue. The refresh also scales original PNG artwork from [ProsperoDrop](https://github.com/G8Faelz/ProsperoDrop/blob/main/assets/launcher/icon0.png), [ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus/blob/main/smp_icon.png), [Dump Forge](https://github.com/quer3q/ps5-dump-forge/blob/main/ps5/icon0.png), [Payload Manager](https://github.com/itsPLK/ps5-payload-manager/blob/main/assets/icon0.png) and [ElNino](https://github.com/eymenhuda/elnino-autoloader/blob/main/assets/icon0.png) using Java 17+. See each linked repository for original artwork and licensing. Other icons are original PayloadHub SVGs. Upstream artwork remains credited to [HSgod](https://github.com/HSgod/ViceTuner) (GPL-3.0) and [eymenhuda](https://github.com/eymenhuda/elnino-autoloader) (see upstream licence); no claim of ownership or endorsement is made. The copied upstream icons are distributed with the upstream GPL-3.0 [licence text](licenses/GPL-3.0.txt) and can be obtained in their original icon files in the linked repositories. Original icons remain as fallbacks if an upstream download fails. Clients may cache the icon catalogue for up to seven days.

## Automatic updates on the console

Use Payload Manager 0.6.5+ with the Payload API enabled. Wait for the generated config to include both Kstuff IDs and ShadowMountPlus and for the feed to show [Target 14.10] entries. Replace the local config at `/data/ps5-plmgr-autoupdate/config.txt` with [updater-config.txt](updater-config.txt) once. Keep Payload Updater last in autoload. It updates installed source-linked IDs on next launch and does not install missing items. Payload Manager handles its own updates. Avoid duplicate IDs from other sources.

See [Payload Updater upstream documentation](https://github.com/Knutwurst/ps5-plmgr-autoupdate).

## Firmware checks and rollback

The generator checks the 20 most recent releases per curated source. Missing firmware notes are allowed. It skips recognised incompatible firmware lists, ranges and explicit exclusions. The target label identifies the intended console and does not certify compatibility. Unusual wording can escape detection. Game-specific checks still apply. Only standalone ELF releases qualify.

To pause a utility, set `"hold": true` on its source in `sources.json`. This freezes the published entry. For rollback, also restore that entry from a known-good revision of `payloads.json` with its original checksum. Reinstall manually on affected consoles. Remove the hold when ready to resume. Removing a source does not uninstall local files. The console config is a local copy and must be updated separately if the allowlist changes.

## Automatic catalogue refresh

The workflow checks GitHub stable releases (plus numbered betas only for drakmor/ShadowMountPlus) every two hours, plus manual runs and changes to the generator or source list. The generator requires a single matching ELF and GitHub's SHA-256 asset digest; Payload Manager checks that digest on download. It preserves the last-known-good entry on recognised firmware conflicts, ambiguous assets, missing digests, changed same-tag assets, or upstream request failures. Compatibility-note checks are conservative and may require maintainer review. GitHub Actions schedules can be delayed and may be automatically disabled after prolonged repository inactivity.

ShadowMountPlus keeps its upstream tag in the catalogue. From the next update, a UTC publication prefix (`YYYYMMDD.HHMMSS-`) makes Payload Manager recognise upgrades across the upstream 1.17beta13b spelling change. The generator still checks upstream versions and rejects downgrades. ZIP-only releases raise an Actions warning and leave the last eligible standalone ELF in place.

Edit `sources.json` to add or adjust payloads. Stable IDs must stay unchanged. Run `python3 -m unittest -v test_generate` before changing the workflow; `python3 generate.py` refreshes the catalogue. A GitHub token is optional for local runs and injected by Actions for API rate limits. No personal token is required.

BlackBox's current release is an EXFAT/ZIP package rather than an ELF; Pegasus DL's current native release is FFPFSC rather than an ELF. Neither is included here. Manage them via their supported installers/updaters. Other unverified or pre-release assets are intentionally omitted unless explicitly allowed by a manual-review source.

All payloads remain subject to their respective upstream licences and are used at your own risk.
