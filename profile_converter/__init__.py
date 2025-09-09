import os
import yaml

TOOL_NAME = "profile_converter"
CONFIG_PATH = f"{TOOL_NAME}/app/config/config.yaml"

def expand_config_vars(config):
    """
    Expands ${variables} in the configuration dictionary by replacing placeholders with their corresponding values.
    """
    def expand_once(value, config):
        if isinstance(value, str):
            for k, v in config.items():
                if isinstance(v, str):
                    value = value.replace(f"${{{k}}}", v)
            return value
        elif isinstance(value, list):
            return [expand_once(i, config) for i in value]
        elif isinstance(value, dict):
            return {k: expand_once(v, config) for k, v in value.items()}
        return value

    prev = None
    curr = config
    while prev != curr:
        prev = curr
        curr = expand_once(curr, curr)
    return curr

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    yaml_config = yaml.safe_load(f)
yaml_config = expand_config_vars(yaml_config)
