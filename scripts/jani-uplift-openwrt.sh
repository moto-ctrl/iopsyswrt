#!/bin/bash
[[ $0 == *"show"* ]] && dump=true
new_tag=${1:-v22.03.0-rc4}
shift
old_tag=${1:-v21.02.2}
shift
packages="${@:-luci routing packages telephony}"
git fetch openwrt
[ $dump ] && printf '%-15s %-45s %-45s\n' "Package" "commit in $old_tag" "commit in $new_tag"
for pkg in $packages
do
        new_ci=$(git show $new_tag:feeds.conf.default | grep $pkg | cut -d"^" -f2)
        old_ci=$(git show $old_tag:feeds.conf.default | grep $pkg | cut -d"^" -f2)
	[ $dump ] && printf '%-15s %-45s %-45s\n' "$pkg" "$old_ci" "$new_ci" || {
		git -C feeds/openwrt_$pkg fetch --all
		git -C feeds/openwrt_$pkg checkout -B integrate-${old_tag}-and-${new_tag} $new_ci
		git -C feeds/openwrt_$pkg merge --strategy=ours $old_ci -m "Merge $old_tag into $new_tag"
		git -C feeds/openwrt_$pkg checkout -B merge-openwrt-$new_tag origin/devel
		git -C feeds/openwrt_$pkg merge integrate-${old_tag}-and-${new_tag} -m "Merge $new_tag into devel"
#		git -C feeds/openwrt_$pkg push
	}
done
