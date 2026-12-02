//
// Copyright (C) 2026 The Crux TWRP port
//
// SPDX-License-Identifier: Apache-2.0
//

#include <errno.h>
#include <fcntl.h>
#include <linux/dm-ioctl.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include "data.hpp"
#include "partitions.hpp"
#include "twcommon.h"
#include "variables.h"

namespace {

// fscrypt_mount_metadata_encrypted names the metadata-encryption device after
// the vold constant kDmNameUserdata.
constexpr const char* kUserdataDm = "userdata";

// Format Data deletes the metadata-encryption device only while TWRP counts
// /data as decrypted. When the user's CE stays locked (the ROM has a screen
// lock and no PIN was entered), /data is mounted DE-only on that device and
// not counted as decrypted: Format Data unmounts it, leaves the device in
// place, and mke2fs refuses the userdata partition the device still holds.
void RemoveLockedUserdataDm() {
    if (DataManager::GetIntValue(TW_IS_DECRYPTED) != 0) return;  // TWRP removes it.
    int fd = open("/dev/device-mapper", O_RDWR | O_CLOEXEC);
    if (fd < 0) {
        LOGINFO("Crux: cannot open /dev/device-mapper: %s\n", strerror(errno));
        return;
    }
    struct dm_ioctl io = {};
    io.version[0] = DM_VERSION_MAJOR;
    io.data_size = sizeof(io);
    strncpy(io.name, kUserdataDm, sizeof(io.name) - 1);
    if (ioctl(fd, DM_DEV_STATUS, &io) != 0) {  // ENXIO: no such device.
        close(fd);
        return;
    }
    PartitionManager.UnMount_By_Path("/data", false);
    for (int tries = 5; tries > 0; --tries) {
        memset(&io, 0, sizeof(io));
        io.version[0] = DM_VERSION_MAJOR;
        io.data_size = sizeof(io);
        strncpy(io.name, kUserdataDm, sizeof(io.name) - 1);
        if (ioctl(fd, DM_DEV_REMOVE, &io) == 0) {
            LOGINFO("Crux: removed the locked %s dm device before Format Data\n", kUserdataDm);
            break;
        }
        if (errno != EBUSY || tries == 1) {
            LOGERR("Crux: cannot remove the %s dm device: %s\n", kUserdataDm, strerror(errno));
            break;
        }
        usleep(100000);
    }
    close(fd);
}

class CruxPartition : public BasePartition {
  public:
    bool PreWipeEncryption() override {
        RemoveLockedUserdataDm();
        return true;
    }
};

}  // namespace

BasePartition* make_partition() {
    return new CruxPartition();
}
