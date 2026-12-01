# GitHub Actions: build and release

[The workflow](../.github/workflows/twrp-release.yml) uses standard Ubuntu
22.04 x86_64. It exports the device leaf from the selected commit, syncs the
exact manifest, and runs the same source-lock check and build as the local
recipe in [README](../README.md).

- Manual dispatch without `release_tag`: upload just the verified workflow
  artifact `recovery.img`.
- Dispatch with a new `twrp-crux-*` tag, or push a matching tag: attest
  `recovery.img`, stage it in a draft and publish the Release. The tag must
  identify the checkout that supplied the build.

Only `recovery.img` is published. Packaging compares the embedded kernel,
gzipped recovery ramdisk and DTBO to the locked build outputs, verifies the
v1 header, AVB layout, warm-reboot overlay and the OTA testkey, and scans
published bytes and the expanded ramdisk for host paths and device identity.
Check the Release notes' SHA-256 and attestation:

```sh
sha256sum recovery.img
gh attestation verify recovery.img --repo coachpo/android_device_xiaomi_crux_twrp
```

The embedded credits are at `/system/etc/crux-release.txt`. This is a
self-maintained build, not a TeamWin-signed release. Keep the Release tag,
asset name, byte count and SHA-256 for the PE source repository's recovery pin.
