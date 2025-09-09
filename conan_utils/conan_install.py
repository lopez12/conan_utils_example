"""
conan_install.py
----------------
Utility functions and classes for running Conan install operations,
handling both the Conan Python API and subprocess execution.
Includes helpers for parsing output, managing profiles, and retrieving
package cache paths for both Conan 1 workflows and advanced automation.
"""
import os
import re
import sys
import subprocess
from enum import Enum
import conans.errors
from conans.client.conan_api import Conan

TOOL_NAME = "conan_install"
TOOL_PREFIX = f"[{TOOL_NAME.upper()}] "


class StatusCode(Enum):
    """Enum for status codes returned by Conan operations."""
    SUCCESS = 0
    FAILURE = 1
    WARNING = 2


class ParseState(Enum):
    """Enum for parsing state in StreamWrapper."""
    STDOUT_WRITE = 0
    HIDE_BLOCK = 1
    HIDE_LINE = 2


def __escape_ansi__(line: str) -> str:
    """
    Remove ANSI escape sequences from a string.
    Args:
        line (str): Input string possibly containing ANSI codes.
    Returns:
        str: String with ANSI codes removed.
    """
    ansi_escape = re.compile(r'(\x9B|\x1B\[)[0-?]*[ -/]*[@-~]')
    return ansi_escape.sub('', str(line))


class StreamWrapper:
    """
    Wraps a stream to filter and log output from Conan commands.
    Filters out unnecessary lines or blocks, and writes to both log and original stream.
    """

    def __init__(self, wrapped, log, full_conan_output):
        self.__wrapped = wrapped
        self.log = log
        self.state = ParseState.STDOUT_WRITE
        self.full_conan_output = full_conan_output
        self.conan_reference = None
        self.last_text = None

    def __getattr__(self, name):
        return getattr(self.__wrapped, name)

    def write(self, text: str):
        """
        Write text to the wrapped stream and log, filtering as needed.
        """
        stripped_text = __escape_ansi__(text)
        if not self.log.closed:
            self.log.write(stripped_text)
        if self.full_conan_output:
            self.__wrapped.write(text)
        else:
            if re.match(r'^Configuration:$', stripped_text) or re.match(r'^Requirements$', stripped_text):
                self.state = ParseState.HIDE_BLOCK
                return
            if re.match(r'^(Applying build-requirement|Generator .+ created|Aggregating env generators|Generated |conanfile\.txt:|Installing \(downloading, building\) binaries\.\.\.).*$', stripped_text):
                self.state = ParseState.HIDE_LINE
                return
            if self.conan_reference:
                if stripped_text.startswith("Already installed!"):
                    self.state = ParseState.HIDE_LINE
                else:
                    if self.last_text:
                        self.__wrapped.write(self.last_text)
                self.conan_reference = None
            match = re.match(r'^([^/]+/[^/]+@[^/]+/[^/]+): $', stripped_text)
            if match:
                self.conan_reference = match.group(1)
                self.state = ParseState.HIDE_LINE
            match = re.match(
                r'^([^/]+/[^/]+@[^/]+/[^/]+) is locked by another concurrent Conan process, wait\.\.\.', stripped_text)
            if match:
                self.state = ParseState.STDOUT_WRITE
            if self.state == ParseState.STDOUT_WRITE:
                self.__wrapped.write(text)
            elif self.state == ParseState.HIDE_BLOCK:
                if stripped_text == "\n":
                    self.state = ParseState.STDOUT_WRITE
                    return
            elif self.state == ParseState.HIDE_LINE:
                self.state = ParseState.STDOUT_WRITE
            if "If not the case, quit, and do 'conan remove --locks'" in stripped_text:
                self.__wrapped.write(
                    TOOL_PREFIX + "NOTE: In case the command above does not work, delete the file '<conan_channel>.count'\n")
                self.__wrapped.write(
                    TOOL_PREFIX + "      in the Conan package folder (see https://github.com/conan-io/conan/issues/7300).\n")
            self.last_text = text


def handle_install_tools(conan_install_api, package_status):
    """
    Print and update the status of installed tools after Conan install.
    Args:
        conan_install_api (dict): Result from Conan API install.
        package_status (dict): Dictionary to update with package status.
    """
    print(TOOL_PREFIX + "Install tools")
    for item in conan_install_api.get('installed', []):
        recipe = item.get('recipe', {})
        recipe_id = (recipe.get('id').split('#'))[
            0] if recipe.get('id') else "unknown"
        if recipe.get('downloaded', False):
            print(TOOL_PREFIX +
                  f"Recipe '{recipe_id}' or its package(s) is downloaded.")
            package_status[recipe_id] = 'dl'
        else:
            print(TOOL_PREFIX +
                  f"Recipe '{recipe_id}' and its package(s) are from cache.")
            package_status[recipe_id] = 'cache'
    print(TOOL_PREFIX + "Conan install-tools done")


def get_packages_cache_paths(package_status):
    """
    Retrieve the local cache folder paths for each Conan package in the given status dictionary.
    Args:
        package_status (dict): Dictionary with package references as keys.
    Returns:
        dict: Mapping of package references to their local cache paths.
    """
    packages_paths = {}
    conan_home = os.path.join(os.environ.get(
        "CONAN_USER_HOME"), ".conan", "data")
    for package_ref in package_status:
        try:
            # Parse package_ref: name/version@user/channel
            name_version, user_channel = package_ref.split("@")
            name, version = name_version.split("/")
            user, channel = user_channel.split("/")
            recipe_path = os.path.join(
                conan_home, name, version, user, channel)
            package_dir = os.path.join(recipe_path, "package")
            if os.path.isdir(package_dir):
                for pkg_id in os.listdir(package_dir):
                    full_package_path = os.path.join(package_dir, pkg_id)
                    print(f"Package: {package_ref}")
                    print(f"Real package path: {full_package_path}")
                    packages_paths[package_ref] = full_package_path
            else:
                print(f"Package: {package_ref}")
                print("No package directory found.")
        except Exception as e:
            print(f"Could not parse {package_ref}: {e}")
    return packages_paths


def run_conan_install_api(tools_dir, output_dir, profiles, conan_update, full_conan_output, continue_on_error):
    """
    Run 'conan install' using the Conan Python API.
    Args:
        tools_dir (str): Directory containing Conan tools.
        output_dir (str): Output directory for build variant.
        profiles (list): List of profile file paths.
        conan_update (bool): Whether to update Conan packages.
        full_conan_output (bool): Whether to show full Conan output.
        continue_on_error (bool): Whether to continue on error.
    Returns:
        Tuple[StatusCode, dict]: Status code and Conan install API result.
    """
    logfile = os.path.join(output_dir, "log", "conan_install.log")
    os.makedirs(os.path.dirname(logfile), exist_ok=True)
    # log_timestamp(logfile)
    log = open(logfile, "a", encoding='UTF-8')
    stdout_orig = sys.stdout
    sys.stdout = StreamWrapper(sys.stdout, log, full_conan_output)
    conan_install_api = None
    status_code = StatusCode.SUCCESS
    try:
        conan, _, _ = Conan.factory()
        conan_install_api = conan.install(
            path=os.path.join(tools_dir, 'conan'),
            install_folder=os.path.join(output_dir, 'conan'),
            profile_names=profiles,
            update=conan_update
        )
    except conans.errors.NotFoundException as ex:
        if not continue_on_error:
            raise Exception(f"{ex}") from ex
        print(f"conans.errors.NotFoundException exception occurred: {ex}")
        status_code = StatusCode.FAILURE
    except conans.errors.ConanException as ex:
        if not continue_on_error:
            raise Exception(f"{ex}") from ex
        print(f"conans.errors.ConanException exception occurred: {ex}")
        status_code = StatusCode.FAILURE
    finally:
        sys.stdout = stdout_orig
    print(TOOL_PREFIX + "Conan logfile: " + logfile.replace('\\', '/'))
    return status_code, conan_install_api


def run_conan_install_subprocess(cmd_conan_install, continue_on_error, install_tools, package_status):
    """
    Run 'conan install' as a subprocess and parse its output.
    Args:
        cmd_conan_install (list): Command line arguments for subprocess.
        continue_on_error (bool): Whether to continue on error.
        install_tools (bool): Whether to handle install tools output.
        package_status (dict): Dictionary to update with package status.
    Returns:
        StatusCode: Status code of the subprocess execution.
    """
    with subprocess.Popen(cmd_conan_install, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        sys.stdout.flush()
        stdout, stderr = process.communicate()
        if stderr:
            print(stderr.decode('utf-8'))
        return_code = process.wait()
        if return_code > 0:
            print(TOOL_PREFIX + f"ERROR: Error {return_code}.")
            if not continue_on_error:
                raise Exception(f"Error {return_code}.")
            return StatusCode.FAILURE
        else:
            output_line = (stdout.decode('utf-8')).split('\n')
            pattern = re.compile(
                r"^(.*): (Already installed|Package installed)")
            packages = {}
            for line in output_line:
                match = pattern.match(line)
                if match:
                    package_name, status = match.groups()
                    packages[package_name] = status
                    package_status[package_name] = 'cache' if status == "Already installed" else 'dl'
            if install_tools:
                print(TOOL_PREFIX + "Install tools")
                for package, status in packages.items():
                    print(TOOL_PREFIX + "Package: {package}, Status: {status}")
            return StatusCode.SUCCESS


def conan_install(tools_dir: str, output_dir: str, profiles: 'list[str]', continue_on_error: bool, full_conan_output: bool = False, install_tools: bool = False, conan_update: bool = False, USE_CONAN_API_INSTALL: bool = True) -> 'tuple[StatusCode, dict]':
    """
    Main entry point to run Conan install using either the API or subprocess.
    Args:
        tools_dir (str): Directory containing Conan tools.
        output_dir (str): Output directory for build variant.
        profiles (list): List of profile file paths.
        continue_on_error (bool): Whether to continue on error.
        full_conan_output (bool): Whether to show full Conan output.
        install_tools (bool): Whether to handle install tools output.
        conan_update (bool): Whether to update Conan packages.
    Returns:
        Tuple[StatusCode, dict]: Status code and package status dictionary.
    """
    print(TOOL_PREFIX + "Running conan install...")
    cmd_conan_install = ['conan', 'install']
    if conan_update:
        cmd_conan_install.extend(['--update'])
    cmd_conan_install.extend([os.path.join(tools_dir, 'conan'),
                             '-if', os.path.join(output_dir, 'conan')])
    # force update of the conan cache
    for profile in profiles:
        cmd_conan_install += ['-pr', profile]

    package_status = {}
    if USE_CONAN_API_INSTALL:
        status_code, conan_install_api = run_conan_install_api(
            tools_dir, output_dir, profiles, conan_update, full_conan_output, continue_on_error)
        handle_install_tools(conan_install_api, package_status)
        if install_tools:
            status_code = StatusCode.FAILURE
    else:
        print(TOOL_PREFIX + "USE_CONAN_API_INSTALL is not enabled, conan install command will be used instead.")
        status_code = run_conan_install_subprocess(
            cmd_conan_install, continue_on_error, install_tools, package_status)

    return status_code, package_status
