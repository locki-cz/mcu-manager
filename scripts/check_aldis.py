"""Check Aldis without automatically installing a new executable."""
from pathlib import Path
import stat
import subprocess
import sys


def repair_rules(path, dry_run):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1:
        raise SystemExit(f"Unexpected Aldis rules file; inspect manually: {path}")
    if stat.S_IMODE(info.st_mode) != 0o600:
        return
    print(f"Aldis udev permissions: {path} needs 0644")
    if not dry_run:
        subprocess.run(["sudo", "chmod", "0644", "--", str(path)], check=True)
        if stat.S_IMODE(path.stat().st_mode) != 0o644:
            raise SystemExit("Failed to repair Aldis udev permissions.")


def advise(binary):
    try:
        result = subprocess.run([str(binary), "self-update", "--check"], capture_output=True,
                                text=True, timeout=12)
    except (OSError, subprocess.TimeoutExpired):
        result = None
    if result and not result.returncode:
        output = result.stdout + result.stderr
        if "already up to date" in output:
            print("Aldis is up to date.")
            return
        if "a newer release is available:" in output:
            print("\n*** WARNING: ALDIS UPDATE AVAILABLE ***", file=sys.stderr)
            print("After installation, while the printer and agent are idle, run:\n", file=sys.stderr)
            print("~/aldis/aldis self-update\n", file=sys.stderr)
            return
    print("WARNING: Could not verify the latest Aldis version. Check manually:\n"
          "~/aldis/aldis self-update --check", file=sys.stderr)


if __name__ == "__main__":
    repair_rules(Path("/etc/udev/rules.d/80-aldis.rules"), sys.argv[1:] != ["false"])
    advise(Path.home() / "aldis/aldis")
