#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["textual>=3.0", "psutil>=5.9", "segno>=1.5"]  # keep in step with pyproject.toml
# ///
"""plexonator: one-pane dashboard for AI coding agents and system resources (Linux).

Run:   ./plexonator.py            (needs uv; deps install themselves)
Demo:  ./plexonator.py --demo     (fake data, or --demo=calm)
Hooks: ./plexonator.py --install-hooks    (exact "needs you" status for Claude Code; --uninstall-hooks undoes it)
Serve: ./plexonator.py --serve    (a web page for your other devices; pair one with --pair=reply)
Test:  ./plexonator.py --selftest
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from plexonator.cli import main  # noqa: E402

main()
