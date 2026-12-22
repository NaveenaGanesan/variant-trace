"""Locations for workflows that require an editable project checkout."""

from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
ROOT = PACKAGE_ROOT.parents[1]
AGENT_SOURCE = PACKAGE_ROOT / "agent/investigation.py"
CITATION_SOURCE = PACKAGE_ROOT / "sources/citations.py"
