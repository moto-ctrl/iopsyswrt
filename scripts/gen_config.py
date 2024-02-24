#!/usr/bin/env python3
#"""
#The script uses profiles in the profile directory in order to create a
#.config for the indicated target.
#"""

from os import getenv, listdir, path, makedirs
from pathlib import Path
from shutil import rmtree, which
from subprocess import run, check_output, PIPE, CalledProcessError
from collections import defaultdict
import sys
import yaml
import textwrap
import argparse
import datetime
import shutil

# Path to profiles
profile_folder = Path(getenv("PROFILES", "./feeds/profiles")).absolute()

# Debug setting
warnings = []
DEBUG = False

# Timestamp for log-files
current_time = datetime.datetime.now()
# Create a timestamp string in a specific format (e.g., ISO 8601 format)
timestamp = current_time.strftime("%Y-%m-%d_%H-%M-%S")

# Define log files using timestamp
LOG_DIR = "./logs"
LOG_NAME = "genconfig_log"
log_stdout_file = f"{LOG_DIR}/{LOG_NAME}_stdout_{timestamp}.log"
log_stderr_file = f"{LOG_DIR}/{LOG_NAME}_stderr_{timestamp}.log"

def die(msg: str):
    """Quit script with error message

    msg (str): Error message to print
    """
    print(msg)
    sys.exit(1)

def run_command(command):
    try:
        res = run(command, stdout=PIPE, stderr=PIPE, text=True, check=True)
    except CalledProcessError as e:
        print(e.stderr, file=sys.stderr)
        raise

    if DEBUG:
        try:
            makedirs(LOG_DIR, exist_ok = True)
        except OSError:
            print(f"Cannot create {LOG_DIR} directory")

        with open(log_stdout_file, "w", encoding="utf-8") as stdout_arg:
            stdout_arg.write(res.stdout)
        with open(log_stderr_file, "w", encoding="utf-8") as stderr_arg:
            stderr_arg.write(res.stderr)

    return res

def is_git_ssh_dir():
    """Function checking if remote git is in ssh mode"""
    result = run_command(['git', 'remote', '-v'])
    if result.returncode:
        die("Error checking git remote")

    output = result.stdout
    for line in output.splitlines():
        if 'git@' in line or 'ssh://' in line:
            return True
    return False

def delete_log():
    # Create a Path object for the log directory
    log_directory = Path(LOG_DIR)
    pattern =f"{LOG_NAME}*.log"

    # Use rglob to find all log files matching the pattern
    log_files = list(log_directory.glob(pattern))

    # Delete each matching log file
    for log_file in log_files:
        log_file.unlink()

def clean_tree():
    #print("Cleaning tree")
    rmtree("./tmp", ignore_errors=True)
    rmtree("./packages/feeds/", ignore_errors=True)
    rmtree("./tmp/", ignore_errors=True)
    rmtree(".git/rebase-apply/", ignore_errors=True)
    if Path("./feeds.conf").is_file():
        Path("./feeds.conf").unlink()
    if Path("./.config").is_file():
        Path("./.config").unlink()

def count_err():
    # Initialize a counter for occurrences
    warn = 0
    err = 0

    # Open the file, read line-by-line, count occurrences
    with open(log_stderr_file, 'r', encoding="utf-8") as file:
        for line in file:
            warn += line.lower().count("warning")
            err += line.lower().count("error")
    return warn, err

def process_host_dependency(dependency: dict, profile: dict):
    print(f"Checking host dependency {dependency['name']}")
    found = False
    for w in dependency["which"]:
        if which(w):
            print(f"-> Found {w}")
            found = True
            break

    if found:
        profile["diffconfig"] += dependency.get("success_diffconfig", "")
    else:
        if "warning" in dependency:
            warnings.append(f"dependency {dependency['name']}: {dependency['warning']}")
        else:
            warnings.append(
                f"dependency {dependency['name']}: Please install {dependency['which']}"
            )

        if "fallback_diffconfig" in dependency:
            profile["diffconfig"] += dependency["fallback_diffconfig"]
        else:
            die("Can't continue without dependency and no `fallback_diffconfig` set")

def setup_feeds(profile):
    #print("Setup feeds")
    feeds_conf = Path("feeds.conf")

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
                    f'{f.get("method", "src-link")},'
                    f'{f["name"]},{f["path"]}'
                )
            elif "revision" in f:
                feeds.append(
                    f'{f.get("method", "src-git")},'
                    f'{f["name"]},{f["uri"]}^{f.get("revision")}'
                )
            elif "tag" in f:
                feeds.append(
                    f'{f.get("method", "src-git")},'
                    f'{f["name"]},{f["uri"]};{f.get("tag")}'
                )
            else:
                feeds.append(
                    f'{f.get("method", "src-git")},'
                    f'{f["name"]},{f["uri"]};{f.get("branch", "master")}'
                )

        except:
            print(f"Badly configured feed: {f}")

    # generate feeds.conf
    setup_feeds = ["./scripts/feeds", "setup", "-i", *feeds]
    try:
        result = run(setup_feeds, stdout=PIPE, stderr=PIPE, text=True)
    except CalledProcessError as e:
        print(e.stderr, file=sys.stderr)
        raise

    if result.returncode:
        die("Error setting up feeds")

def find_feed_directories():
    try:
        with open("target/linux/feed-devices/feed-devices-list.mk", "w") as dev_list_file:
            dev_list_file.write("# DO NOT EDIT. Autogenerated file by scripts/gen-config.py\n")
            dev_list_file.write("FEED_DEVICES_DIRS:=\n")
            find_cmd = "find feeds -type f -name .is-feed-devices-dir "\
                        "-printf 'FEED_DEVICES_DIRS+=$(TOPDIR)/%h\n'"
            try:
                result = run(find_cmd, shell=True, stdout=PIPE, text=True)
            except CalledProcessError as e:
                print(e.stderr, file=sys.stderr)
                raise
            dev_list_file.write(result.stdout)
    except Exception as e:
        print(f"An error occurred when opening target/linux/feed-devices/feed-devices-list.mk: {e}")

def handle_list_command(mfr_list):
    if mfr_list[0] != "all":
        associated_mfr = {
            "qualcomm": ["ipq53xx", "ipq95xx"]
        }
        known_string_pos = -1
        for i, string in enumerate(mfr_list):
            if string in associated_mfr:
                known_string_pos = i
                break
        # Check if the known string was found and translate it
        if known_string_pos >= 0:
            translated_string = associated_mfr[mfr_list[known_string_pos]]
            mfr_list = (
                        mfr_list[:known_string_pos] +
                        translated_string +
                        mfr_list[known_string_pos + 1 :]
            )
    print_devices(mfr_list)

def handle_search(device):
    # Get a list of .yml files within the "profiles" directory
    yml_files = [f for f in listdir(profile_folder) if f.endswith(".yml")]
    devices = []
    for file_name in yml_files:
        profile_name, _ = path.splitext(file_name)
        devices.append(profile_name)

    matching_entries = sorted([string for string in devices if device in string])
    count = len(matching_entries)
    if count == 0:
        print("No matching devices found")
    elif count == 1:
        print("Matching device is:")
    else:
        print("Matching devices are:")
    for device in matching_entries:
        print(f"{device}")


def print_devices(mfr_list):
    # Get a list of .yml files within the "profiles" directory
    yml_files = [f for f in listdir(profile_folder) if f.endswith(".yml")]

    # Create dictionaries to store "target" and "description" mappings
    target_profile_mapping = defaultdict(list)
    profile_description_mapping = defaultdict(list)

    for file_name in yml_files:
        file_path = path.join(profile_folder, file_name)
        profile_name, _ = path.splitext(file_name)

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

    # Sort the different profiles based on target (manufacturer)
    sorted_targets = {key: target_profile_mapping[key] for key in sorted(target_profile_mapping)}
    if mfr_list != "all":
        #only display a reduced set of manufacturers
        sorted_targets = {key: sorted_targets[key] for key in mfr_list if key in sorted_targets}

    for target in sorted_targets:
        length = len(target) + len("based devices:") + 1
        print(f"{target} based devices:")
        print('-' * length)
        sorted_profile_names = sorted(target_profile_mapping[target])
        for profile_name in sorted_profile_names:
            desc = profile_description_mapping[profile_name][0]
            output = f"{profile_name}{' ' * (30 - len(profile_name))}: {desc}"
            print(output)
        print()

def load_yaml(fname: str, profile: dict, inc=True):
    profile_file = (profile_folder / fname).with_suffix(".yml")
    if not profile_file.is_file():
        die(f"Profile {fname} not found")

    new = yaml.safe_load(profile_file.read_text())

    if new is None:
        return profile

    for n in new: #iterate through the keys in the created dictionary "new"
        if n in {"target", "subtarget"}:
            # check that we have the same target and subtarget
            # this must be the case when building for similar devices
            if profile.get(n):
                if n == "target":
                    if new.get(n) != profile["target"]:
                        die(f"Targets must be the same, now it is: "
                            f"{profile['target']} vs {new.get(n)}")
                elif n == "subtarget":
                    if new.get(n) != profile["subtarget"]:
                        die(f"Subargets must be the same, now it is: "
                            f"{profile['subtarget']} vs {new.get(n)}")
            profile.update({n: new.get(n)})
        elif n in {"devices"}:
            profile["devices"].extend(new.get(n))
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

    if "include" in new and inc:
        for i in range(len(new["include"])):
            include_file = (
                path.join(profile_folder, path.dirname(fname),
                          new['include'][i]) + ".yml"
            )
            if path.exists(include_file):
                include_data = load_yaml(include_file, profile, inc)
                new.update(include_data)
            else:
                print(f"Warning: Include file '{include_file}' not found.")
    return profile

def merge_profiles(profiles, include=True):
    profile = {"devices": [], "packages": [], "description": [], "diffconfig": "", "feeds": {}}

    for p in profiles:
        profile = load_yaml(p, profile, include)
    return profile

def update_and_install_packages(profile, keep_feeds):
    # update packages and lists of feeds in feeds.conf
    print("Update and install packages")
    if not keep_feeds:
        update_feeds = ["./scripts/feeds", "update"]

        if is_git_ssh_dir():
            update_feeds.insert(2, '-g')

        result = run_command(update_feeds)
        if result.returncode:
            die("Error updating feeds")

    find_feed_directories()

    # install packages from feeds defined in profiles/
    for p in profile.get("feeds", []):
        f = profile["feeds"].get(p)
        feed_name = f.get("name")
        install_feed = ["./scripts/feeds", "install", "-a", "-f", "-p", feed_name]
        result = run_command(install_feed)
        if result.returncode:
            die(f"Error installing {feed_name}")

    # install targets from ./feeds/targets/*
    for target in listdir("./feeds/targets"):
        target_path = path.join("./feeds/targets", target)

        if path.isdir(target_path):
            install_feed = ["./scripts/feeds", 'install', '-f', '-p', 'targets', target]
            result = run_command(install_feed)
            if result.returncode:
                die(f"Failed to install target {target}")

    packages = ["./scripts/feeds", "install", "-a"]
    # -a = "Install all packages from all feeds"
    # because DEVICE_PACKAGES are not known at this point
    # DEVICE_PACKAGES are handled by "make defconfig" below
    for package in profile.get("packages", []):
        packages.append(package)

    if len(packages) > 3:
        result = run_command(packages)
        if result.returncode:
            die("Error installing packages")

    try:
        if profile.get("external_target", False):
            if run(["./scripts/feeds", "install", profile["target"]]).returncode:
                die(f"Error installing external target {profile['target']}")
    except CalledProcessError as e:
        print(e.stderr, file=sys.stderr)
        raise

def create_device_config(profile):
    config_output = ""
    for device in profile["devices"]:
        config_output += textwrap.dedent(f"""\
            CONFIG_TARGET_DEVICE_{profile["target"]}_{profile["subtarget"]}_DEVICE_{device}=y
            CONFIG_TARGET_DEVICE_PACKAGES_{profile["target"]}_{profile["subtarget"]}_DEVICE_{device}=""
            CONFIG_VERSION_PRODUCT="{device}"
        """)
    #when building for multiple devices, target and subtarget must be the same
    #so we only add below once
    config_output += textwrap.dedent(f"""\
        CONFIG_TARGET_{profile["target"]}=y
        CONFIG_TARGET_{profile["target"]}_{profile["subtarget"]}=y
        CONFIG_DEFAULT_TARGET_{profile["target"]}_{profile["subtarget"]}=y
    """)
    return config_output

def create_package_config(profile, config_output, version, version_suffix):
    if version:
        # user supplied version will be used
        ver = version
    else:
        # git version will be used
        ver = (
            check_output("git describe --always --dirty --tags "
                        "--match '[0-9].*.*' --match '[0-9][0-9].*.*' | tr 'A-Z' 'a-z'",
                        shell=True, text=True).strip()
        )

    if version_suffix:
        ver = ver + "-" + version_suffix
    config_output += f"CONFIG_TARGET_VERSION=\"{ver}\"\n"
    config_output += f"CONFIG_VERSION_CODE=\"{ver}\"\n"

    if is_git_ssh_dir():
        # Rewrite url to clone with ssh instead of http
        config_output += "CONFIG_GITMIRROR_REWRITE=y\n"

    for package in profile.get("packages", []):
        config_output += f"CONFIG_PACKAGE_{package}=y\n"

    config_output += f"{profile.get('diffconfig', '')}"

    Path(".config").write_text(config_output)
    print("Configuration written to .config")

def parse_command_line():
    parser = argparse.ArgumentParser(
                prog = './iop genconfig',
                description = "Generates a .config for given profile",
                epilog='Example: ./iop genconfig bananapi_bpi-r3'
    )
    group = parser.add_mutually_exclusive_group()
    parser.add_argument("profiles", nargs="*", type=str, help="specify the profile to generate")
    parser.add_argument("-c", "--clean", action="store_true", help="clean old log files", dest="clean")
    parser.add_argument("-d", "--debug", action="store_true", help="add debug info to log files", dest="debug")
    parser.add_argument("-k", "--keep", action="store_true", help="keep the current feeds", dest="keep")
    parser.add_argument("--version", type=str, help="Version string in image name", dest="version")
    parser.add_argument("--version-suffix", type=str, help="Version suffix string in image name", dest="version_suffix")
    #Use mutually exclusive group for -l, -p and -s options
    group.add_argument(
        "-l",
        "--list",
        nargs='?',
        action="append",
        type=str,
        metavar="target",
        help="list devices based on target",
        dest="list"
    )
    group.add_argument(
        "-p",
        "--profile",
        action="append",
        type=str,
        metavar="profile",
        help="use profile when generating configuration",
        dest="profile_arg"
    )
    group.add_argument(
        "-s",
        "--search",
        type=str,
        metavar="string",
        help="list device(s) by pattern",
        dest="search"
    )

    args = parser.parse_args()

    global DEBUG

    # update (or not) so that correct revision of feeds/profiles is used
    update_feeds_profiles(args.keep)

    if args.debug:
        DEBUG = True

    if args.clean:
        delete_log()
        quit(0)

    if args.list:
        if args.list == [None]:
            args.list = "all"
        handle_list_command(args.list)
        quit(0)

    if args.search:
        handle_search(args.search)
        quit(0)

    profiles = args.profiles or args.profile_arg
    if profiles:
        profile = merge_profiles(profiles)
        return profile, args
    else:
        return None, args

def update_feeds_profiles(keep_profiles):
    # TODO: add check here whether git -C feeds/profiles rev-parse HEAD matches feeds.conf.io
    if not keep_profiles:
        print("Updating profiles feed...")
        shutil.copy("feeds.conf.io", "feeds.conf")
        update_feeds = ["./scripts/feeds", "update", "profiles"]

        if is_git_ssh_dir():
            update_feeds.insert(2, '-g')

        if run_command(update_feeds).returncode != 0:
            raise RuntimeError("Failed updating feed repo for profiles feed")


#### main ####
if __name__ == "__main__":
    profile, args = parse_command_line()

    if profile is None:
        print("Please specify one or more profiles")
        quit(0)

    try:
        if run(["rm", "-rf", "package/feeds"]).returncode:
            die("Failed to delete old feeds")
    except CalledProcessError as e:
        print(e.stderr, file=sys.stderr)
        raise

    print("Using the following profiles:")
    for d in profile.get("description"):
        print(f" - {d}")

    clean_tree()
    setup_feeds(profile)
    update_and_install_packages(profile, args.keep)
    config_output = create_device_config(profile)
    create_package_config(profile, config_output, args.version, args.version_suffix)

    print("Running make defconfig")
    make_defconfig = ["make", "defconfig"]
    result = run_command(make_defconfig)
    if result.returncode:
        die("Error running make defconfig")
    if "image" in profile:
        if profile["image"]:
            Path("tmp/image-file").write_text(profile["image"])

    if DEBUG:
        errors = count_err()
        #print("#########################\n" * 3)
        print(f"# Warnings and errors in: {log_stderr_file}")
        print(f"# Warnings = {errors[0]}")
        print(f"# Errors = {errors[1]}")
        #print("\n".join(warnings))
        #print("#########################\n" * 3)
