"""
conan_upload.py
---------------
Utility functions for extracting package information and uploading Conan packages.
Supports both Conan 1 and Conan 2 workflows.
"""
import re
import os
import subprocess

TOOL_NAME = "conan_upload"
TOOL_PREFIX = f"[{TOOL_NAME.upper()}] "


def extract_name_version_from_conanfile(conanfile_path):
    """Extracts 'name' and 'version' from a conanfile.py. }
    This method will ONLY extract version from conan1 style conanfile.py."""
    name = None
    version = None
    with open(conanfile_path, "r", encoding="utf-8") as f:
        content = f.read()
        name_match = re.search(r'name\s*=\s*["\']([^"\']+)["\']', content)
        version_match = re.search(
            r'version\s*=\s*["\']([^"\']+)["\']', content)
        if name_match:
            name = name_match.group(1)
        if version_match:
            version = version_match.group(1)
    return name, version


def extract_version_from_path(pkg_dir):
    """
    Extracts the version from a Conan package directory path.
    Example: .../cmake/3.31.4@conan2_remote/testing -> "3.31.4"
    """
    match = re.search(
        r'[/\\]([^/\\]+)[/\\]([^/@]+)@[^/\\]+[/\\][^/\\]+$', pkg_dir)
    if match:
        # match.group(2) is the version
        return match.group(2)
    # Fallback: try to find something that looks like a version
    match = re.search(r'[/\\](\d+\.\d+\.\d+)[@/\\]', pkg_dir)
    if match:
        return match.group(1)
    return None


def find_conan2_pkg_dirs(base_dir):
    """Finds all package directories inside base_dir (e.g., output_dir/conan2)."""
    pkg_dirs = []
    for root, _dirs, files in os.walk(base_dir):
        if "conanfile.py" in files:
            pkg_dirs.append(root)
    return pkg_dirs


def conan_upload(conan_version=None, name=None, version=None, upload_user=None, upload_channel=None, remote=None):
    # pylint: disable=too-many-arguments,too-many-positional-arguments
    """
    Uploads a Conan package to the specified remote.

    Args:
        conan_version (str): Conan version string.
        name (str): Package name.
        version (str): Package version.
        upload_user (str): User for upload reference.
        upload_channel (str): Channel for upload reference.
        remote (str, optional): Remote name. If not provided, uses default.
    """
    ref = f"{name}/{version}@{upload_user}/{upload_channel}"
    cmd = ["conan", "upload", ref]
    if remote:
        cmd += ["-r", remote]
    elif conan_version.startswith("1"):
        cmd += ["--all"]
    print(f"{TOOL_PREFIX} Running: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)
