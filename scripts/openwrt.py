#!/usr/bin/env python3

import argparse
import logging
import sys
import subprocess
from pathlib import Path
from collections import namedtuple


class OpenWrtScriptError(Exception):
    pass


Feed = namedtuple("Feed", ["path", "openwrt_url"])

feeds_map = {
    # Base is a special case, since it's a symlink to the main repository
    "base": Feed(Path("."), "https://git.openwrt.org/openwrt/openwrt.git"),
    "packages": Feed(
        Path("feeds/packages"), "https://git.openwrt.org/feed/packages.git"
    ),
    "routing": Feed(Path("feeds/routing"), "https://git.openwrt.org/feed/routing.git"),
    "telephony": Feed(
        Path("feeds/telephony"), "https://git.openwrt.org/feed/telephony.git"
    ),
    "video": Feed(Path("feeds/video"), "https://git.openwrt.org/feed/video.git"),
    "luci": Feed(Path("feeds/luci"), "https://git.openwrt.org/project/luci.git"),
}


def parse_args(args):
    parser = argparse.ArgumentParser(
        prog="./iop openwrt", description="Manipulation related to OpenWRT feeds"
    )
    subp = parser.add_subparsers(required=True)
    addre_subp = subp.add_parser("add-remote", help="Add OpenWRT remote to feeds")
    addre_subp.add_argument(
        "feedname",
        nargs="*",
        help="feedname to add OpenWRT remote for. No feedname will add remotes for: "
        "[base packages routing luci telephony video]",
        default=["base", "packages", "routing", "luci", "telephony", "video"],
    )
    addre_subp.add_argument(
        "-f",
        "--fetch",
        action="store_true",
        help="Fetch from OpenWRT remotes after adding them",
    )
    addre_subp.set_defaults(func=add_remote)
    parsed_args = parser.parse_args(args)
    return parsed_args


def add_remote(args):
    proj_dir = Path(__file__).resolve().parent.parent

    for feed_name in args.feedname:
        if feed_name not in feeds_map:
            raise OpenWrtScriptError(f"Unknown feed name {feed_name}")
        feed_info = feeds_map[feed_name]

        feed_dir = proj_dir.joinpath(feed_info.path)
        add_feed_remote(feed_name, feed_dir, feed_info.openwrt_url, args.fetch)


def git_cmd_wrapper(cmd):
    try:
        ret = subprocess.check_output(cmd, text=True)
    except subprocess.CalledProcessError:
        raise OpenWrtScriptError(f"Git command {cmd} encountered error, exiting")
    logging.debug(ret)
    return ret


def add_feed_remote(feed_name, feed_dir, feed_openwrt_url, fetch):
    if not feed_dir.exists():
        logging.warning(f"Feed directory {feed_dir} doesn't exist, skipping")
        return
    remotes = git_cmd_wrapper(["git", "-C", feed_dir, "remote"])
    remote_exists = False
    for remote_name in remotes.strip().split("\n"):
        url = git_cmd_wrapper(["git", "-C", feed_dir, "config", "get", f"remote.{remote_name}.url"])
        if "://git.openwrt.org/" in url:
            found_name = remote_name
            remote_exists = True
    if remote_exists:
        logging.info(
            f"Nothing to do for feed {feed_name}, {found_name} already exists"
        )
        return

    logging.info(f"Adding openwrt remote for feed {feed_name}")
    add_cmd = ["git", "-C", feed_dir, "remote", "add"]
    if fetch:
        add_cmd.append('-f')
    add_cmd.extend(["openwrt", feed_openwrt_url])
    git_cmd_wrapper(add_cmd)


def main(args):
    logging.basicConfig(level=logging.INFO)
    cli_args = parse_args(args)
    logging.debug(cli_args)

    cli_args.func(cli_args)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except OpenWrtScriptError as e:
        logging.error(e)
        sys.exit(1)
