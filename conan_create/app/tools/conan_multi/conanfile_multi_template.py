# pylint: disable=broad-exception-raised,line-too-long,missing-function-docstring,too-many-branches,too-many-statements,missing-module-docstring,missing-class-docstring
import os
import sys
import shutil
import stat
# import os.path


from conan import ConanFile
from conan.tools.files import copy


# In oder to create a new MULTI conan package:
#   name                set the name of the package
#   version             set the version of the package
#   author              set the author of the package
#   iso_image           set the path to the MULTI iso image
#   patch_set_folder    set the path to the cumulative patch-set folder (empty string for none)
# Ensure path to 7z is correct: exec_7z
# Run "conan create . <user>/<channel>"


class GhsMultiConan(ConanFile):
    name = <NAME>
    # name = "ghs-multi-arm"
    # name = "ghs-multi-mips"
    # name = "ghs-multi-ppc"
    # name = "ghs-multi-sh"
    # name = "ghs-multi-v850"
    description = "Green Hills MULTI"
    license = "None"  # short name only (https://spdx.org/licenses/)
    url = "https://www.ghs.com/products/MULTI_IDE.html"
    topics = ("Ninja", "pre-built")
    package_type = "application"
    settings = "os", "arch"

    def remove_readonly(self, func, path, _):
        """Clear the readonly bit and reattempt the removal"""
        os.chmod(path, stat.S_IWRITE)
        func(path)

    def recursive_overwrite(self, src, dest, ignore=None):
        # see https://stackoverflow.com/questions/12683834/how-to-copy-directory-recursively-in-python-and-overwrite-all
        if os.path.isdir(src):
            if not os.path.isdir(dest):
                os.makedirs(dest)
            files = os.listdir(src)
            if ignore is not None:
                ignored = ignore(src, files)
            else:
                ignored = set()
            for f in files:
                if f not in ignored:
                    self.recursive_overwrite(os.path.join(src, f),
                                             os.path.join(dest, f),
                                             ignore)
        else:
            if os.path.isfile(dest):
                os.chmod(dest, stat.S_IWRITE)
            shutil.copyfile(src, dest)

    def build(self):
        # iso_image = '//cw01/root/Loc/bbuv/did35105/st_did35048/10_Platforms/VMCARM/Tool/Multi2000/v8.1.4_2024.1.4/win64_arm.iso'
        iso_image = <ISO_IMAGE>
        # patch_set_folder = '//cw01/root/Loc/bbuv/did35005/PUBLIC/VMCARM/Tool/Multi2000/PATCHES/Patch_Sets/v8.1.4_2024.1.4/patch_2025_03_17'
        patch_set_folder = <PATCH_SET_FOLDER>

        # expect 7z to be in PATH
        exec_7z = '7z'

        self.output.info("-> check 7z in PATH ...")
        cmd = exec_7z + ' --help'
        x = self.run(cmd, ignore_errors=True)
        if x > 0:
            self.output.info("not found")
            self.output.info("-> check 7z default installation path ...")
            if hasattr(sys, 'getwindowsversion'):  # windows
                exec_7z = r'C:\PROGRA~1\7-Zip\7z.exe'
                cmd = exec_7z + ' --help >nul'
            else:
                exec_7z = '/usr/bin/7z'
                cmd = exec_7z + ' --help >/dev/null'
            x = self.run(cmd, ignore_errors=True)
            if x > 0:
                self.output.info("not found")
                raise Exception(
                    "Error: 7z executable not found in path or default installation path")

        extract_subfolder = '_extract'
        installed_subfolder = '.'
        install_base_folder = os.getcwd()

        self.output.info("iso source: " + iso_image)
        self.output.info("patch source: " + patch_set_folder)

        if os.path.exists(extract_subfolder):
            shutil.rmtree(extract_subfolder, onerror=self.remove_readonly)

        # extract ISO
        self.output.info("-> extract iso ...")
        cmd = exec_7z + ' x -y "' + iso_image + '" -o' + extract_subfolder
        x = self.run(cmd, ignore_errors=True)
        if x > 0:
            raise Exception("Error " + str(x) + ": command failed: " + cmd)

        install_folder_comp = os.path.join(
            install_base_folder, installed_subfolder)
        install_folder_multi = os.path.join(
            install_base_folder, installed_subfolder, '_ide')

        # install
        self.output.info("-> install ...")
        self.output.info("-> NOTE: accept UAC, rest should run unattended ...")
        if not hasattr(sys, 'getwindowsversion'):  # not windows
            # fix exec flag for installer executables:
            cmd = 'chmod +x ' + \
                os.path.join(extract_subfolder, 'g*') + ' ' + \
                os.path.join(extract_subfolder, 'jff/g*')
            x = self.run(cmd, ignore_errors=True)
            if x > 0:
                raise Exception("Error " + str(x) + ": command failed: " + cmd)

        cmd = os.path.join(extract_subfolder, 'ginstall')
        cmd += ' -auto_install'

        # only available for MULTI >= v7.1.6_2017.5.x:
        cmd += ' -no_file_associations -no_desktop_shortcuts -no_uninstall_entry'

        cmd += ' "MULTI IDE" "' + install_folder_multi + '"'
        cmd += ' "Compiler" "' + install_folder_comp + '"'
        x = self.run(cmd, ignore_errors=True)
        if x > 0:
            raise Exception("Error " + str(x) + ": command failed: " + cmd)

        if os.path.exists(extract_subfolder):
            shutil.rmtree(extract_subfolder, onerror=self.remove_readonly)

        if patch_set_folder != "":
            # apply patch set
            self.output.info("-> apply patch ...")
            self.recursive_overwrite(patch_set_folder, install_folder_comp)
        else:
            self.output.info(
                "-> NO patch applied because patch_set_folder='" + patch_set_folder + "'!")

        # fix flags on linux
        if not hasattr(sys, 'getwindowsversion'):  # not windows
            self.output.info("-> remove readonly recursively ...")
            cmd = 'chmod -R 700 ' + install_folder_comp
            x = self.run(cmd, ignore_errors=True)
            if x > 0:
                raise Exception("Error " + str(x) + ": command failed: " + cmd)

    def package(self):
        """Package prebuilt binaries into the package folder."""
        copy(self, "*", self.build_folder, self.package_folder)

    def package_info(self):
        """Expose environment variables so the tool can be used easily."""
        try:
            from conan import __version__ as conan_version
        except ImportError:
            from conans import __version__ as conan_version

        if conan_version.startswith("1."):
            print("Conan 1.x detected")
            self.env_info.PATH.append(self.package_folder)
            self.env_info.PATH.append(os.path.join(self.package_folder, "_ide"))
        else:
            print("Conan 2.x detected")
            self.buildenv_info.prepend_path("PATH", os.path.join(self.package_folder, "_ide"))
            self.buildenv_info.prepend_path("PATH", self.package_folder)
