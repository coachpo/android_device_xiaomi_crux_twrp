#
# Copyright (C) 2026 The Crux TWRP port
#
# SPDX-License-Identifier: Apache-2.0
#

LOCAL_PATH := $(call my-dir)

include $(CLEAR_VARS)
LOCAL_MODULE := libcrux_twrp_partition
LOCAL_SRC_FILES := crux_partition.cpp
# Match the recovery binary's view of partitions.hpp.
LOCAL_CFLAGS := -DTW_INCLUDE_CRYPTO
LOCAL_C_INCLUDES := \
    bootable/recovery \
    bootable/recovery/twrpinstall/include \
    system/core/libcutils/include \
    system/libbase/include \
    system/libziparchive/include \
    system/vold
include $(BUILD_STATIC_LIBRARY)
