# Crux TWRP source tree

- This repository builds standalone `recovery.img` for Xiaomi Mi 9 Pro 5G
  (crux) using stock ABL and the official partition table. Keep the v1
  header, embedded recovery DTBO and warm-reboot property. The ROM OTA
  does not update this partition.
- `manifests/crux-twrp.xml` locks the source projects. Keep its kernel pin
  aligned with the PE lock and use an independent tag-free checkout.
  `scripts/build-twrp.sh` verifies the lock before building.
- Use `scripts/package-release.py` to verify the built image and stage the
  only release asset. It checks bytes against the build inputs, privacy,
  embedded OTA trust, and DTBO. CI uploads an artifact by default; a
  designated release tag also creates an attested Release. Do not trigger,
  release or push without authorization.
- Follow [the device test plan](docs/DEVICE-TEST.md) only within an
  authorized device window. Flashes, restores and formatting need their own
  authorization. Keep evidence tied to the exact image; neither a build nor
  publication proves device behavior.
