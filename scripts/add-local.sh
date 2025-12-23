#!/bin/sh
TOPDIR=${TOPDIR:-$(realpath .)}
SRC_TREE_OVERRIDE_DIR=$TOPDIR/src-tree-override

src_tree_override_enabled() {
	grep -Fxqs CONFIG_SRC_TREE_OVERRIDE=y "$TOPDIR/.config"
}

get_pkg_dir() {
	package_name="$1"
	find "$TOPDIR/package" -name "$package_name" | head -n1
}

cmd_status() {
	echo ERROR: Not implemented >&2
	return 1
}

cmd_modify() {
	package="$1"
	package_dir=$(get_pkg_dir "$package")
	if [ -z "$package_dir" ]; then
		echo "ERROR: Could not find $package" directory. Does the package exist? >&2
		return 1
	fi
	local local_dir="${2:-$SRC_TREE_OVERRIDE_DIR/$package}"
	local override_symlink="$package_dir/git-src"

	local git_info
	git_info=$(make --no-print-directory \
			-C "$package_dir" \
			TOPDIR="$(realpath "$TOPDIR")" \
			var.PKG_SOURCE_PROTO \
			var.PKG_SOURCE_URL \
			var.PKG_SOURCE_VERSION)
	if [ $? -ne 0 ]; then
		echo "ERROR: Error retrieving GIT info from $package_dir" >&2
		return 1
	fi
	( # subshell to contain possible eval damage
		eval "$git_info"
		if \
			[ -z "$PKG_SOURCE_PROTO" ] || \
			[ -z "$PKG_SOURCE_URL" ] || \
			[ -z "$PKG_SOURCE_VERSION" ]; then
			echo "ERROR: Could not retrieve PKG_SOURCE_* variables from Makefile in $package_dir." >&2
			return 1
		elif [ "$PKG_SOURCE_PROTO" != git ]; then
			echo "ERROR: Package $package is not using git to download. Fetching non-git packages not implemented." >&2
			return 1
		fi

		if [ -d "$local_dir" ]; then
			(
				set -x
				git -C "$local_dir" switch -d "$PKG_SOURCE_VERSION" || \
				(git -C "$local_dir" remote update && git -C "$local_dir" switch -d "$PKG_SOURCE_VERSION") || return
			) || return
		else
			(
				set -x
				git clone --no-checkout "$PKG_SOURCE_URL" "$local_dir" && git -C "$local_dir" switch -d "$PKG_SOURCE_VERSION"
			) || return
		fi
		ln -sfvT "$local_dir/.git/" "$override_symlink" || return
	) || return
}



cmd_help() {
	echo "$0 modify <package-name> [directory]"
	echo "$0 status"
}



if [ $# -eq 0 ]; then
	echo ERROR: Incorrect usage >&2
	echo >&2
	cmd_help >&2
	exit 2
fi


cmd=$1
case "$cmd" in
modify | \
status | \
help)
	if ! src_tree_override_enabled; then
		echo ERROR: CONFIG_SRC_TREE_OVERRIDE not enabled in config.
		exit 1
	fi
	shift
	"cmd_$cmd" "$@" || exit
	;;
*)
	echo "ERROR: Invalid sub command '$cmd'" >&2
	echo 
	cmd_help >&2
	exit 2
	;;
esac
