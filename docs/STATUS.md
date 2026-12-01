# Stock ABL recovery status

The maintained output is standalone `recovery.img` for the official Crux
partition table. The image embeds the Crux DTBO, including
`qcom,force-warm-reboot`. The workspace release record keeps the exact
previously accepted image and device readbacks separate from new builds.

On the accepted stock-ABL baseline, TWRP booted from the recovery partition,
decrypted PE13 data with a PIN, and supported backup/restore and a
data-preserving OTA. A normal TWRP reboot left console and pmsg ramoops
records available. Re-test those contracts on a new image before treating
it as a device-accepted replacement.
