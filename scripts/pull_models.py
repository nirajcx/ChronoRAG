import argparse
import os
import subprocess

from dotenv import dotenv_values


def main():
    parser = argparse.ArgumentParser(description="Download missing Ollama models")
    parser.add_argument("selection", choices=["core", "all"])
    mode = parser.parse_args().selection
    config = dotenv_values(".env.example") | dotenv_values(".env") | dict(os.environ)
    env = {**os.environ, "OLLAMA_HOST": str(config["OLLAMA_URL"])}
    listing = subprocess.check_output(["ollama", "list"], env=env, text=True)
    names = {
        line.split()[0].removesuffix(":latest") for line in listing.splitlines()[1:] if line.strip()
    }
    keys = ["MAIN_MODEL", "EMBED_MODEL"]
    if mode == "all":
        keys.extend(["FALLBACK_MODEL", "SQL_MODEL", "VISION_MODEL", "SMALL_EMBED_MODEL"])
    for key in keys:
        model = str(config[key])
        if model.removesuffix(":latest") not in names:
            subprocess.run(["ollama", "pull", model], env=env, check=True)


if __name__ == "__main__":
    main()
