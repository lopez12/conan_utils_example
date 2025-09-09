"""
conan_create.__main__
---------------------
Main entry point for the Conan create tool.
Handles generation of a MULTI package Conan recipe, creation of the package,
and optional upload/export, supporting both Conan 1 and Conan 2.
"""
import os
import subprocess
import argparse
from conan_utils.login_conan_remotes import setup_conan_remotes, ensure_logins_for_all_remotes
from conan_utils.conan_export import export_pkg_conan2, export_pkg_conan1
from conan_create import yaml_config
from conan_upload.conan_upload import conan_upload


TOOL_NAME = "conan_create"
TOOL_PREFIX = f"[{TOOL_NAME.upper()}] "


def start_coding() -> None:
    """Prints a message indicating the start of the Conan create process."""
    print("Starting conan create...")


def detect_conan_version() -> str:
    """Detects the installed Conan version (e.g., '1.51.2' or '2.0.5')."""
    try:
        result = subprocess.run(["conan", "--version"],
                                capture_output=True, text=True, check=False)
        version_str = result.stdout.strip()
        # version_str: "Conan version 2.0.5"
        if "Conan version" in version_str:
            return version_str.split("Conan version")[-1].strip()
        return "unknown"
    except Exception:
        return "unknown"


def fill_multi_template(output_path, values, template_path):
    """Fills the conanfile_multi_template with provided values."""
    with open(template_path, "r", encoding="utf-8") as f:
        template = f.read()
    content = template
    content = content.replace("<NAME>", f'"{values["name"]}"')
    content = content.replace("<ISO_IMAGE>", f'"{values["iso_image"]}"')
    content = content.replace("<PATCH_SET_FOLDER>",
                              f'"{values["patch_set_folder"]}"')
    os.makedirs(output_path, exist_ok=True)
    output_conanfile = os.path.join(output_path, "conanfile.py")
    with open(output_conanfile, "w", encoding="utf-8") as f:
        f.write(content)


def main() -> None:
    """
    Main function to execute the Conan create process.
    """
    parser = argparse.ArgumentParser(
        description="Conan package create utility")
    parser.add_argument("--name", required=False, help="Package name")
    parser.add_argument("--version", required=False, help="Package version")
    parser.add_argument("--author", help="Package author")
    parser.add_argument(
        "--iso_image", help="set the path to the MULTI iso image")
    parser.add_argument(
        "--patch_set_folder", help="set the path to the cumulative patch-set folder (empty string for none)")
    parser.add_argument("--list", action="store_true",
                        help="List available Conan package directories and exit")
    args = parser.parse_args()
    name = args.name
    version = args.version
    # author = args.author
    iso_image = args.iso_image
    patch_set_folder = args.patch_set_folder

    start_coding()
    output_dir = yaml_config.get("output_dir")
    create_user = yaml_config.get("create_user")
    create_channel = yaml_config.get("create_channel")
    remotes_json_path = yaml_config.get("remotes_json_path")
    remotes_login = yaml_config.get("remotes_login")
    export_packages = yaml_config.get("export_packages")
    conan_upload_config = yaml_config.get("conan_upload")
    remote = yaml_config.get("remote")

    output_dir += f"/{TOOL_NAME}"
    template_path = yaml_config.get("conanfile_multi_template")
    values = {
        "name": name,
        "iso_image": iso_image,
        "patch_set_folder": patch_set_folder
    }
    fill_multi_template(output_dir, values, template_path)
    print(f"{TOOL_PREFIX} Generated {output_dir}/conanfile.py")

    # Generate conan profile directory (USERPROFILE/.conan2) by detecting it
    default_profile_path = os.path.join(os.environ.get(
        "USERPROFILE", ""), ".conan2", "profiles", "default")
    if not os.path.exists(default_profile_path):
        print(f"{TOOL_PREFIX} Generating Conan profile directory...")
        subprocess.run(["conan", "profile", "detect"], check=True)

    print(f"{TOOL_PREFIX} Removing old local package...")
    pkg_ref = f"{name}/{version}@{create_user}/{create_channel}"
    subprocess.run(["conan", "remove", "-c", pkg_ref], check=True)

    # Execute conan create command
    print(f"{TOOL_PREFIX} Creating package {pkg_ref}...")
    cmd = ["conan", "create", ".", "--version", version,
           "--user", create_user, "--channel", create_channel]
    print(f"{TOOL_PREFIX} Running: {' '.join(cmd)}")
    # cwd=output_dir to run in the directory with the generated conanfile.py
    # subprocess.run(cmd, cwd=output_dir, check=True)

    print(f"{TOOL_PREFIX} Cleaning up cache temporary files...")
    subprocess.run(["conan", "cache", "clean", pkg_ref], check=True)

    conan_version = detect_conan_version()
    print(f"{TOOL_PREFIX} Detected Conan version: {conan_version}")

    if remotes_login:
        setup_conan_remotes(remotes_json_path, conan_version)
        ensure_logins_for_all_remotes(remotes_json_path, conan_version)

    if export_packages:
        if conan_version.startswith("2"):
            export_pkg_conan2(version, user=create_user,
                              channel=create_channel, pkg_dir=output_dir)
        elif conan_version.startswith("1"):
            export_pkg_conan1(name, version, user=create_user,
                              channel=create_channel, pkg_dir=output_dir)
        else:
            print(f"{TOOL_PREFIX} Unsupported Conan version: {conan_version}")

    if conan_upload_config:
        conan_upload(conan_version, name, version, upload_user=create_user,
                     upload_channel=create_channel, remote=remote)


if __name__ == "__main__":
    main()
