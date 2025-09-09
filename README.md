# sw.tool.conan_utils

## Setup Instructions

This project uses a Python virtual environment for development.

1. **Install Python 3.8 or newer.**

2. **(Optional) Remove the `.venv` directory if the `pyproject.toml` file has changed:**

   - CMD:

     ```bat
     rmdir /s /q .venv
     ```

   - Shell:

     ```sh
     rm -rf .venv
     ```

3. **Install dependencies:**

   ```sh
   pip install .[dev]
   ```

4. **Create and activate a virtual environment:**

   - CMD:

     ```bat
     python -m venv .venv
     .venv\Scripts\activate
     ```

   - Shell:

     ```sh
     python -m venv .venv
     source .venv/Scripts/activate
     ```

5. **Conan version selection:**
   - The Conan version used by this project is controlled by the `dependencies` section in `pyproject.toml`.
   - For **Conan 1.x** tools (such as profile_converter), ensure `conan==1.x.x` is listed.
   - For **Conan 2.x** tools, change to `conan>=2,<3` and re-run `pip install .[dev]`.
   - **You cannot use both Conan 1 and Conan 2 in the same environment.** Use separate virtual environments if you need both.

---

**Now you are ready to use the tools as described below.**

---

## Features

### 1. Profile Converter

Convert Conan 1 profiles and packages to Conan 2 format.

- **Restriction:** This tool needs to be executed with conan1 set in the `pyproject.toml` file since its purpose is to convert conan1 packages into conan2 packages.

- **Inputs:**

  - The list of packages to convert need to be set in `profile_converter\app\profiles\conan.profile.windows`.
  - Template to be filled in `profile_converter\app\tools\conan2\conanfile_template.py`.
  - Configuration file `profile_converter\app\config\config.yaml`.

- **RUN:**

  ```sh
  python -m profile_converter
  ```

- **Outputs:**

  - Conan 1 packages will be downloaded in `build\conan1_cache\.conan\data`.
  - Converts all packages found in the Conan 1 cache (`build\conan1_cache\.conan\data`) to Conan 2 format and the package with the new `conanfile.py` (as conan2) will be found in `build\conan2`.

- **Remotes setup:** If the Conan cache is in the `build` output folder, remotes may not be set automatically. You will be prompted for UID and password. This can be skipped by using environment variables to store the user (`CONAN_LOGIN_USERNAME`) and password (`CONAN_PASSWORD`). By setting this environment variables the script will use those instead of prompting for them.
- **IMPORTANT:** This tool will download the packages as they are uploaded into artifactory so if a package uses `conan create`, to be created, this will not be taken into account. If conan create needs to be used, use the [conan create](#3-conan-create) feature.

#### Profile Converter Configuration (`config.yaml`)

The configuration file (`profile_converter\app\config\config.yaml`) controls how the profile converter operates. Example:

```yaml
tools_dir: "C:/tools"
output_dir: "build"
remotes_json_path: "profile_converter/app/config/remotes.json"
remotes_login: true

conan1:
  profiles_list:
    - "profile_converter/app/profiles/conan.profile.windows"
  conan1_cache_dir: "build/conan1_cache/.conan"
conan2:
  conan2_output_dir: "build/conan2"
  conanfile2_template: "profile_converter/app/tools/conan2/conanfile_template.py"

upload_user: "alopez"
upload_channel: "testing"
remote: "conan_remote"
export_packages: true
```

**Key fields:**

- `tools_dir`: Path to the tools directory.
- `output_dir`: Base output directory for generated files and caches.
- `remotes_json_path`: Path to the JSON file describing Conan remotes.
- `remotes_login`: Whether to prompt for remote login.
- `conan1.profiles_list`: List of Conan 1 profile files to use for conversion.
- `conan1.conan1_cache_dir`: Path to the Conan 1 cache directory.
- `conan2.conan2_output_dir`: Output directory for converted Conan 2 packages.
- `conan2.conanfile2_template`: Path to the Conan 2 recipe template.
- `upload_user`: Default user for uploads.
- `upload_channel`: Default channel for uploads.
- `remote`: Default remote name for uploads.
- `export_packages`: Whether to export packages after conversion.

### 2. Conan Upload

Upload Conan packages to Artifactory, supporting both Conan 1 and Conan 2.

- **Restriction:** This tool works with both Conan 1 and Conan 2, but the correct Conan version must be set in your `pyproject.toml` and environment.
- **Inputs:**
  - The package directory to upload, specified with `--pkg_dir`.
  - Optionally, you can specify `--name` and `--version`. If not provided, these will be extracted from the `conanfile.py` or the directory path.
  - Configuration file: `conan_upload/app/config/config.yaml`.
- **RUN:**

  ```sh
  python -m conan_upload [--name <name>] [--version <version>] --pkg_dir <path_to_package>
  ```

  - To list available packages (extracted from build output):

    ```sh
    python -m conan_upload --list
    ```

- **Outputs:**
  - The specified package is uploaded to the configured remote Artifactory.
- **Remotes setup:** If remotes are not set up, you may be prompted for credentials.
- **Automatic Conan version detection:** The script detects your Conan version and uses the correct upload command:
  - Conan 1: `conan upload <ref> -r <remote> --all`
  - Conan 2: `conan upload <ref> -r <remote>`

---

### 3. Conan Create

Generate a MULTI (GHS) package Conan recipe and optionally build and export it.

- **Inputs:**
  - `--name`: Name of the package.
  - `--iso_image`: Path to the MULTI iso image.
  - `--patch_set_folder`: Path to the cumulative patch-set folder (use an empty string if none).
  - `--version`: Version string for the package.
  - `--output`: Output folder for the generated `conanfile.py`.
  - Template: `conanfile_multi_template` as configured in `conan_create/app/config/config.yaml`.
- **RUN:**

  ```sh
  python -m conan_create --name <package_name> --iso_image <path_to_iso> --patch_set_folder <path_to_patches> --output <output_folder> --version <version>
  ```

- **Outputs:**

  - A filled-in `conanfile.py` in the specified output folder.
  - The script will also run:

    ```sh
    conan create . --version <version> --user <user> --channel <channel>
    ```

    in the output directory, using user/channel from your yaml configuration.

- **Remotes setup:** If remotes are not set up, you may be prompted for credentials.
- **Notes:**
  - All values are automatically quoted in the generated recipe.
  - The tool uses the configuration in `conan_create/app/config/config.yaml` for user, channel, and template paths.

---

## Notes

- For authentication, you may be prompted for credentials because conan profiles are set within the same repository and it does not use the machine credentials.

---

## Contribution

Feel free to open issues or submit pull requests for new features or bug
