#!/bin/bash

declare -A refs=( \
	["."]="https://git.openwrt.org/openwrt/openwrt.git" \
	["feeds/openwrt_luci"]="https://git.openwrt.org/project/luci.git" \
	["feeds/openwrt_packages"]="https://git.openwrt.org/feed/packages.git" \
	["feeds/openwrt_routing"]="https://git.openwrt.org/feed/routing.git" \
	["feeds/openwrt_telephony"]="https://git.openwrt.org/feed/telephony.git" \
	);

	for key in "${!refs[@]}"
	do
		git -C "$key" remote add openwrt "${refs[$key]} &>/dev/null"
#		echo "Remotes for ${key}:"
#		git -C "$key" remote -v
#		echo ""
	done
