#!/bin/sh
# plexonator installer: downloads the self-contained build, no Python or uv needed.
#   curl -fsSL https://raw.githubusercontent.com/EmilSuuronen/plexonator/main/install.sh | sh
# Re-run it to update. To uninstall: rm -rf ~/.local/share/plexonator ~/.local/bin/plexonator
set -eu

[ "$(uname -s)" = Linux ] || { echo "plexonator supports Linux and WSL only" >&2; exit 1; }
case "$(uname -m)" in
    x86_64 | amd64) arch=x86_64 ;;
    aarch64 | arm64) arch=aarch64 ;;
    *) echo "no prebuilt plexonator for $(uname -m); clone the repo and run ./plexonator.py with uv" >&2; exit 1 ;;
esac

# shortcut: no checksum check, the download is trusted as far as HTTPS to GitHub; add one if releases get mirrored
# --update names the version it found: "latest" can still point at the one before for a few minutes
release=${PLEXONATOR_VERSION:+download/v$PLEXONATOR_VERSION}
url="https://github.com/EmilSuuronen/plexonator/releases/${release:-latest/download}/plexonator-linux-$arch.tar.gz"
dest="${XDG_DATA_HOME:-$HOME/.local/share}/plexonator"
bin="$HOME/.local/bin"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

echo "Downloading plexonator ($arch)..."
if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$url" -o "$tmp/plexonator.tar.gz"
else
    wget -q "$url" -O "$tmp/plexonator.tar.gz"
fi
tar -xzf "$tmp/plexonator.tar.gz" -C "$tmp"
"$tmp/plexonator/plexonator" --version >/dev/null  # stop here, before replacing anything, if it cannot run on this system

mkdir -p "$(dirname "$dest")" "$bin"
rm -rf "$dest"
mv "$tmp/plexonator" "$dest"
ln -sf "$dest/plexonator" "$bin/plexonator"

echo "Installed: $bin/plexonator"
case ":$PATH:" in
    *":$bin:"*) echo "Run: plexonator        (try 'plexonator --demo' for made-up data)" ;;
    *) echo "Run: $bin/plexonator"
       echo "$bin is not on your PATH. Add this to your shell profile to type just 'plexonator':"
       echo "    export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
esac
