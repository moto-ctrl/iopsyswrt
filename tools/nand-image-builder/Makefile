#
# Copyright (C) 2020 iopsys
#
# This is free software, licensed under the GNU General Public License v2.
# See /LICENSE for more information.
#

include $(TOPDIR)/rules.mk

PKG_NAME:=nand-image-builder
PKG_VERSION:=1.1

PKG_SOURCE_URL:=https://dev.iopsys.eu/broadcom/nand-image-builder.git
PKG_SOURCE_PROTO:=git
PKG_SOURCE_VERSION:=06a23b1cda6cebcaa75aedf46d0151f0522cbccf
PKG_SOURCE:=$(PKG_NAME)-$(PKG_VERSION)-$(PKG_SOURCE_VERSION).tar.gz
PKG_SOURCE_SUBDIR:=$(PKG_NAME)-$(PKG_VERSION)

HOST_BUILD_DIR=$(BUILD_DIR_HOST)/$(PKG_SOURCE_SUBDIR)

include $(INCLUDE_DIR)/host-build.mk

define Host/Compile
	$(MAKE) -C $(HOST_BUILD_DIR)
endef

define Host/Install
	$(CP) \
		$(HOST_BUILD_DIR)/nand-image-builder \
		$(STAGING_DIR_HOST)/bin/
endef

$(eval $(call HostBuild))
