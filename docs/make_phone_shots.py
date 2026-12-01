#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["textual>=3.0", "psutil>=5.9", "segno>=1.5", "playwright"]  # keep in step with pyproject.toml
# ///
"""Regenerate the website's phone screenshots from demo data: ./docs/make_phone_shots.py
Needs a Playwright Chromium once: uv run --with playwright playwright install chromium"""
import socket
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from playwright.sync_api import sync_playwright  # noqa: E402

from plexonator import config, server  # noqa: E402

OUT = Path(__file__).parent / "shots"
config.REMOTE = Path(tempfile.mkdtemp()) / "remote.json"  # never this computer's paired devices
socket.gethostname = lambda: "workstation"  # not this computer's name
server.installed = lambda cfg: ["claude", "codex"]
public = server.public
server.public = lambda r: {**public(r), "control": not r.get("sub")}  # demo rows have no pane to type into

httpd = server.make_server(0, demo="busy")
httpd.remote.start()
threading.Thread(target=httpd.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{httpd.server_address[1]}"

with sync_playwright() as p:
    page = p.chromium.launch().new_page(viewport={"width": 360, "height": 720}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page.goto(f"{url}/#pair={server.new_pairing('launch')}")
    page.wait_for_timeout(3200)  # past the "paired" note
    page.screenshot(path=OUT / "phone-list.png")
    page.click(".agent.needs")
    page.wait_for_timeout(1500)
    page.screenshot(path=OUT / "phone-chat.png")
    page.click("header .icon[title=Terminal]")
    page.wait_for_timeout(800)
    page.screenshot(path=OUT / "phone-pane.png")
print("wrote", *sorted(OUT.glob("phone-*.png")))
