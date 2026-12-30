import os
import sys


def main() -> None:
    """The phone version on Android and with --phone, the full one everywhere else."""
    if hasattr(sys, "getandroidapilevel") or "ANDROID_ROOT" in os.environ or "--phone" in sys.argv:
        from .mobile import main as start
    else:
        from .ui.app import main as start
    start()


if __name__ == "__main__":
    main()
