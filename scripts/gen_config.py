#!/usr/bin/env python3

from os import getenv
from pathlib import Path
from shutil import rmtree, which
from subprocess import run, check_output
from collections import defaultdict
import sys
import yaml
import os

profile_folder = Path(getenv("PROFILES", "./profiles")).absolute()
warnings = []


def die(msg: str):
    """Quit script with error message

    msg (str): Error message to print
    """
    print(msg)
    sys.exit(1)


def usage(code: int = 0):
    """Print script usage

    Args:
        code (int): exit code
    """
    print(
        f"""Usage: {sys.argv[0]} <profile> [options...]

    clean           Remove feeds before setup
    list            List available profiles
    keep-feeds      Do not delete feeds
    help            Print this message
    """
    )
    sys.exit(code)

def print_boards(directory_path):
    # Get a list of .yml files within the "profiles" directory
    yml_files = [f for f in os.listdir(directory_path) if f.endswith(".yml")]

    # Create a dictionary to store "target" and "description" mappings
    target_profile_mapping = defaultdict(list)
    profile_description_mapping = defaultdict(list)

    for file_name in yml_files:
        file_path = os.path.join(directory_path, file_name)
        profile_name, _ = os.path.splitext(file_name)

        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                yaml_data = yaml.safe_load(file)
                # Check if keyword "target" exist in the YAML data
                if "target" in yaml_data:
                    target = yaml_data["target"]
                    description = yaml_data["description"]
                    # Append device to the list associated with target
                    target_profile_mapping[target].append(profile_name)
                    profile_description_mapping[profile_name].append(description)
                else:
                    print(f"\"target\" keyword not found in {file_name}\n")
        except FileNotFoundError as e:
            print(f"Error processing {file_name}: {e}\n")
        except yaml.YAMLError as e:
            print(f"Error parsing {file_name}: {e}\n")

    # Print the different profiles (use the file name) for each target
    sorted_targets = {key: target_profile_mapping[key] for key in sorted(target_profile_mapping)}
    for target in sorted_targets:
        length = len(target) + len("based boards:") + 1
        print(f"{target} based boards:")
        print('-' * length)
        sorted_profile_names = sorted(target_profile_mapping[target])
        for profile_name in sorted_profile_names:
            cursor = "\033[22G"
            desc = profile_description_mapping[profile_name][0]
            print(f"{profile_name}{cursor} : {desc}")
        print()

def process_host_dependency(dependecy: dict, profile: dict):
    print(f"Checking host dependecy {dependecy['name']}")
    found = False
    for w in dependecy["which"]:
        if which(w):
            print(f"-> Found {w}")
            found = True
            break

    if found:
        profile["diffconfig"] += dependecy.get("success_diffconfig", "")
    else:
        if "warning" in dependecy:
            warnings.append(f"Dependecy {dependecy['name']}: {dependecy['warning']}")
        else:
            warnings.append(
                f"Dependecy {dependecy['name']}: Please install {dependecy['which']}"
            )

        if "fallback_diffconfig" in dependecy:
            profile["diffconfig"] += dependecy["fallback_diffconfig"]
        else:
            die("Can't continue without dependency and no `fallback_diffconfig` set")


def load_yaml(fname: str, profile: dict, include=True):
    profile_file = (profile_folder / fname).with_suffix(".yml")

    if not profile_file.is_file():
        die(f"Profile {fname} not found")

    new = yaml.safe_load(profile_file.read_text())
    for n in new:
        if n in {"profile", "target", "subtarget", "external_target", "image"}:
            if profile.get(n):
                die(f"Duplicate tag found {n}")
            profile.update({n: new.get(n)})
        elif n in {"description"}:
            profile["description"].append(new.get(n))
        elif n in {"packages"}:
            profile["packages"].extend(new.get(n))
        elif n in {"diffconfig"}:
            profile["diffconfig"] += new.get(n)
        elif n in {"feeds"}:
            for f in new.get(n):
                if f.get("name", "") == "" or (f.get("uri", "") == "" and f.get("path", "") == ""):
                    die(f"Found bad feed {f}")
                profile["feeds"][f.get("name")] = f
        elif n in {"host_dependecies"}:
            for d in new.get(n):
                process_host_dependency(d, profile)

    if "include" in new and include:
        for i in range(len(new["include"])):
            includeFile = "include" + "/" + new["include"][i]
            profile = load_yaml(includeFile, profile)
    return profile


def clean_tree(keep_feeds: bool):
    print("Cleaning tree")
    rmtree("./tmp", ignore_errors=True)
    rmtree("./packages/feeds/", ignore_errors=True)
    rmtree("./tmp/", ignore_errors=True)
    rmtree(".git/rebase-apply/", ignore_errors=True)
    if Path("./feeds.conf").is_file():
        Path("./feeds.conf").unlink()
    if Path("./.config").is_file():
        Path("./.config").unlink()


def merge_profiles(profiles, include=True):
    profile = {"packages": [], "description": [], "diffconfig": "", "feeds": {}}

    for p in profiles:
        profile = load_yaml(p, profile, include)
    return profile


def setup_feeds(profile, keep_feeds: bool):
    feeds_conf = Path("feeds.conf")

    if not keep_feeds:
        if feeds_conf.is_file():
            feeds_conf.unlink()

    feeds = []
    for p in profile.get("feeds", []):
        try:
            f = profile["feeds"].get(p)
            if all(k in f for k in ("branch", "revision", "path", "tag")):
                die(f"Please specify either a branch, a revision or a path: {f}")
            if "path" in f:
                feeds.append(
                    f'{f.get("method", "src-link")},{f["name"]},{f["path"]}'
                )
            elif "revision" in f:
                feeds.append(
                    f'{f.get("method", "src-git")},{f["name"]},{f["uri"]}^{f.get("revision")}'
                )
            elif "tag" in f:
                feeds.append(
                    f'{f.get("method", "src-git")},{f["name"]},{f["uri"]};{f.get("tag")}'
                )
            else:
                feeds.append(
                    f'{f.get("method", "src-git")},{f["name"]},{f["uri"]};{f.get("branch", "master")}'
                )

        except:
            print(f"Badly configured feed: {f}")

    # generate feeds.conf
    if run(["./scripts/feeds", "setup", "-i", *feeds]).returncode:
        die(f"Error setting up feeds")

    # update packages and lists of feeds in feeds.conf
    if run(["./scripts/feeds", "update", "-g"]).returncode:
        die(f"Error updating feeds")

    for p in profile.get("feeds", []):
        f = profile["feeds"].get(p)
        feed = f.get("name")
        if run(
            # install all packages from the specified feed
            ["./scripts/feeds", "install", "-a", "-f", "-p", f.get("name")]
        ).returncode:
            die(f"Error installing {feed}")
        # TODO! test this part together with feeds.conf.io that has --force
        #if run(
        #    # override packages from the openwrt_core
        #    ["./scripts/feeds", "install", "-a", "-f", "-p", "openwrt_core"]
        #).returncode:
            die(f"Error installing {feed}")

    packages = ["./scripts/feeds", "install" ]
    for package in profile.get("packages", []):
        packages.append(package)
    if len(packages) > 2:
        if run(packages).returncode:
            die(f"Error installing packages")

    if profile.get("external_target", False):
        if run(["./scripts/feeds", "install", profile["target"]]).returncode:
            die(f"Error installing external target {profile['target']}")


def generate_config(profile):
    config_output = f"""CONFIG_TARGET_{profile["target"]}=y
CONFIG_TARGET_{profile["target"]}_{profile["subtarget"]}=y
CONFIG_DEFAULT_TARGET_{profile["target"]}_{profile["subtarget"]}=y
CONFIG_TARGET_DEVICE_{profile["target"]}_{profile["subtarget"]}_DEVICE_{profile["profile"]}=y
CONFIG_TARGET_DEVICE_PACKAGES_{profile["target"]}_{profile["subtarget"]}_DEVICE_{profile["profile"]}=""
CONFIG_VERSION_PRODUCT="{profile["profile"]}"
"""

    iowrt_version = check_output("git describe --always --dirty --tags --match '[0-9].*.*' --match '[0-9][0-9].*.*' | tr 'A-Z' 'a-z'", shell=True, text=True).strip()
    config_output += f"CONFIG_TARGET_VERSION=\"{iowrt_version}\"\n"
    config_output += f"CONFIG_VERSION_CODE=\"{iowrt_version}\"\n"

    for package in profile.get("packages", []):
        print(f"Add package to .config: {package}")
        config_output += f"CONFIG_PACKAGE_{package}=y\n"

    config_output += f"{profile.get('diffconfig', '')}"

    Path(".config").write_text(config_output)
    print("Configuration written to .config")

if __name__ == "__main__":
    keep_feeds = False

    if "list" in sys.argv:
        print_boards("profiles")
        quit(0)

    if "help" in sys.argv:
        usage()

    if len(sys.argv) < 2:
        usage(1)

    if "clean" in sys.argv:
        clean_tree()
        print("Tree is now clean")
        quit(0)

    if "recovery" in sys.argv:
        profile = merge_profiles([ "ucentral-recovery", sys.argv[1] ], False)
    elif "keep-feeds" in sys.argv:
        profile = merge_profiles(sys.argv[2:])
        keep_feeds = True
    else:
        profile = merge_profiles(sys.argv[1:])

    if keep_feeds:
      print("keep-feeds given, skipping rm -rf feeds/ package/feeds")
    else:
      if run(["rm", "-rf", "feeds/", "package/feeds"]).returncode:
          die("Failed to delete old feeds")

    print("Using the following profiles:")
    for d in profile.get("description"):
        print(f" - {d}")

    clean_tree(keep_feeds)
    setup_feeds(profile, keep_feeds)
    generate_config(profile)
    run(["rm", "-rf", "tmp/"])
    print("Running make defconfig")
    if run(["make", "defconfig"]).returncode:
        die(f"Error running make defconfig")
    if profile["image"]:
        Path("tmp/image-file").write_text(profile["image"])

    print("#########################\n" * 3)
    print("\n".join(warnings))
    print("#########################\n" * 3)
