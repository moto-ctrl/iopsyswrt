#
# Copyright (C) 2013-2014 OpenWrt.org
#
# This is free software, licensed under the GNU General Public License v2.
# See /LICENSE for more information.
#

include $(TOPDIR)/rules.mk

PKG_VERSION:=2021.01
PKG_RELEASE:=1

PKG_HASH:=b407e1510a74e863b8b5cb42a24625344f0e0c2fc7582d8c866bd899367d0454

include $(INCLUDE_DIR)/u-boot.mk
include $(INCLUDE_DIR)/package.mk

define U-Boot/Default
  BUILD_TARGET:=iopsys_bcm27xx
  CONFIG:=rpi_4
  UBOOT_IMAGE:=u-boot.bin
endef

define U-Boot/rpi-4
  TITLE:=U-Boot for Raspberry Pi 4
  UBOOT_IMAGE:=u-boot.bin
  DEPENDS:=@TARGET_iopsys_bcm27xx
  UBOOT_CONFIG:=rpi_4
  PKG_RELEASE:=0
endef

UBOOT_TARGETS := \
	rpi-4

#UBOOT_MAKE_FLAGS += u-boot.bin

define Build/InstallDev
	$(INSTALL_DIR) $(STAGING_DIR_IMAGE)
	$(foreach img,$(UBOOT_IMAGE), \
		$(CP) $(PKG_BUILD_DIR)/$(img) $(STAGING_DIR_IMAGE)/$(BUILD_VARIANT)-$(img); \
	)
endef

$(eval $(call BuildPackage/U-Boot))
