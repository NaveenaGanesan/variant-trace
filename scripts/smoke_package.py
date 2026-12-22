"""Install a wheel in a clean environment and check the public demo entry point."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from queue import Queue
import re
import subprocess
import tempfile
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen
import venv


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ("index.html", "app.js", "styles.css", "favicon.svg", "data/cases.json")


def check(wheel):
    wheel = Path(wheel).resolve(strict=True)
    environment = dict(os.environ)
    for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        environment.pop(key, None)
    with tempfile.TemporaryDirectory(prefix="variant-trace-package-") as temporary:
        directory = Path(temporary)
        target = directory / "venv"
        venv.EnvBuilder(with_pip=True).create(target)
        binary_directory = target / ("Scripts" if os.name == "nt" else "bin")
        python = binary_directory / ("python.exe" if os.name == "nt" else "python")
        subprocess.run(
            [str(python), "-m", "pip", "install", "--no-index", "--no-deps", str(wheel)],
            cwd=directory, env=environment, check=True, timeout=60,
        )
        launcher = binary_directory / ("variant-trace-demo.exe" if os.name == "nt" else "variant-trace-demo")
        process = subprocess.Popen(
            [str(launcher), "--port", "0"], cwd=directory, env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        try:
            ready = Queue()
            reader = Thread(target=lambda: ready.put(process.stdout.readline()), daemon=True)
            reader.start()
            message = ready.get(timeout=15)
            match = re.search(r"http://127\.0\.0\.1:\d+", message)
            if not match:
                raise RuntimeError(f"Installed demo did not start: {message.strip()}")
            base = match.group()
            for name in ASSETS:
                with urlopen(f"{base}/{name}", timeout=5) as response:
                    actual = response.read()
                expected = (ROOT / "web" / name).read_bytes()
                if hashlib.sha256(actual).digest() != hashlib.sha256(expected).digest():
                    raise ValueError(f"Installed asset differs from the checkout: {name}")
                if name == "data/cases.json" and len(json.loads(actual)["cases"]) != 50:
                    raise ValueError("Installed demo does not contain all 50 cases")
            with urlopen(base + "/", timeout=5) as response:
                if response.read() != (ROOT / "web/index.html").read_bytes():
                    raise ValueError("Installed demo root does not serve the UI")
            for name in (".env.local", "AGENTS.md", "../README.md", "%2e%2e/README.md"):
                try:
                    with urlopen(f"{base}/{name}", timeout=5):
                        raise ValueError(f"Installed demo exposed a project path: {name}")
                except HTTPError as error:
                    if error.code != 404:
                        raise
                    error.close()
            print("Installed wheel: all five assets match, 50 cases load, project paths are not served.")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            process.stdout.close()
            reader.join(timeout=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    check(parser.parse_args().wheel)


if __name__ == "__main__":
    main()
