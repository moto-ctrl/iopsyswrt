#
# Copyright (C) 2013 Inteno
#

include $(TOPDIR)/rules.mk
include $(INCLUDE_DIR)/kernel.mk

PKG_NAME:=iotx
PKG_VERSION:=1.0.0
PKG_BUILD_DIR:=$(BUILD_DIR)/$(PKG_NAME)-$(PKG_VERSION)

include $(INCLUDE_DIR)/package.mk

LDFLAGS+= \
        -Wl,-rpath-link=$(STAGING_DIR)/usr/lib \
        -Wl,-rpath-link=$(STAGING_DIR)/lib 

define Package/iotx
	CATEGORY:=Utilities
	DEPENDS:=+libpthread +libstdcpp +libcurl
	TITLE:=IOTX
endef

define Package/iotx/description
	IOTX
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
	$(CP) ./src/* $(PKG_BUILD_DIR)/
endef

define Package/iotx/install
	$(INSTALL_DIR) $(1)/sbin
	$(INSTALL_DIR) $(1)/etc
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/iotx $(1)/sbin/
	$(CP) ./files/etc/* $(1)/etc/
endef

define Package/iotx/postinst
	/etc/init.d/iotx enable
	/etc/init.d/iotx start
endef


$(eval $(call BuildPackage,iotx))
