"""Serve only the static demo directory on localhost."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import as_file, files
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    source_directory = Path(__file__).resolve().parent / "web"
    assets = source_directory if source_directory.is_dir() else files("variant_trace_demo")
    with as_file(assets) as directory:
        if not (directory / "data/cases.json").exists():
            parser.error("Demo bundle missing. Reinstall the package or rebuild it from the project checkout.")
        handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
            print(f"VariantTrace demo: http://127.0.0.1:{server.server_port}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
