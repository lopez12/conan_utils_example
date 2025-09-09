import re
import os
import shutil
TOOL_NAME = "conan2_convert"
TOOL_PREFIX = f"[{TOOL_NAME.upper()}]"

def extract_conan1_fields(conan1_profile):
    """
    Extracts fields from a Conan 1 recipe content.
    Returns a dictionary with the extracted fields.
    """
    with open(conan1_profile, "r", encoding="utf-8") as f:
        content = f.read()
    fields = {}
    patterns = {
        'name': r'name\s*=\s*["\']([^"\']+)["\']',
        'version': r'version\s*=\s*["\']([^"\']+)["\']',
        'license': r'license\s*=\s*["\']([^"\']+)["\']',
        'url': r'url\s*=\s*["\']([^"\']+)["\']',
        'topics': r'topics\s*=\s*(\([^\)]*\)|\[[^\]]*\])',
        'description': r'description\s*=\s*["\']([^"\']+)["\']',
        'settings': r'settings\s*=\s*([^\n#]+)'
    }

    for field, pattern in patterns.items():
        match = re.search(pattern, content)
        if match:
            fields[field] = match.group(1).strip()

    # Provide defaults if not found
    if 'topics' not in fields:
        name = fields.get('name', 'tool')
        fields['topics'] = f'("{name}", "pre-built")'
    if 'package_type' not in fields:
        fields['package_type'] = "application"
    if 'settings' not in fields:
        fields['settings'] = '"os", "arch"'

    if 'description' in fields:
        # Escape backslashes for safe regex replacement later
        fields['description'] = fields['description'].replace("\\", r"\\")

    # Conan 2 does not support os_build/arch_build, replace with os/arch
    s = fields['settings']
    # Replace os_build/arch_build with os/arch
    s = re.sub(r'os_build', 'os', s)
    s = re.sub(r'arch_build', 'arch', s)
    # Split and remove duplicates, preserve order
    items = [item.strip().strip('"').strip("'") for item in re.split(r'[,\s]+', s) if item.strip()]
    items = list(dict.fromkeys(items))  # Remove duplicates, preserve order
    fields['settings'] = '(' + ', '.join(['"{}"'.format(i) for i in items]) + ')'

    # Extract requires
    requires_match = re.search(r'requires\s*=\s*(.*)', content)
    if requires_match:
        requires_str = requires_match.group(1)
        # Extract all quoted package references, even if comma-separated
        requires_items = re.findall(r'["\']([^"\']+)["\']', requires_str)
        fields['requires'] = requires_items

    # Extract package_info PATH logic
    path_append = None
    match = re.search(r'self\.env_info\.PATH\.append\((.*)\)', content)
    if match:
        path_append = match.group(1).strip()
    # Get the path_append or set "bin" as default
    fields['path_append'] = path_append or 'os.path.join(self.package_folder, "bin")'

    # Extract env_info assignments (self.env_info.VAR = value)
    conan1_env_vars = []
    conan2_env_vars = []
    for match in re.finditer(r'self\.env_info\.([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^\n#]+)', content):
        var, val = match.group(1), match.group(2).strip()
        # For Conan 1 section
        conan1_env_vars.append(f"self.env_info.{var} = {val}")
        # For Conan 2 section
        conan2_env_vars.append(f'self.buildenv_info.define("{var}", {val})')
    fields["CONAN1_ENV_VARS"] = "\n            ".join(conan1_env_vars)
    fields["CONAN2_ENV_VARS"] = "\n            ".join(conan2_env_vars)

    return fields

def fill_template(conan2_profile, values, conan2_config):
    """Fills a Conan 2 template with values extracted from a Conan 1 profile."""
    with open(conan2_config.get("conanfile2_template"), "r", encoding="utf-8") as f:
        template = f.read()
    # Sanitize class name (remove '-' since it is not allowed in Python class names)
    sanitized_class_name = values["name"].replace("-", "")
    # Replace placeholders in the template
    # You can use .format(**values) if you change the template to use {name}, {description}, etc.
    # For now, do simple replacements for the angle-bracketed placeholders
    content = template
    content = re.sub(r"<MyTool>", sanitized_class_name.capitalize(), content)
    content = re.sub(r"<my_tool_all_lowercase>", values["name"].lower(), content)
    content = re.sub(r"<Short description of the package>", values["description"], content)
    content = re.sub(r"<License>", values["license"], content)
    content = re.sub(r"<https://github-vni.conti.de/org/MyToolrepo>", values["url"], content)
    content = re.sub(r'topics\s*=\s*\("<topic1>",\s*"pre-built"\)', f'topics = {values["topics"]}', content)
    content = re.sub(r"package_type = \"application\"", f'package_type = "{values["package_type"]}"', content)
    content = re.sub(r'settings = "os", "arch"', f'settings = {values["settings"]}', content)
    content = content.replace("<path_append>", values["path_append"])
    content = content.replace("<CONAN1_ENV_VARS>", values.get("CONAN1_ENV_VARS", ""))
    content = content.replace("<CONAN2_ENV_VARS>", values.get("CONAN2_ENV_VARS", ""))

    # Add requirements section if requires are found in the Conan 1 recipe
    if values.get("requires"):
        requirements_section = (
            "    def requirements(self):\n"
            + "\n".join(f'        self.requires("{req}")' for req in values["requires"])
        )
    else:
        requirements_section = ""
    content = content.replace("<requirements_section>", requirements_section)

    # Write the filled content to the Conan 2 profile file
    os.makedirs(os.path.dirname(conan2_profile), exist_ok=True)
    with open(conan2_profile, "w", encoding="utf-8") as f:
        f.write(content)

def copy_conan_package_contents(conan1_package_path, conan2_package_path):
    """
    Copies all contents from the Conan 1 package folder to the Conan 2 package folder,
    excluding the conanfile.py.
    """
    if not os.path.exists(conan2_package_path):
        os.makedirs(conan2_package_path)
    for item in os.listdir(conan1_package_path):
        src = os.path.join(conan1_package_path, item)
        dst = os.path.join(conan2_package_path, item)
        if os.path.isfile(src) and item == "conanfile.py":
            continue
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)

def convert_conan1_to_conan2(conan1_profile, conan2_profile, conan2_config):
    """Converts a Conan 1 profile to a Conan 2 profile using a template."""
    conan1_values = extract_conan1_fields(conan1_profile)
    fill_template(conan2_profile, conan1_values, conan2_config)
    print(f"{TOOL_PREFIX} Converted conanfile.py profiles: {conan1_profile} -> {conan2_profile}")

    if (conan2_config.get("create_conan2_packages", True)):
        # Extract package folder paths from the profile paths
        conan1_package_path = os.path.dirname(conan1_profile)
        conan2_package_path = os.path.dirname(conan2_profile)
        print(f"{TOOL_PREFIX} Copying package contents from {conan1_package_path} to {conan2_package_path}")
        copy_conan_package_contents(conan1_package_path, conan2_package_path)
