#
# Copyright (C) 2022 IOPSYS Software Solutions AB
#
# This is free software, licensed under the GNU General Public License v2.
# See /LICENSE for more information.
#

include $(TOPDIR)/rules.mk

PKG_NAME:=u-boot
PKG_VERSION:=2021.10
PKG_SOURCE_PROTO:=git
PKG_SOURCE_URL:=https://dev.iopsys.eu/fork/uboot.git
PKG_SOURCE_VERSION:=889f9081c4174ffa13352acf85d423422c1e9cd9

PKG_BUILD_DIR:=$(BUILD_DIR)/$(PKG_NAME)-$(BUILD_VARIANT)/$(PKG_NAME)-$(PKG_VERSION)
PKG_SOURCE_SUBDIR:=$(PKG_NAME)-$(PKG_VERSION)
PKG_SOURCE:=$(PKG_NAME)-$(PKG_VERSION)-$(PKG_SOURCE_VERSION).tar.gz
PKG_MIRROR_HASH:=skip

PKG_LICENSE:=GPL-2.0-or-later

include $(INCLUDE_DIR)/package.mk

# prevent openwrt source date to be used as build date by u-boot
unexport SOURCE_DATE_EPOCH


define uboot/Default
  TITLE:=
  CONFIG:=
  IMAGE:=
endef

UBOOT_IMG:=u-boot.bin

define uboot/mtk_panther
  TITLE:=U-Boot for the mtk_panther
  DEPENDS:=@TARGET_iopsys_mediatek
  PKG_RELEASE:=1
  CONFIG:=mtk_panther_spim_nand_rfb_defconfig
#  CONFIG:=mtk_panther_nonmbm_spim_nand_rfb_defconfig
#  CONFIG:=mtk_panther_nmbm_spim_nand_rfb_defconfig
endef

UBOOTS := mtk_panther

define Package/uboot/template
define Package/uboot-$(1)
  SECTION:=boot
  CATEGORY:=Boot Loaders
  TITLE:=$(2)
  URL:=http://www.denx.de/wiki/U-Boot
  VARIANT:=$(1)
endef
endef

define BuildUBootPackage
	$(eval $(uboot/Default))
	$(eval $(uboot/$(1)))
	$(call Package/uboot/template,$(1),$(TITLE))
endef

ifdef BUILD_VARIANT
$(eval $(call uboot/$(BUILD_VARIANT)))
UBOOT_CONFIG:=$(if $(CONFIG),$(CONFIG),$(BUILD_VARIANT))
UBOOT_IMAGE:=$(if $(IMAGE),$(IMAGE),openwrt-$(BOARD)-$(BUILD_VARIANT)-u-boot.bin)
UBOOT_IOPSYS_VERSION:=$(PKG_RELEASE)
endif

define Build/Configure
	+$(MAKE) $(PKG_JOBS) -C $(PKG_BUILD_DIR) $(UBOOT_CONFIG)
endef

define Build/Compile
	+$(MAKE) $(PKG_JOBS) -C $(PKG_BUILD_DIR) CROSS_COMPILE=$(TARGET_CROSS)
	+$(MAKE) $(PKG_JOBS) -C $(PKG_BUILD_DIR) CROSS_COMPILE=$(TARGET_CROSS) env
endef

define Package/uboot/install/default
	$(INSTALL_DIR) $(BIN_DIR)/u-boot
	$(CP) \
		$(PKG_BUILD_DIR)/$(UBOOT_IMG) \
		$(BIN_DIR)/u-boot
	$(CP) \
		$(PKG_BUILD_DIR)/$(UBOOT_IMG) \
		$(wildcard $(BUILD_DIR)/linux-$(BOARD)*)/

#	$(INSTALL_DIR) $$(1)/usr/sbin
#	$(INSTALL_BIN) $(PKG_BUILD_DIR)/tools/env/fw_printenv $$(1)/usr/sbin/
#	ln -s /usr/sbin/fw_printenv $$(1)/usr/sbin/fw_setenv
endef

define Package/uboot/install/template
define Package/uboot-$(1)/install
	$(call Package/uboot/install/default,$(2))
endef
endef

$(foreach u,$(UBOOTS), \
	$(eval $(call Package/uboot/install/template,$(u),$(u))) \
)

$(foreach u,$(UBOOTS), \
	$(eval $(call BuildUBootPackage,$(u))) \
	$(eval $(call BuildPackage,uboot-$(u))) \
)
