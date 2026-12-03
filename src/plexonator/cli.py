"""Command line entry. Heavy imports happen per branch so `--hook` stays instant."""
import os
import sys

REPO = "EmilSuuronen/plexonator"


def main():
    if getattr(sys, "frozen", False):
        # the bundle points LD_LIBRARY_PATH at its own libraries; tmux and the agents we start must load the
        # system's, or they fail (tmux: libtinfo version not found). This process loaded its own already.
        old = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
        os.environ.pop("LD_LIBRARY_PATH", None) if old is None else os.environ.__setitem__("LD_LIBRARY_PATH", old)
    args = sys.argv[1:]
    if "--hook" in args:
        from .hooks import hook
        hook(sys.stdin)
    elif "--version" in args:
        from . import __version__
        print("plexonator", __version__)
    elif "--selftest" in args:
        from .selftest import selftest
        selftest()
    elif "--install-hooks" in args or "--uninstall-hooks" in args:
        from .config import CLAUDE_SETTINGS
        from .hooks import install_hooks
        removing = "--uninstall-hooks" in args
        backup = install_hooks(CLAUDE_SETTINGS, remove=removing)
        print(f"{'Removed plexonator hooks from' if removing else 'Added plexonator hooks to'} {CLAUDE_SETTINGS}")
        print(f"Your settings from before the first install are kept in {backup}")
        print("Agents started from now on report their status." if not removing else "")
    elif "--update" in args:
        update()
    elif "--set" in args:
        set_option("".join(args[args.index("--set") + 1:][:1]))
    elif any(a.startswith("--pair") for a in args):
        from .server import pair_command
        pair_command(next(a for a in args if a.startswith("--pair")).partition("=")[2] or "launch")
    elif "--devices" in args:
        from .server import devices_command
        devices_command()
    elif "--unpair" in args:
        from .server import unpair
        name = " ".join(args[args.index("--unpair") + 1:])
        print(f"Unpaired {name}." if unpair(name) else f"No paired device is called {name!r}. See: plexonator --devices")
    elif sys.platform != "linux":
        sys.exit("plexonator supports Linux only for now")
    else:
        from .demo import DEMO
        demo = next((a.partition("=")[2] or "busy" for a in args if a.startswith("--demo")), None)
        if demo and demo not in DEMO:
            sys.exit(f"unknown demo: {demo} (choose from {', '.join(DEMO)})")
        if "--serve" in args:
            from .server import serve
            serve(demo)
        else:
            from .ui import Plexonator
            Plexonator(demo).run()


def set_option(pair):
    """--set key=value: the settings that have no place in the settings dialog."""
    from .config import CONFIG, DEFAULTS, load_json, save_json
    key, _, value = pair.partition("=")
    if key not in ("port", "folders", "notify_url"):
        sys.exit("usage: plexonator --set port=7433 | folders=~/code/app,~/code/site | notify_url=https://ntfy.sh/your-topic")
    try:
        value = type(DEFAULTS[key])(value)
    except ValueError:
        sys.exit(f"{key} must be a number")
    save_json(CONFIG, {**load_json(CONFIG, {}), key: value})
    print(f"{key} = {value!r}")


def newer(latest, current):
    """True when version `latest` is above `current` (both like 1.2.3)."""
    number = lambda v: tuple(int(part) for part in v.split("."))
    return number(latest) > number(current)


def update():
    """Install the newest release with the same script as a first install."""
    import json
    import os
    import tempfile
    import urllib.request

    from . import __version__
    if not getattr(sys, "frozen", False):
        sys.exit("--update is for the installed build. This copy runs from source: update it with git pull.")

    def get(url):
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "plexonator"}), timeout=20).read()
    try:
        latest = json.loads(get(f"https://api.github.com/repos/{REPO}/releases/latest"))["tag_name"].lstrip("v")
        if not newer(latest, __version__):
            return print(f"plexonator {__version__} is the newest version.")
        script = get(f"https://raw.githubusercontent.com/{REPO}/v{latest}/install.sh")
    except (OSError, ValueError, KeyError, TypeError) as e:
        sys.exit(f"Could not check for updates: {e}")
    print(f"Updating plexonator {__version__} to {latest}...")
    fd, path = tempfile.mkstemp(suffix=".sh")
    os.write(fd, script)
    os.close(fd)
    env = {**os.environ, "PLEXONATOR_VERSION": latest}
    # the bundle points the loader at its own libraries; curl and tar must get the system's back
    env.pop("LD_LIBRARY_PATH", None)
    if "LD_LIBRARY_PATH_ORIG" in env:
        env["LD_LIBRARY_PATH"] = env.pop("LD_LIBRARY_PATH_ORIG")
    os.execvpe("sh", ["sh", path], env)  # replaces this process: the build being overwritten is no longer running
