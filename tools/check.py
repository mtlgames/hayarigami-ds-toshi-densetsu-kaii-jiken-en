"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it.

    python -X utf8 tools/check.py            # fast tests (ROM tests skip when rom/ is absent)
    python -X utf8 tools/check.py --slow     # also the slow tests (full rebuilds)

Runs each tests/test_*.py in its own pytest, up to 4 at a time, then tools/lint.py and tools/batches.py lint once
they exist. Test files must not write to a shared path. The built ROM has its own check, tools/rom_check.py."""
import concurrent.futures
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
NO_TESTS = 5  # pytest's exit code for a file whose tests are all deselected


def run_tests(path):
    args = PY + ["-m", "pytest", "-q", "-p", "no:cacheprovider", str(path)]
    if "--slow" not in sys.argv:
        args += ["-m", "not slow"]
    done = subprocess.run(args, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace")  # a harness can hand us an invalid stdin (WinError 6)
    return path.name, done.returncode, done.stdout


def main():
    failed, lints = [], []
    for tool, extra in (("lint.py", []), ("batches.py", ["lint"])):
        path = ROOT / "tools" / tool
        if path.exists() and (tool != "batches.py" or (ROOT / "work" / "tl").exists() or (ROOT / "script").exists()):
            lints.append((tool, subprocess.Popen(PY + [str(path)] + extra, cwd=ROOT, stdout=subprocess.PIPE,
                                                 stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for name, rc, output in pool.map(run_tests, sorted((ROOT / "tests").glob("test_*.py"))):
            ok = rc in (0, NO_TESTS)
            print(f"{name}: {output.strip().splitlines()[-1] if ok and output.strip() else 'exit ' + str(rc)}")
            if not ok:
                print(output)
                failed.append(name)
    for tool, running in lints:
        print(running.communicate()[0].strip())
        if running.returncode:
            failed.append(tool)
    if failed:
        print("failed:", ", ".join(failed))
        return 1
    print("check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
