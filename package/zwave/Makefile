include $(TOPDIR)/rules.mk
include $(INCLUDE_DIR)/kernel.mk

PKG_NAME:=zwave
PKG_VERSION:=1.0.0

PKG_SOURCE_VERSION:=1b37aca5cbe05fa10dbc9ea56abf64ed24f300cd
PKG_SOURCE_PROTO:=git
PKG_SOURCE_URL:=https://github.com/OpenZWave/open-zwave.git

PKG_SOURCE:=$(PKG_NAME)-$(PKG_VERSION)-$(PKG_SOURCE_VERSION).tar.gz
PKG_SOURCE_SUBDIR:=$(PKG_NAME)-$(PKG_VERSION)
PKG_BUILD_DIR:=$(BUILD_DIR)/$(PKG_NAME)-$(PKG_VERSION)

include $(INCLUDE_DIR)/package.mk

TARGET_CFLAGS += -I$(STAGING_DIR)/usr/include

define Build/Compile
	$(CP) ./src/Main.cpp $(PKG_BUILD_DIR)/cpp/examples/MinOZW/Main.cpp
	$(MAKE) -C $(PKG_BUILD_DIR) \
		CROSS_COMPILE="$(TARGET_CROSS)" \
		TARGET_CFLAGS="$(TARGET_CFLAGS)" \
		UBUSFLAGS="-lubus -lubox -lblobmsg_json"
endef

define Build/InstallDev
	$(INSTALL_DIR) $(1)/usr/include/openzwave
	$(CP) $(PKG_BUILD_DIR)/cpp/src/*.h $(1)/usr/include/openzwave/
	$(CP) $(PKG_BUILD_DIR)/cpp/src/platform $(1)/usr/include/openzwave/
	$(CP) $(PKG_BUILD_DIR)/cpp/src/command_classes $(1)/usr/include/openzwave/
	$(CP) $(PKG_BUILD_DIR)/cpp/src/value_classes $(1)/usr/include/openzwave/
	$(INSTALL_DIR) $(1)/usr/lib
	$(CP) $(PKG_BUILD_DIR)/libopenzwave.* $(1)/usr/lib/
endef

define Package/zwave
	CATEGORY:=Utilities
	DEPENDS:=+libuci +libubox +ubus +libpthread +libudev-fbsd +libstdcpp +libubox +ubus
	TITLE:=Z-Wave Manager
endef

define Package/zwave/description
	zwave
endef

define Package/zwave/install
	$(INSTALL_DIR) $(1)/usr/lib
	$(CP) $(PKG_BUILD_DIR)/libopenzwave.so* $(1)/usr/lib/
	$(INSTALL_DIR) $(1)/usr/bin
	$(CP) $(PKG_BUILD_DIR)/MinOZW $(1)/usr/bin/zwavemngr
	$(INSTALL_DIR) $(1)/etc/openzwave
	$(CP) $(PKG_BUILD_DIR)/config/* $(1)/etc/openzwave/
	$(INSTALL_DIR) $(1)/lib
	$(CP) $(PKG_BUILD_DIR)/.lib/MinOZW $(1)/lib/
	$(INSTALL_DIR) $(1)/etc/init.d
	$(CP) ./files/zwave.init $(1)/etc/init.d/zwavemngr
endef

$(eval $(call BuildPackage,zwave))
