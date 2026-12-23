"""Find a suitable installed Python, or install NumPy only in the kit's environment."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".hme-runtime"
CHILD = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
VERSION = "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"
NUMPY = ("import sys,numpy as n; "
         "v=tuple(map(int,n.__version__.split('.')[:2])); "
         "sys.exit(0 if sys.version_info >= (3,10) and v >= (1,24) and v < (3,0) else 1)")


def installed():
    candidates = [CHILD, Path(sys.executable)]
    if os.environ.get("VIRTUAL_ENV"):
        candidates.append(Path(os.environ["VIRTUAL_ENV"]) / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    if os.name == "nt" and shutil.which("py.exe"):
        try:
            listed = subprocess.run(["py.exe", "-0p"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, errors="replace", timeout=15)
            for line in listed.stdout.splitlines():
                match = re.search(r'([A-Za-z]:\\.*?python(?:3(?:\.\d+)?)?t?\.exe)\s*$', line.strip(), re.I)
                if match:
                    candidates.append(Path(match.group(1)))
        except (OSError, subprocess.TimeoutExpired):
            pass
    return list(dict.fromkeys(p for p in candidates if p.is_file()))


def works(interpreter, check):
    try:
        return subprocess.run([str(interpreter), "-c", check], timeout=25, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def main():
    interpreters = installed()
    python = next((p for p in interpreters if works(p, NUMPY)), None)
    if python is None:
        creator = next((p for p in interpreters if p != CHILD and works(p, VERSION)), None)
        if creator is None:
            print("Install 64-bit Python 3.10 or newer on the ZBook, then open START-HERE.cmd again.")
            return 1
        print("Setting up NumPy in this kit's own environment (first run only)...", flush=True)
        subprocess.run([str(creator), "-m", "venv", str(VENV)], check=True)
        subprocess.run([str(CHILD), "-m", "pip", "--disable-pip-version-check", "--no-input", "install",
                        "--only-binary=:all:", "numpy>=1.24,<3"], check=True)
        python = CHILD
    return subprocess.call([str(python), "-u", str(ROOT / "study.py")] + sys.argv[1:], cwd=str(ROOT))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError) as exc:
        print("Setup stopped: " + str(exc), file=sys.stderr)
        print("Use an installed Python 3.10+ with NumPy, or restore package-index access and relaunch.",
              file=sys.stderr)
        sys.exit(1)
