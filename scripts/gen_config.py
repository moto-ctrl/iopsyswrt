#!/usr/bin/env python3
"""
The script uses profiles in the profile directory in order to create a
.config for the indicated target.

The variable profile is of type dictionary and holds the different keys.
This variable is heavily used throughout the code.
"""
import itertools
from os import getenv, makedirs
from pathlib import Path
from shutil import rmtree, which, copy
from subprocess import run, check_output, PIPE, CalledProcessError
from collections import defaultdict
import re
import sys
import textwrap
import argparse
import datetime
import yaml

# Path to profiles
# Get the PROFILES environment variable; if it's None or empty, use a default string
profile_paths = getenv("PROFILES", "./feeds/profiles,profiles")
profile_folders = [path.strip() for path in profile_paths.split(',')]
FEEDS_CONF = Path("feeds.conf")
FEEDS_CONF_IO = Path("feeds.conf.io")

# Path to feed-devices-list.mk
feed_devices_list_file = Path(("./target/linux/feed-devices/feed-devices-list.mk")).absolute()

# Debug setting
warnings = []
DEBUG = False

# git --dirty usage setting
DIRTY = True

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
    res = run_command(['git', 'remote', '-v'])
    if res.returncode:
        die("Error checking git remote")

    output = res.stdout
    for line in output.splitlines():
        if 'git@' in line or 'ssh://' in line:
            return True
    return False

def delete_log():
    """Delete all log files"""
    # Create a Path object for the log directory
    log_directory = Path(LOG_DIR)
    pattern =f"{LOG_NAME}*.log"

    # Use rglob to find all log files matching the pattern
    log_files = list(log_directory.glob(pattern))

    # Delete each matching log file
    for log_file in log_files:
        log_file.unlink()

def clean_tree():
    """Clean the tree"""
    rmtree("./packages/feeds/", ignore_errors=True)
    rmtree("./tmp/", ignore_errors=True)
    rmtree(".git/rebase-apply/", ignore_errors=True)
    if FEEDS_CONF.is_file():
        FEEDS_CONF.unlink()
    if Path("./.config").is_file():
        Path("./.config").unlink()

def count_err():
    """Count the number of errors and warnings in the log files"""
    warn = 0
    err = 0

    # Open the file, read line-by-line, count occurrences
    with open(log_stderr_file, 'r', encoding="utf-8") as file:
        for line in file:
            lower_line = line.lower()
            warn += lower_line.count("warning")
            err += lower_line.count("error")
    return warn, err

def process_host_dependency(dependency: dict, profile: dict):
    """Check dependency"""
    print(f"Checking host dependency {dependency['name']}")
    found = False
    for w in dependency["which"]:
        if which(w):
            print(f"-> Found {w}")
            found = True
            break

    diffconfig_list = []
    if found:
        diffconfig_list.append(dependency.get("success_diffconfig", ""))
    else:
        if "warning" in dependency:
            warnings.append(f"dependency {dependency['name']}: {dependency['warning']}")
        else:
            warnings.append(
                f"dependency {dependency['name']}: Please install {dependency['which']}"
            )

        if "fallback_diffconfig" in dependency:
            diffconfig_list.append(dependency["fallback_diffconfig"])
        else:
            die("Can't continue without dependency and no `fallback_diffconfig` set")
    profile["diffconfig"] += "".join(diffconfig_list)

def setup_feeds(profile):
    """Setup feeds"""
    if FEEDS_CONF.is_file():
        FEEDS_CONF.unlink()

    feeds = []
    for p in profile.get("feeds", []):
        try:
            feed = profile["feeds"].get(p)
            if not any(k in feed for k in ("revision", "path", "tag", "branch")):
                raise ValueError(f"Please specify either a revision, a path, a tag or a branch: {feed}")

            if "revision" in feed:
                feeds.append(
                    f'{feed.get("method", "src-git-full")},'
                    f'{feed["name"]},{feed["uri"]}^{feed.get("revision")}'
                )
            elif "path" in feed:
                feeds.append(
                    f'{feed.get("method", "src-link")},'
                    f'{feed["name"]},{feed["path"]}'
                )
            elif "tag" in feed:
                feeds.append(
                    f'{feed.get("method", "src-git-full")},'
                    f'{feed["name"]},{feed["uri"]};{feed.get("tag")}'
                )
            else:
                feeds.append(
                    f'{feed.get("method", "src-git-full")},'
                    f'{feed["name"]},{feed["uri"]};{feed.get("branch", "master")}'
                )

        except Exception as e:
            print(f"Badly configured feed in: {p}: {e}")

    # generate feeds.conf
    setup_feeds_cmd = ["./scripts/feeds", "setup", "-i", *feeds]
    res = run_command(setup_feeds_cmd)
    if res.returncode:
        die("Error setting up feeds")

def find_feed_directories(feeds, feed_list_file):
    """
    Generate file containing a Makefile variable containing list of directories with custom devices.
    These directories contain Makefile fragments that are included from image-Makefiles to
    define additional Device/foo definitions that are meant to be kept secret by being
    delivered via a feed that is not open-source.
    """
    # Recursively find all directories with '.is-feed-devices-dir' files in active feeds
    feed_dirs = [Path('feeds') / feed["name"] for feed in feeds]
    devices_dir_markers = list(itertools.chain(*[fd.rglob('.is-feed-devices-dir') for fd in feed_dirs]))
    devices_dirs = [m.parent for m in devices_dir_markers]

    try:
        # Open the file where the directories will be listed
        with open(feed_list_file, "w", encoding="utf-8") as dev_list_file:
            dev_list_file.write("# DO NOT EDIT. Autogenerated file by scripts/gen-config.py\n")
            dev_list_file.write("FEED_DEVICES_DIRS:=\n")
            print(*[f"FEED_DEVICES_DIRS+=$(TOPDIR)/{d}" for d in devices_dirs], sep="\n", file=dev_list_file)

    except Exception as e:
        print(f"An error occurred when writing {feed_devices_list_file}: {e}")
        raise

def handle_list_command(mfr_list):
    """List devices"""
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
            mfr_list = mfr_list[:known_string_pos]
            mfr_list.extend(translated_string)
            mfr_list.extend(mfr_list[known_string_pos + 1 :])
    print_devices(mfr_list)

def handle_search(device):
    """List devices having the given string"""

    # Get a list of .yml files within the "profile_folders" directories
    yml_files = [file for folder in profile_folders for file in Path(folder).glob('*.yml')]
    devices = [f.stem for f in yml_files]

    matching_entries = sorted([string for string in devices if device in string])
    count = len(matching_entries)
    if count == 0:
        print("No matching devices found")
    elif count == 1:
        print("Matching device is:")
    else:
        print("Matching devices are:")
    for dev in matching_entries:
        print(f"{dev}")


def print_devices(mfr_list):
    """Print devices"""
    # Create dictionaries to store "target" and "description" mappings
    target_profile_mapping = defaultdict(list)
    profile_description_mapping = defaultdict(list)
    yml_files = []

    # Get a list of .yml files from within the "profile_folders" directories
    for folder in profile_folders:
        profile_map = Path(folder)
        yml_files += list(profile_map.glob('*.yml'))

        for file_path in yml_files:
            profile_name = file_path.stem

            try:
                yaml_data = yaml.safe_load(file_path.read_text(encoding='utf-8'))
                desc = yaml_data.get("description", "No description")
                # Use "generic" as default if "target" is missing
                target = yaml_data.get("target", "generic")
                target_profile_mapping[target].append(profile_name)
                profile_description_mapping[profile_name].append(desc)
            except FileNotFoundError as e:
                print(f"Error processing {file_path.name}: {e}\n")
            except yaml.YAMLError as e:
                print(f"Error parsing {file_path.name}: {e}\n")
        yml_files.clear()

    # Ensures "generic" comes first if present
    sorted_keys = sorted(target_profile_mapping, key=lambda k: (k != "generic", k))
    if mfr_list != "all":
        sorted_targets = {key: target_profile_mapping[key] for key in mfr_list if key in sorted_keys}
    else:
        sorted_targets = {key: target_profile_mapping[key] for key in sorted_keys}

    for target in sorted_targets:
        label = "profiles:" if target == "generic" else "based devices:"
        print(f"{target} {label}")
        length = len(target) + len(label) + 1
        print('-' * length)
        sorted_profile_names = sorted(target_profile_mapping[target])
        for profile_name in sorted_profile_names:
            desc = profile_description_mapping[profile_name][0]
            print(f"{profile_name}{' ' * (30 - len(profile_name))}: {desc}")
        print()

def handle_target(new, profile):
    # check that we have the same target
    # this must be the case when building for similar devices
    if new.get("target") != profile.get("target", new.get("target")):
        err_msg = (f"Targets must be the same, now it is: "
                f"{profile.get('target')} vs {new.get('target')}")
        die(err_msg)
    profile["target"] = new["target"]

def handle_subtarget(new, profile):
    # check that we have the same subtarget
    # this must be the case when building for similar devices
    if new.get("subtarget") != profile.get("subtarget", new.get("subtarget")):
        err_msg = (f"Subtargets must be the same, now it is: "
                f"{profile.get('subtarget')} vs {new.get('subtarget')}")
        die(err_msg)
    profile["subtarget"] = new["subtarget"]

def handle_devices(new, profile):
    profile["devices"].extend(new.get("devices"))

def handle_description(new, profile):
    profile["description"].append(new.get("description"))

def handle_packages(new, profile):
    profile["packages"].extend(new.get("packages"))

def handle_diffconfig(new, profile, yml_file):
    profile["diffconfig"] += f"\n# BEGIN diffconfig from: {yml_file}\n"
    profile["diffconfig"] += new.get("diffconfig", "") or ""
    profile["diffconfig"] += f"\n# END diffconfig from: {yml_file}\n"

def handle_feeds(new, profile):
    for f in new.get("feeds"):
        if f.get("name", "") == "" or (f.get("uri", "") == "" and f.get("path", "") == ""):
            die(f"Found bad feed {f}")
        profile["feeds"][f.get("name")] = f

def handle_host_dependencies(new, profile):
    for d in new.get("host_dependencies"):
        process_host_dependency(d, profile)

def handle_include(new, profile, yml_file, included_files):
    if included_files is None:
        included_files = set()

    if "include" in new:
        for include_item in new["include"]:
            include_file = yml_file.parent / (include_item + ".yml")
            include_filename = Path(include_item).stem + ".yml"
            if include_filename in included_files:
                print(f"Warning, already included:\n'{include_filename}'")
                continue
            if include_file.is_file():
                # mark this file as included (not to be included again)
                included_files.add(include_filename)
                # merge included file into profile
                load_yaml(include_file, profile, included_files)
            else:
                die(f"Error: Include file '{include_file}' not found.")

def handle_external_target(new, profile):
    """no functionality yet"""
    pass

def load_yaml(yml_file: Path, profile: dict, included_files=None):
    """Load a yaml file and merge its contents into the profile dictionary"""

    yaml_handler_map = {
        "target": handle_target,
        "subtarget": handle_subtarget,
        "devices": handle_devices,
        "description": handle_description,
        "packages": handle_packages,
        "diffconfig": handle_diffconfig,
        "feeds": handle_feeds,
        "host_dependencies": handle_host_dependencies,
        "include": handle_include,
        "external_target": handle_external_target
    }

    new = yaml.safe_load(yml_file.read_text())

    if new is None:
        return profile

    # iterate through the keys in a copy of the created dictionary "new"
    for key in new.copy():
        handler = yaml_handler_map.get(key)
        if handler:
            if key == "include":
                handler(new, profile, yml_file, included_files)
            elif key == "diffconfig":
                handler(new, profile, yml_file)
            else:
                handler(new, profile)
        else:
            die(f"Unknown keyword {key} in {yml_file}")

    return profile

def merge_profiles(profiles):
    profile = {"devices": [], "packages": [], "description": [], "diffconfig": "", "feeds": {}}
    for profile_name in profiles:
        profile_loaded = False

        for folder in profile_folders:
            profile_folder = Path(folder)
            profile_filename = (profile_folder / profile_name).with_suffix(".yml")

            if profile_filename.exists():
                profile = load_yaml(profile_filename, profile)
                profile_loaded = True
                break

        # If profile wasn't loaded, fail immediately
        if not profile_loaded:
            die(f"Error: Profile '{profile_name}' not found in any of the profile directories: {', '.join(profile_folders)}")

    return profile

def update_and_install_packages(profile, keep_feeds):
    # update packages and lists of feeds in feeds.conf
    print("Update and install packages")
    update_feeds = ["./scripts/feeds", "update"]

    if keep_feeds:
        update_feeds.insert(2, '-i')
    elif is_git_ssh_dir():
        update_feeds.insert(2, '-g')

    res = run_command(update_feeds)
    if res.returncode:
        die("Error updating feeds")

    feeds = profile.get("feeds", {}).values()
    find_feed_directories(feeds, feed_devices_list_file)

    # install packages from feeds defined in profiles/
    for p in profile.get("feeds", []):
        f = profile["feeds"].get(p)
        feed_name = f.get("name")
        install_feed = ["./scripts/feeds", "install", "-a", "-f", "-p", feed_name]
        res = run_command(install_feed)
        if res.returncode:
            die(f"Error installing {feed_name}")

        t = profile.get("target")

    # install the specific target feed into ./feeds/targets/*
    install_feed = ["./scripts/feeds", 'install', '-f', '-p', 'targets', profile["target"]]
    res = run_command(install_feed)
    if res.returncode:
        die(f"Failed to install target {profile['target']}")

    packages = ["./scripts/feeds", "install", "-a"]
    # -a = "Install all packages from all feeds"
    # because DEVICE_PACKAGES are not known at this point
    # DEVICE_PACKAGES are handled by "make defconfig" below
    for package in profile.get("packages", []):
        packages.append(package)

    if len(packages) > 3:
        res = run_command(packages)
        if res.returncode:
            die("Error installing packages")

    if profile.get("external_target", False):
        install_target = ["./scripts/feeds", "install", profile["target"]]
        res = run_command(install_target)
        if res.returncode:
            die(f"Error installing external target {profile['target']}")

def create_device_config(profile):
    config_addition = []
    target = profile["target"]
    subtarget = profile["subtarget"]

    for device in profile["devices"]:
        config_addition.append(textwrap.dedent(f"""\
            CONFIG_TARGET_DEVICE_{target}_{subtarget}_DEVICE_{device}=y
            CONFIG_TARGET_DEVICE_PACKAGES_{target}_{subtarget}_DEVICE_{device}=""
        """))
    #when building for multiple devices, target and subtarget must be the same
    #so we only add below once
    config_addition.append(textwrap.dedent(f"""\
        CONFIG_TARGET_{target}=y
        CONFIG_TARGET_{target}_{subtarget}=y
        CONFIG_DEFAULT_TARGET_{target}_{subtarget}=y
    """))
    #add CONFIG_VERSION_PRODUCT when there is one and only one device
    if len(profile["devices"]) == 1:
        config_addition.append(f'CONFIG_VERSION_PRODUCT="{device}"\n')
    return "".join(config_addition)

def create_package_config(profile, cfg_output, version, version_suffix, version_omci):
    cfg_output = [cfg_output]
    if version:
        # user supplied version will be used
        ver = version
    else:
        # git version will be used
        gitver_cmd = "git describe --always --tags --match '[0-9].*.*' --match '[0-9][0-9].*.*'"
        if DIRTY:
            gitver_cmd += " --dirty"
        gitver_cmd += " | tr 'A-Z' 'a-z'"
        ver = check_output(gitver_cmd, shell=True, text=True).strip()

    if version_suffix:
        ver = ver + "-" + version_suffix
    cfg_output.append(f"CONFIG_VERSION_CODE=\"{ver}\"\n")

    if version_omci:
        cfg_output.append(f"CONFIG_VERSION_OMCI=\"{version_omci}\"\n")

    if is_git_ssh_dir():
        # Rewrite url to clone with ssh instead of http
        cfg_output.append("CONFIG_GITMIRROR_REWRITE=y\n")

    for package in profile.get("packages", []):
        cfg_output.append(f"CONFIG_PACKAGE_{package}=y\n")

    # add diffconfig content, ensuring it ends with a newline
    diff_config = profile.get('diffconfig', '').strip()
    if diff_config:
        cfg_output.append(f"{diff_config}\n")

    Path(".config").write_text("\n".join(cfg_output), encoding="utf-8")
    print("Configuration written to .config")

def parse_command_line():
    parser = argparse.ArgumentParser(
                prog = './iop genconfig',
                formatter_class=argparse.RawDescriptionHelpFormatter,
                description = "Generates a .config for given profile",
                epilog =
"""
Example:
./iop genconfig bananapi_bpi-r3
or
scripts/gen_config bananapi_bpi-r3
"""

    )
    group = parser.add_mutually_exclusive_group()
    parser.add_argument(
        "profiles",
        nargs="*",
        type=str,
        help="specify the profile to generate"
    )
    parser.add_argument(
        "-c",
        "--clean",
        action="store_true",
        help="clean old log files",
        dest="clean"
    )
    parser.add_argument(
        "-d",
        "--debug",
        action="store_true",
        help="add debug info to log files",
        dest="debug"
        )
    parser.add_argument(
        "-k",
        "--keep-feeds",
        action="store_true",
        help="keep the current feeds",
        dest="keep"
    )

    parser.add_argument(
        "-D",
        "--no-dirty",
        action="store_true",
        help="ignore dirty tree",
        dest="no_dirty"
    )

    parser.add_argument(
        "--version",
        type=str,
        help="version string in image name",
        dest="version"
    )

    parser.add_argument(
        "--version-suffix",
        type=str,
        help="version suffix string in image name",
        dest="version_suffix"
    )

    parser.add_argument(
        "--version-omci",
        type=str,
        help="Image version used for PON OMCI",
        dest="version_omci"
    )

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

    if args.debug:
        DEBUG = True

    if args.clean:
        delete_log()
        sys.exit(0)

    # update (or not) so that correct revision of feeds/profiles is used
    if not args.keep:
        update_feeds_profiles()

    global DIRTY

    if args.no_dirty:
        DIRTY = False

    if args.list:
        if args.list == [None]:
            args.list = "all"
        handle_list_command(args.list)
        sys.exit(0)

    if args.search:
        handle_search(args.search)
        sys.exit(0)

    profile_names = args.profiles or args.profile_arg
    if profile_names:
        profile = merge_profiles(profile_names)
        return profile, args
    return None, args


# regex taken from ./scripts/feeds
PROFILES_IN_FEEDS_CONF_RE = re.compile(r"""
                                       ^src-(?P<type>[\w\-]+)
                                       (?P<flags>(?:\s+--\w+(?:=\S+)?)*)
                                       \s+
                                       (?P<name>profiles)
                                       \s+
                                       """,
                                       re.VERBOSE)


def has_profiles_feed():
    with open(FEEDS_CONF_IO) as feeds:
        return any((PROFILES_IN_FEEDS_CONF_RE.match(feed) for feed in feeds))


def update_feeds_profiles():
    if not has_profiles_feed():
        print(f"No profiles feed in {FEEDS_CONF_IO}, not updating feed.")
        return
    print(f"Found profiles feed in {FEEDS_CONF_IO}, updating profiles feed...")
    copy(FEEDS_CONF_IO, FEEDS_CONF)
    update_feeds = ["./scripts/feeds", "update", "profiles"]

    if is_git_ssh_dir():
        update_feeds.insert(2, '-g')

    if run_command(update_feeds).returncode != 0:
        raise RuntimeError("Failed updating feed repo for profiles feed")

#### main ####
if __name__ == "__main__":
    profile_dict, arguments = parse_command_line()
    if profile_dict is None:
        print("Profile not found, please specify one or more profiles")
        sys.exit(0)

    rm_feeds = ["rm", "-rf", "package/feeds"]
    if run_command(rm_feeds).returncode != 0:
        die("Failed to delete old feeds")

    print("Using the following profiles:")
    for description in profile_dict.get("description"):
        print(f" - {description}")

    try: 
        clean_tree()
        setup_feeds(profile_dict)
        update_and_install_packages(profile_dict, arguments.keep)
        config_output = create_device_config(profile_dict)
        create_package_config(profile_dict, config_output, arguments.version, arguments.version_suffix, arguments.version_omci)
        # store the generated config before defconfig is run (for debug purposes)
        copy('.config', '.genconfig.config')
        print("Running make defconfig")
        make_defconfig = ["make", "defconfig"]
        result = run_command(make_defconfig)
        if result.returncode:
            die("Error running make defconfig")
        if "image" in profile_dict:
            if profile_dict["image"]:
                Path("tmp/image-file").write_text(profile_dict["image"], encoding="utf-8")
    except ValueError as e:
        print(e)

    if DEBUG:
        errors = count_err()
        #print("#########################\n" * 3)
        print(f"# Warnings and errors in: {log_stderr_file}")
        print(f"# Warnings = {errors[0]}")
        print(f"# Errors = {errors[1]}")
        #print("\n".join(warnings))
        #print("#########################\n" * 3)
