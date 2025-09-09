"""
login_conan_remotes.py
----------------------
Utility functions for managing Conan remotes and authentication.
Provides setup and login helpers for both Conan 1 and Conan 2.
"""
import getpass
import subprocess
import json
import os

TOOL_NAME = "login_conan_remotes"
TOOL_PREFIX = f"[{TOOL_NAME.upper()}]"

def setup_conan_remotes(remotes_json_path, conan_version = "1.0.0"):
    """
    Configure Conan remotes from a remotes.json file.
    """
    with open(remotes_json_path, "r", encoding="utf-8") as f:
        remotes = json.load(f)["remotes"]

    # Remove all existing remotes
    if conan_version.startswith("1"):
        subprocess.run(["conan", "remote", "clean"], check=True)
    elif conan_version.startswith("2"):
        subprocess.run(["conan", "remote", "remove", "*"], check=True)

    # Add remotes from the file
    for remote in remotes:
        subprocess.run([
            "conan", "remote", "add", remote["name"], remote["url"],
            "--force"
        ], check=True)


def conan_login(remote_name, user, password, conan_version = "1.0.0"):
    """
    Always logs in to the given remote with the provided user and password.
    """
    if conan_version.startswith("1"):
        subprocess.run(
            ["conan", "user", "-r", remote_name, "-p", password, user],
            check=True
        )
    elif conan_version.startswith("2"):
        subprocess.run(
            ["conan", "remote", "login", "-p", password, remote_name, user],
            check=True
        )
    print(f"{TOOL_PREFIX} Logged in to remote '{remote_name}' as '{user}'.")

def ensure_logins_for_all_remotes(remotes_json_path, conan_version="1.0.0"):
    """
    Logs in to all remotes listed in the remotes.json file using the same user and password.
    Always prompts for user and password to make conan cache available in build output folder.
    """
    user = os.environ.get("CONAN_LOGIN_USERNAME")
    password = os.environ.get("CONAN_PASSWORD")
    print(user)
    if not user:
        user = input("Enter Conan username for all remotes: ")
    if not password:
        password = getpass.getpass(f"Enter Conan password for user '{user}': ")
    with open(remotes_json_path, "r", encoding="utf-8") as f:
        remotes = json.load(f)["remotes"]
    for remote in remotes:
        conan_login(remote["name"], user, password, conan_version)
