# Crux TWRP source tree

## Scope and current status

- This checkout owns the Crux TWRP 12.1 device-tree adaptation and its build/FIT scripts. Start with [`README.md`](README.md), then use [`docs/STATUS.md`](docs/STATUS.md), [`docs/KERNEL.md`](docs/KERNEL.md), [`docs/UBOOT.md`](docs/UBOOT.md) and [`docs/DEVICE-TEST.md`](docs/DEVICE-TEST.md) for their separate topics.
- Use the retained TWRP entry in Obsidian 《Crux 组件身份与保留件》 and [October 5 deployment record](docs/RELEASE-DEPLOYMENT-2026-10-05.md) for the retained cache TWRP FIT, its CI source/kernel, symbol limits, menu boot, haptics and cache readback. That FIT is a boot-menu entry and CRC witness, not an installer: signed TWRP ZIP installs use the RAM-only install TWRP v3 through `fastboot boot`. Do not substitute a new local build or infer the current phone state from those records. Basic touch and vibration were verified on a separate RAM fix; final installed UI feedback, broader touch/keys, MTP, decryption and backup/restore remain unverified. TWRP does not certify PE Recovery or ROM.
- `manifests/crux-twrp.xml` pins every TWRP project; both build paths verify it with the read-only `scripts/check-source-lock.py` before building. Keep the kernel pin in step with the PE lock. Never switch the shared kernel to make this build pass.
- Check this checkout's Git status before editing or syncing. Preserve existing local changes and record source revision changes in the manifest and the related README/kernel status notes.

## Build and integration boundary

- Use `scripts/setup-twrp.sh`, `scripts/build-twrp.sh` and `scripts/make-fit.sh` for the documented host workflow. The build needs an x86_64 Linux userspace; the script design choices are in the README's build notes. The current build inputs differ from the retained Release's, so a build from this checkout is a new artifact.
- This checkout produces a recovery image/FIT and the corresponding `boot_twrp` command line. The standalone `recovery.img` carries its own recovery DTBO (stock ABL takes the Crux overlay for a recovery boot only from it) and is the stock-ABL route's Recovery, flashed with ABL `fastboot flash recovery`. That replaces the physical Recovery container U-Boot the U-Boot route's signed ZIP install depends on; reflash the container (`crux-uboot/tools/crux`) to return to that route. U-Boot code and cache-payload ownership stays with the workspace `crux-uboot/` and its integration owner; do not edit its environment, write a cache image or operate the phone from this checkout. Hand off the FIT path, SHA-256, block count and generated single-line command for integration.
- `.github/workflows/twrp-release.yml` uploads only the verified artifact by default. A nonempty `release_tag` or a `twrp-crux-*` tag push also releases it. Do not trigger CI or push without the owner's authorization. Run `scripts/package-release.py` before uploading; it verifies FIT readbacks and scans raw inputs and all packaged assets. A published build is not a hardware test.

## Device tests

- `make-fit.sh` and `package-release.py` emit a single-line command ending in `run boot_go`. The U-Boot integration owner must verify the deployed guard and follow the workspace watchdog procedure (Obsidian 《Crux 内核调试 watchdog 流程》), including diagnostic bootargs where unattended recovery is required. Do not reuse historical bare `bootm go` commands as debug launchers.
- [Device tests](docs/DEVICE-TEST.md) include storage-changing operations; separate them from read-only checks. The Dev cache region is raw FIT storage: do not format it to resolve a mount error. Cache writes, wipes, formatting and flashes require separate authorization for the verified target and payload.
- Record the artifact, source revision, boot arguments and observed result. A successful build or FIT packaging step is not evidence of a successful device boot.
