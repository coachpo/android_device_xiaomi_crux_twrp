#!/usr/bin/env python3
"""Verify and stage the standalone Crux recovery.img."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import ssl
import struct
import subprocess
import sys
import tempfile
import zipfile

from crux_identity import BUILD_HOST, BUILD_USER, verify_public_bytes

ROOT = Path(__file__).resolve().parent.parent
VERSION = "3.7.1_12"
TESTKEY_SHA256 = "a40da80a59d170caa950cf15c18c454d47a39b26989d8b640ecd745ba71bf5dc"


def run(args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, text=True, **kwargs).stdout.strip()


def revision(path):
    return run(["git", "-c", f"safe.directory={path}", "-C", str(path), "rev-parse", "HEAD"])


def cpio_file(archive, wanted):
    cursor = 0
    while cursor + 110 <= len(archive):
        header = archive[cursor:cursor + 110]
        assert header[:6] == b"070701", "Expected a newc recovery archive"
        size = int(header[54:62], 16)
        name_size = int(header[94:102], 16)
        name = archive[cursor + 110:cursor + 110 + name_size].rstrip(b"\0")
        cursor = (cursor + 110 + name_size + 3) & ~3
        data = archive[cursor:cursor + size]
        cursor = (cursor + size + 3) & ~3
        if name == wanted:
            return data
        if name == b"TRAILER!!!":
            break
    raise ValueError(f"Missing embedded recovery file: {wanted!r}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def aligned(size):
    return (size + 4095) & ~4095


def recovery_components(data):
    require(len(data) == 128 * 1024**2 and data[:8] == b"ANDROID!",
            "Expected the official 128 MiB Android recovery image")
    kernel_size, ramdisk_size, second_size, page_size, version = (
        struct.unpack_from("<I", data, offset)[0] for offset in (8, 16, 24, 36, 40))
    dtbo_size, dtbo_offset, header_size = struct.unpack_from("<IQI", data, 1632)
    require((page_size, version, header_size, second_size) == (4096, 1, 1648, 0),
            "Expected a v1 recovery header with no second stage")
    ramdisk_start = 4096 + aligned(kernel_size)
    require(kernel_size > 0 and ramdisk_size > 0 and dtbo_size > 0
            and dtbo_offset == ramdisk_start + aligned(ramdisk_size)
            and dtbo_offset + dtbo_size <= len(data) - 64,
            "Missing or invalid recovery DTBO placement")
    require(data[-64:-60] == b"AVBf", "Missing recovery AVB footer")
    original_size, vbmeta_offset, vbmeta_size = struct.unpack_from(">QQQ", data, len(data) - 52)
    require(original_size == vbmeta_offset == aligned(dtbo_offset + dtbo_size)
            and vbmeta_offset + vbmeta_size <= len(data) - 64
            and data[vbmeta_offset:vbmeta_offset + 4] == b"AVB0", "Invalid recovery AVB metadata")
    cmdline = data[64:576] + data[608:1632]
    require(not any(value in cmdline for value in (b"maxcpus=", b"initcall_blacklist=",
                b"watchdog_v2.enable=0", b"crux_uboot")), "Diagnostic bootargs in recovery")
    return (data[4096:4096 + kernel_size], data[ramdisk_start:ramdisk_start + ramdisk_size],
            data[dtbo_offset:dtbo_offset + dtbo_size])


def overlay(table):
    magic, total, header, entry, count, entries, _, version = struct.unpack_from(">8I", table)
    require((magic, total, header, entry, count, entries, version)
            == (0xd7b7ab1e, len(table), 32, 32, 1, 32, 0),
            "Expected a recovery DT table with one Crux overlay")
    size, offset = struct.unpack_from(">2I", table, entries)
    require(offset >= entries + entry and offset + size <= len(table),
            "Invalid recovery DT overlay range")
    return table[offset:offset + size]


def verify_image(data, product, epoch, credits):
    kernel, encoded, recovery_dtbo = recovery_components(data)
    for name, actual, source in (
            ("kernel", kernel, "kernel"), ("ramdisk", encoded, "ramdisk-recovery.img"),
            ("recovery DTBO", recovery_dtbo, "obj/DTBO_OBJ/arch/arm64/boot/dtbo.img")):
        require(actual == (product / source).read_bytes(), f"Embedded {name} differs from its build input")
    archive = gzip.decompress(encoded)
    verify_public_bytes("recovery.img", data)
    verify_public_bytes("expanded recovery ramdisk", archive)
    raw = (product / "obj/KERNEL_OBJ/arch/arm64/boot/Image").read_bytes()
    require(kernel.startswith(b"UNCOMPRESSED_IMG") and kernel[20:20 + len(raw)] == raw
            and raw[56:60] == b"ARMd" and
            re.search(rb"Linux version \S+ \(" + f"{BUILD_USER}@{BUILD_HOST}".encode() + rb"\)", kernel),
            "Recovery kernel lacks the raw arm64 Image or neutral build identity")
    require(cpio_file(archive, b"system/etc/crux-release.txt") == credits,
            "Maintainer attribution missing from built recovery")
    require(b"3.7.1_12-crux-twrp-12.1-coachpo" in cpio_file(archive, b"system/bin/recovery"),
            "Maintainer version suffix missing from built recovery")
    for key, value in [(b"ro.build.user", BUILD_USER), (b"ro.build.host", BUILD_HOST)]:
        found = set(re.findall(re.escape(key) + rb"=(\S*)", archive))
        require(found == {value.encode()}, f"Recovery {key.decode()} is not neutral")
    numbers = set(re.findall(rb"\.build\.version\.incremental=(\S+)", archive))
    require(numbers == {f"eng.{BUILD_USER}.{epoch}".encode()}, "Recovery build number is stale or non-neutral")
    with zipfile.ZipFile(io.BytesIO(cpio_file(archive, b"system/etc/security/otacerts.zip"))) as certs:
        der = ssl.PEM_cert_to_DER_cert(certs.read("testkey.x509.pem").decode())
        require(hashlib.sha256(der).hexdigest() == TESTKEY_SHA256, "Recovery does not trust the Crux OTA testkey")
    with tempfile.TemporaryDirectory(prefix="crux-recovery-dtbo-") as directory:
        dtbo = Path(directory) / "crux.dtbo"
        dtbo.write_bytes(overlay(recovery_dtbo))
        fragments = run(["fdtget", "-l", str(dtbo), "/"]).splitlines()
        candidates = [f"/{fragment}/__overlay__" for fragment in fragments if fragment.startswith("fragment@")]
        require(any("qcom,force-warm-reboot" in run(["fdtget", "-p", str(dtbo), node]).splitlines()
                    for node in candidates), "Recovery overlay does not preserve pstore on reboot")


def package(args):
    tree = args.tree.resolve()
    product = tree / "out/target/product/crux"
    run([sys.executable, str(ROOT / "scripts/check-source-lock.py"), str(tree)])
    epoch = run(["git", "-C", str(ROOT), "log", "-1", "--format=%ct"])
    version_header = (tree / "bootable/recovery/variables.h").read_text()
    require(re.search(r'#define\s+TW_MAIN_VERSION_STR\s+"' + re.escape(VERSION) + '"', version_header),
            "Release version differs from the TWRP source")
    config = product / "obj/KERNEL_OBJ/.config"
    require("CONFIG_RD_GZIP=y" in config.read_text(), "Kernel does not support the gzip recovery ramdisk")
    clang = tree / "prebuilts/clang/host/linux-x86/clang-prelude"
    compiler = run([str(clang / "bin/clang"), "--version"]).splitlines()[0]
    require("16.0.2" in compiler, "Expected the verified Prelude Clang 16.0.2")
    kernel_commit = revision(tree / "kernel/xiaomi/crux")
    require(kernel_commit == run([sys.executable, str(ROOT / "scripts/kernel-pin.py")]),
            "kernel/xiaomi/crux is not the manifest pin")
    offsets = json.loads((tree / "out/soong/soong.variables").read_text())["VendorVars"]["twrpGlobalVars"]
    require((offsets["tw_y_offset"], offsets["tw_h_offset"]) == ("80", "-80"), "Wrong TWRP display inset")
    data = (product / "recovery.img").read_bytes()
    credits = ROOT / "device/xiaomi/crux/recovery/root/system/etc/crux-release.txt"
    verify_image(data, product, epoch, credits.read_bytes())
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "recovery.img").open("xb") as image:
        image.write(data)
    print(json.dumps({"name": "recovery.img", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                      "device_commit": revision(ROOT), "kernel_commit": kernel_commit,
                      "toolchain_commit": revision(clang)}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    package(parser.parse_args())
