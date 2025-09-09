"""
conan_export.py
---------------
Utility functions for exporting Conan packages for both Conan 1 and Conan 2.
Provides helpers to run 'conan export-pkg' with the correct arguments.
"""

import subprocess

TOOL_NAME = "conan_export"
TOOL_PREFIX = f"[{TOOL_NAME.upper()}] "

def export_pkg_conan2(version, user, channel, pkg_dir = ".", profile=None):
    """
    Export a package using Conan 2's 'conan export-pkg' command.

    Args:
        version (str): Package version.
        user (str): Conan user.
        channel (str): Conan channel.
        pkg_dir (str, optional): Directory containing the package. Defaults to ".".
        profile (str, optional): Conan profile to use. Defaults to None.
    """
    cmd = [
        "conan", "export-pkg", pkg_dir,
        "--version", version,
        "--user", user,
        "--channel", channel
    ]
    if profile:
        cmd += ["--profile", profile]
    print(f"{TOOL_PREFIX} Running: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)

def export_pkg_conan1(name, version, user, channel, pkg_dir = "."):
    """
    Export a package using Conan 1's 'conan export-pkg' command.

    Args:
        name (str): Package name.
        version (str): Package version.
        user (str): Conan user.
        channel (str): Conan channel.
        pkg_dir (str, optional): Directory containing the package. Defaults to ".".
    """
    ref = f"{name}/{version}@{user}/{channel}"
    cmd = ["conan", "export-pkg", pkg_dir, ref]
    print(f"{TOOL_PREFIX} Running: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)
