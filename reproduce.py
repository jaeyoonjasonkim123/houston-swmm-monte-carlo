"""See README.md. Default verifies saved data; --rerun writes to a new folder."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DLL = Path("swmm5.dll")
EXPECTED = "4d2af1b7c758c8f6682969c8187f089f2ed0c1632d50f6cb3891d91fafe517df"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", type=Path, help="New output directory for a fresh run")
    parser.add_argument("--dll", type=Path, default=DLL, help="64-bit EPA SWMM 5.2.0 DLL")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--draws", type=int, default=128, help="Draws per design")
    parser.add_argument("--allow-compatible-engine", action="store_true", help="Test an alternative SWMM 5.2 engine; results may differ")
    args = parser.parse_args()

    for line in (ROOT / "SHA256SUMS.txt").read_text().splitlines():
        check, fn = line.split("  ", 1)
        if digest(ROOT / fn) != check:
            raise SystemExit("File mismatch: " + fn)
    print("Saved package verified.", flush=True)
    if not args.rerun:
        return
    dll = args.dll.resolve()
    if not dll.is_file():
        raise SystemExit("Supply a 64-bit EPA SWMM 5.2 DLL with --dll.")
    if digest(dll) != EXPECTED:
        if not args.allow_compatible_engine:
            raise SystemExit("DLL hash differs from the archived 5.2.0 engine. To test a compatible build, explicitly pass --allow-compatible-engine.")
        print("WARNING: testing another SWMM 5.2 build. Numerical outputs may differ.", flush=True)
    if min(args.draws, args.workers) < 1:
        raise SystemExit("Provide positive counts.")
    work = args.rerun.resolve()
    work.mkdir(parents=True, exist_ok=False)
    for part in ["source", "scripts"]:
        shutil.copytree(ROOT / part, work / part, ignore=shutil.ignore_patterns("__pycache__"))

    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", PYTHONUTF8="1")
    def script(name, *arguments):
        subprocess.run([sys.executable, str(work / "scripts" / (name + ".py")),
                        *map(str, arguments)], check=True, cwd=work, env=env)

    script("checks", dll, args.workers)
    script("stability", dll, args.workers)
    script("pilot", dll, args.draws, args.workers)
    script("analysis")
    script("audit")
    script("figure")
    print("Results:", work / "output")


if __name__ == "__main__":
    main()

