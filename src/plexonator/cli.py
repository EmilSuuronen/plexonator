"""Command line entry. Heavy imports happen per branch so `--hook` stays instant."""
import sys


def main():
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
    elif sys.platform != "linux":
        sys.exit("plexonator supports Linux only for now")
    else:
        from .demo import DEMO
        from .ui import Plexonator
        demo = next((a.partition("=")[2] or "busy" for a in args if a.startswith("--demo")), None)
        if demo and demo not in DEMO:
            sys.exit(f"unknown demo: {demo} (choose from {', '.join(DEMO)})")
        Plexonator(demo).run()
