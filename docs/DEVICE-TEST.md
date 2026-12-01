# Stock ABL device checks

Follow the owner's device-window rules and record the exact artifact,
source pin and build identity. The host gate is
`scripts/package-release.py --tree TWRP_TREE --out NEW_DIST`.
A valid image has an Android v1 header, an embedded Crux DTBO and the
trusted OTA testkey.

## Checks without storage changes

- Boot the verified image from a fresh stock ABL fastboot session with
  `fastboot boot recovery.img`. Verify device and TWRP identity, touch,
  display inset, backlight, haptics, and expected USB behavior.
- Inspect the recovery log, kernel log and mounted volumes. Confirm the
  official by-name partitions before any write. Decrypt compatible data
  both without a lockscreen and with a PIN; record each result separately.
- After an authorized normal reboot, check that the prior TWRP console and
  pmsg records are visible in pstore. Capture evidence before the next test.

## Storage-changing checks

With separate authorization for the verified device and payload, test
persistent recovery boot, first-install Format Data, reinstall with data
preservation, and TWRP backup/restore. Record the exact command and observed
readback for each write. Use existing recovery material for rollback; a
build or Release is not evidence that the new image was installed or booted.
