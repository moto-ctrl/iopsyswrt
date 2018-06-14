#
# copyright notice - TODO
#

include $(TOPDIR)/rules.mk

PKG_NAME:=dslmngr
PKG_VERSION:=1.0.0

PKG_SOURCE_PROTO:=git
PKG_SOURCE_VERSION:=fae5cb7f5a9589d44863b3f115eed652172f40a4
PKG_SOURCE_URL:=http://public.inteno.se:/prplwrt-dsl-poc

PKG_SOURCE:=$(PKG_NAME)-$(PKG_VERSION)-$(PKG_SOURCE_VERSION).tar.gz
PKG_BUILD_DIR:=$(BUILD_DIR)/$(PKG_NAME)-$(PKG_VERSION)

include $(INCLUDE_DIR)/package.mk

define Package/libdsl
  SECTION:=libs
  CATEGORY:=Libraries
  TITLE:=Library for managing XDSL subsystem
endef

define Package/libdsl/description
 This package contains library for managing XDSL subsystem.
endef

define Package/dslmngr
  SECTION:=utils
  CATEGORY:=Utilities
  TITLE:=XDSL status and configration utility
  DEPENDS:=+libdsl +libuci +libubox +ubus +libpthread +libnl-genl
endef

define Package/dslmngr/description
 This package can be used to configure and provide status about
 the XDSL subsystem through UBUS.
 It does this in an implementation agnostic manner through APIs
 exposed by the libdsl library.
endef

#XDSL_BACKENDS := \
#	$(if $(CONFIG_PACKAGE_kmod-brcm-dsl),bcmadsl)

#ifdef CONFIG_PACKAGE_kmod-brcm-dsl
  LIBDSL_CFLAGS+=-DIOPSYS_BROADCOM -DCONFIG_BCM963138
#endif

TARGET_CFLAGS += \
	-I$(STAGING_DIR)/usr/include \
	-I$(STAGING_DIR)/usr/include/libnl3 \
	-D_GNU_SOURCE \
	$(LIBDSL_CFLAGS)

MAKE_FLAGS += \
	CFLAGS="$(TARGET_CFLAGS)" \
	LDFLAGS="$(TARGET_LDFLAGS)" \
	FPIC="$(FPIC)"

define Build/Compile
	+$(MAKE_VARS) $(MAKE) -C $(PKG_BUILD_DIR) $(MAKE_FLAGS)
endef

define Build/InstallDev
	$(INSTALL_DIR) $(1)/usr/include
	$(CP) $(PKG_BUILD_DIR)/libdsl/xdsl.h $(1)/usr/include/
	$(INSTALL_DIR) $(1)/usr/lib
	$(CP) $(PKG_BUILD_DIR)/libdsl/libdsl.so* $(1)/usr/lib/
	$(LN) libdsl.so.$(PKG_VERSION) $(1)/usr/lib/libdsl.so
endef

define Package/libdsl/install
	$(INSTALL_DIR) $(1)/usr/lib
	$(CP) $(PKG_BUILD_DIR)/libdsl/libdsl.so* $(1)/usr/lib/
endef

define Package/dslmngr/install
	$(INSTALL_DIR) $(1)/sbin
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/dslmngr $(1)/sbin/
	$(CP) ./files/* $(1)/
endef

$(eval $(call BuildPackage,libdsl))
$(eval $(call BuildPackage,dslmngr))
