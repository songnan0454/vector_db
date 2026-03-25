import secrets
import string
from pathlib import Path

import yaml


def generate_api_key(length: int = 32) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def main() -> None:
    key = generate_api_key()
    print(f"Generated API Key: {key}")

    config_path = Path("config.yaml")
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}

        cfg.setdefault("auth", {})["api_key"] = key

        with open(config_path, "w", encoding="utf-8") as f:
            yaml.dump(cfg, f, allow_unicode=True, default_flow_style=False)

        print("Updated config.yaml with the new API Key.")
    else:
        print(f"config.yaml not found. Set the following in your environment:")
        print(f"  API_KEY={key}")


if __name__ == "__main__":
    main()
