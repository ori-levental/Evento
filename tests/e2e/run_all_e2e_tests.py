"""
Stage 5 (שלב ה') Master E2E Test Runner:
Executes all 10 Playwright System / Integration tests against the running Evento site
and prints a dated pass/fail summary report.
"""

import glob
import os
import subprocess
import sys
from datetime import datetime


def main() -> int:
    e2e_dir = os.path.dirname(os.path.abspath(__file__))
    test_files = sorted(glob.glob(os.path.join(e2e_dir, "test_*.py")))
    target_url = os.environ.get("EVENTO_E2E_URL", "http://localhost:8080")

    print("=" * 68)
    print(f"Evento Stage 5 E2E Test Suite (Playwright) - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Target URL: {target_url}")
    print(f"Discovered {len(test_files)} E2E test files")
    print("=" * 68)

    passed = 0
    failed = []
    for path in test_files:
        name = os.path.basename(path)
        print(f"\n>>> Running {name} ...")
        env = dict(os.environ)
        env["PYTHONPATH"] = e2e_dir + os.pathsep + env.get("PYTHONPATH", "")
        result = subprocess.run([sys.executable, path], env=env)
        if result.returncode == 0:
            passed += 1
        else:
            failed.append(name)

    print("\n" + "=" * 68)
    print(f"SUMMARY: {passed}/{len(test_files)} PASSED | {len(failed)} FAILED")
    if failed:
        print("Failed tests:", ", ".join(failed))
    print("=" * 68)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
