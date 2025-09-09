"""
conan_upload.__main__
---------------------
Main entry point for the Conan upload tool.
Handles uploading Conan packages to Artifactory, supporting both Conan 1 and Conan 2.
"""
import os
import subprocess
import argparse
from conan_utils.login_conan_remotes import setup_conan_remotes, ensure_logins_for_all_remotes
from conan_utils.conan_export import export_pkg_conan2, export_pkg_conan1
from conan_upload import yaml_config
from .conan_upload import conan_upload, extract_name_version_from_conanfile, extract_version_from_path, find_conan2_pkg_dirs


TOOL_NAME = "conan_upload"
TOOL_PREFIX = f"[{TOOL_NAME.upper()}] "


def start_coding() -> None:
    """Prints a message indicating the start of the Conan upload process."""
    print("Starting conan upload...")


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


def main() -> None:
    """
    Main function to execute the Conan upload process.
    """
    parser = argparse.ArgumentParser(
        description="Conan package upload utility")
    parser.add_argument("--name", required=False, help="Package name")
    parser.add_argument("--version", required=False, help="Package version")
    parser.add_argument("--pkg_dir", default=".", help="Package directory")
    parser.add_argument("--list", action="store_true",
                        help="List available Conan package directories and exit")
    args = parser.parse_args()
    name = args.name
    version = args.version
    pkg_dir = args.pkg_dir

    start_coding()
    output_dir = yaml_config.get("output_dir")
    remotes_json_path = yaml_config.get("remotes_json_path")
    remotes_login = yaml_config.get("remotes_login")
    export_packages = yaml_config.get("export_packages")
    upload_user = yaml_config.get("upload_user")
    upload_channel = yaml_config.get("upload_channel")
    remote = yaml_config.get("remote")

    conan_version = detect_conan_version()
    print(f"{TOOL_PREFIX} Detected Conan version: {conan_version}")

    if remotes_login:
        setup_conan_remotes(remotes_json_path, conan_version)
        ensure_logins_for_all_remotes(remotes_json_path, conan_version)

    if args.list:
        search_dir = os.path.join(output_dir, "conan2")
        print(f"{TOOL_PREFIX} Available Conan package directories in {search_dir}:")
        pkg_dirs = find_conan2_pkg_dirs(search_dir)
        for pkg in pkg_dirs:
            print(pkg)
        return

    # Use command line name/version if provided, otherwise extract from conanfile.py
    if not name or not version:
        print(
            f"{TOOL_PREFIX} WARNING: Extracting name/version from conanfile.py in {pkg_dir}")
        conanfile_path = os.path.join(pkg_dir, "conanfile.py")
        extracted_name, extracted_version = extract_name_version_from_conanfile(
            conanfile_path)
        if not name:
            name = extracted_name
        if not version:
            version = extracted_version
        # If still no version, try to extract from path
        if not version:
            print(
                f"{TOOL_PREFIX} WARNING: No version found in conanfile.py, trying to extract from path {pkg_dir}")
            version = extract_version_from_path(pkg_dir)
        if not name or not version:
            print(
                f"{TOOL_PREFIX} ERROR: Could not extract name/version from {conanfile_path}")
            return

    if export_packages:
        if conan_version.startswith("2"):
            export_pkg_conan2(version, upload_user, upload_channel, pkg_dir)
        elif conan_version.startswith("1"):
            export_pkg_conan1(name, version, upload_user,
                              upload_channel, pkg_dir)
        else:
            print(f"{TOOL_PREFIX} Unsupported Conan version: {conan_version}")

    conan_upload(conan_version, name, version,
                 upload_user, upload_channel, remote)


if __name__ == "__main__":
    main()
