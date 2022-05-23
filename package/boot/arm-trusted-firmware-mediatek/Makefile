#
# Copyright (C) 2022 IOPSYS Software Solutions AB
#
# This is free software, licensed under the GNU General Public License v2.
# See /LICENSE for more information.
#

include $(TOPDIR)/rules.mk

PKG_NAME:=arm-trusted-firmware-mediatek
PKG_RELEASE:=$(AUTORELEASE)

PKG_SOURCE_PROTO:=git
PKG_SOURCE_URL=https://dev.iopsys.eu/mediatek/arm-trusted-firmware.git
PKG_SOURCE_VERSION:=7f3bca61f2647840930732d761155381b12e8053
#PKG_SOURCE_VERSION:=612d7626dd921d33b0e3673cd51a437c66d42dde

include $(INCLUDE_DIR)/trusted-firmware-a.mk
include $(INCLUDE_DIR)/package.mk

define Trusted-Firmware-A/mt7986-snand
  NAME:=MediaTek MT7986 (SPI-NAND)
  DEPENDS:=+uboot-mtk_panther +libmbedtls @TARGET_iopsys_mediatek
  BUILD_SUBTARGET:=mt7986
  PLAT:=mt7986
  TFA_IMAGE:=bl2.img fip.bin
  TFA_PLAT_MAKE_FLAGS:=NAND_TYPE=spim:2k+64 DRAM_USE_DDR4=0
  BOOT_DEVICE:=spim-nand
endef

TFA_TARGETS:= \
	mt7986-snand

TFA_MAKE_FLAGS += \
	BOOT_DEVICE=$(BOOT_DEVICE) \
	$(TFA_PLAT_MAKE_FLAGS) \
	BL33=$(BIN_DIR)/u-boot/u-boot.bin \
	all \
	fip

define Build/Clean
	rm -rf $(BIN_DIR)/atf
	$(call Build/Clean/Default)
endef

define Build/Compile/Trusted-Firmware-A
	+$(MAKE) $(PKG_JOBS) -C $(PKG_BUILD_DIR) \
		CROSS_COMPILE=$(TARGET_CROSS) \
		PLAT=$(PLAT) \
		$(TFA_MAKE_FLAGS)
endef

define Package/trusted-firmware-a/install/default
	$(INSTALL_DIR) $(BIN_DIR)/atf
	$(CP) $(patsubst %,$(PKG_BUILD_DIR)/build/$(PLAT)/release/%,$(TFA_IMAGE)) $(BIN_DIR)/atf
endef

$(eval $(call BuildPackage/Trusted-Firmware-A))
