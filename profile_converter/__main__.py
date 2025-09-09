"""
profile_converter.__main__
--------------------------
Main entry point for the profile converter tool.
Handles conversion of Conan 1 profiles and packages to Conan 2 format.
"""
import os
from conan_utils.login_conan_remotes import setup_conan_remotes, ensure_logins_for_all_remotes
from conan_utils.conan_install import conan_install, get_packages_cache_paths
from . import yaml_config
from .conan2_convert import convert_conan1_to_conan2

TOOL_NAME = "profile_converter"
TOOL_PREFIX = f"[{TOOL_NAME.upper()}] "
USE_CONAN_API_INSTALL = True  # use Conan Python API for "conan install"


def start_coding() -> None:
    """Prints a message indicating the start of the Conan converter process."""
    print("Starting conan converter...")


def main() -> None:
    """
    Main function to execute the Conan converter process.
    """
    start_coding()
    tools_dir = yaml_config.get("tools_dir")
    output_dir = yaml_config.get("output_dir")
    remotes_json_path = yaml_config.get("remotes_json_path")
    remotes_login = yaml_config.get("remotes_login")
    conan1_config = yaml_config.get("conan1", {})
    conan2_config = yaml_config.get("conan2", {})
    profiles_list = conan1_config.get("profiles_list")
    os.environ["CONAN_USER_HOME"] = os.path.abspath(
        conan1_config.get("conan1_cache_dir"))
    conan2_output_dir = conan2_config.get("conan2_output_dir")

    if remotes_login:
        setup_conan_remotes(remotes_json_path)
        ensure_logins_for_all_remotes(remotes_json_path)

    _status_code, package_status = conan_install(
        tools_dir, f"{output_dir}/conan1_cache", profiles_list,
        continue_on_error=False, full_conan_output=True,
        install_tools=False, conan_update=True, USE_CONAN_API_INSTALL=USE_CONAN_API_INSTALL
    )
    packages_paths = get_packages_cache_paths(package_status)

    for package_ref, package_path in packages_paths.items():
        convert_conan1_to_conan2(f"{package_path}/conanfile.py",
                                 f"{conan2_output_dir}/{package_ref}/conanfile.py", conan2_config)


if __name__ == "__main__":
    main()
