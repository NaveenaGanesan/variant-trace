"""Open the saved demo from a checkout without installing the Python package."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from variant_trace.demo.server import main


if __name__ == "__main__":
    main()
