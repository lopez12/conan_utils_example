import os

from conan import ConanFile
from conan.tools.files import copy, load


class <MyTool>Conan(ConanFile):
    name = "<my_tool_all_lowercase>"
    description = "<Short description of the package>"
    license = "<License>"
    url = "<https://github.com/org/MyToolrepo>"
    topics = ("<topic1>", "pre-built")  # no "conan"  and project name in topics. Use "pre-built" for tooling packages
    package_type = "application"
    settings = "os", "arch"

<requirements_section>

    def package(self):
        """Package prebuilt binaries into the package folder."""
        # copy(self, "LICENSE", self.recipe_folder, os.path.join(self.package_folder, "licenses"))
        copy(self, "*", self.source_folder,
             self.package_folder, keep_path=True)

    def package_info(self):
        """Expose environment variables so the tool can be used easily."""
        if hasattr(self, "env_info"):
        #if conan_version.major == "1": # requires Conan 1.52.0 or later
            # Conan 1.x compatibility
            self.env_info.PATH.append(<path_append>)
            # self.env_info.ENV_VAR = "ENV_VAR_VALUE"
            <CONAN1_ENV_VARS>
        else:
            # Conan > 1.x usage
            # self.buildenv_info.append_path(
            #     "PATH", os.path.join(self.package_folder, "bin"))
            self.buildenv_info.prepend_path("PATH", <path_append>)
            # self.buildenv_info.define("ENV_VAR", "ENV_VAR_VALUE")
            <CONAN2_ENV_VARS>
