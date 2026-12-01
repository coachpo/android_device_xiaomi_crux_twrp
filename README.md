# Crux TWRP — Xiaomi Mi 9 Pro 5G (TWRP 3.7.1 / twrp-12.1)

This repository builds standalone `recovery.img` for stock ABL and the
official Crux partition table. Its Android v1 image contains the SM8150
kernel/DTBs and its own Crux recovery overlay. The recovery trusts the AOSP
testkey used for the Crux PE13 non-A/B OTA. PE's OTA does not overwrite TWRP.
Installing PE with it is described in the
[PE13 building and installing guide](https://github.com/coachpo/crux-pe13-distributed/blob/main/docs/guide.md).

The starting points are [kernel integration](docs/KERNEL.md),
[CI and release](docs/CI-RELEASE.md), [status](docs/STATUS.md) and
[device checks](docs/DEVICE-TEST.md).

## Build on Linux

Use Ubuntu 22.04 x86_64 with the `repo` launcher, DTC and the build
dependencies in the [workflow](.github/workflows/twrp-release.yml).
Reserve space for the locked full TWRP tree and its OUT.

```sh
sudo install -d -o "$(id -u)" -g "$(id -g)" /mnt/twrp
scripts/setup-twrp.sh /mnt/twrp
python3 scripts/check-source-lock.py /mnt/twrp
scripts/build-twrp.sh /mnt/twrp
scripts/package-release.py --tree /mnt/twrp --out /path/to/new/dist
```

Use the same Git commit to synchronize, build and package. The 251 locked
projects include the Crux kernel and Prelude Clang. Use an independent
tag-free kernel checkout and synchronize its pin with PE. Build time and
number derive from the Git commit; the build identity is `crux@build`.
The package command prints the verified image size, SHA-256 and source pins.

These tree-integration choices are why the scripts look the way they do:

| Issue | Handling |
|---|---|
| `build/envsetup.sh` aborts under `set -u` (`TOP: unbound variable`) | `build-twrp.sh` runs with `set -eo pipefail` |
| A symlinked `device/xiaomi/crux` is not found by the AOSP product scan | `setup-twrp.sh` exports the committed leaf instead |
| `TARGET_COPY_OUT_VENDOR must be set to 'vendor'` | `BoardConfig.mk` sets `TARGET_COPY_OUT_VENDOR := vendor` |
| `$(LOCAL_PATH)` in late-expanded variables resolves to `/` | use literal `device/xiaomi/crux/...` paths |
| AOSP binutils cannot link the AArch64 kernel | the kernel uses Prelude's LLVM tools (`LLVM=1`, `ld.lld`, `llvm-*`); see [KERNEL.md](docs/KERNEL.md#toolchain) |

## GitHub Actions

A manual dispatch without `release_tag` produces only a checked
`recovery.img` artifact. A dispatch with a new `twrp-crux-*` tag or a
matching tag push also creates an attested Release. The only asset is
`recovery.img`. See [the release guide](docs/CI-RELEASE.md).
A new build is not implicitly hardware-tested.
