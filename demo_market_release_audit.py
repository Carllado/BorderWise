"""EXP-V15-020: Market Intelligence release audit."""

import hashlib
import json
import os
import re
import subprocess

from pathlib import Path


OUTPUT = Path(
    ".economic_cache/experiments/EXP-V15-020"
)

OUTPUT.mkdir(parents=True, exist_ok=True)

BASELINE = (
    "dcbcc4579420011180a5179e48e3d2c1d6020be6"
)

checks = []


def git(*args):
    return subprocess.check_output(
        ["git", *args],
        text=True,
    ).strip()


def check(name, condition):
    passed = bool(condition)

    checks.append({
        "check": name,
        "passed": passed,
    })

    print(
        f"{'PASS' if passed else 'FAIL'} | "
        f"{name}"
    )


print("=" * 70)
print("EXP-V15-020 | FINAL RELEASE AUDIT")
print("=" * 70)


print("\n===== REPOSITORY INTEGRITY =====")

check(
    "Correct development branch",
    git("branch", "--show-current")
    == "feature/market-intelligence",
)

check(
    "Local and remote development synchronized",
    git("rev-parse", "HEAD")
    == git(
        "rev-parse",
        "origin/feature/market-intelligence",
    ),
)

check(
    "Competition main preserved",
    git("rev-parse", "origin/main")
    == BASELINE,
)

check(
    "Competition release tag preserved",
    git("rev-parse", "v14.3.0^{commit}")
    == BASELINE,
)


print("\n===== EXPERIMENT EVIDENCE =====")

expected = {
    "EXP-V15-016": 68,
    "EXP-V15-017": 60,
    "EXP-V15-018": 56,
    "EXP-V15-019": 6,
}

experiment_results = {}

for experiment, count in expected.items():
    path = Path(
        ".economic_cache/experiments"
    ) / experiment / "validation_report.json"

    check(
        f"{experiment}: report exists",
        path.is_file(),
    )

    if not path.is_file():
        continue

    report = json.loads(path.read_text())

    if experiment == "EXP-V15-017":
        passed = report["checks_passed"]
        total = report["checks_total"]
    else:
        passed = report["passed"]
        total = report["total"]

    check(
        f"{experiment}: validation complete",
        passed == total == count,
    )

    experiment_results[experiment] = {
        "passed": passed,
        "total": total,
        "report_sha256": hashlib.sha256(
            path.read_bytes()
        ).hexdigest(),
    }


print("\n===== CSV ARTIFACT INTEGRITY =====")

csv_directory = Path(
    ".economic_cache/experiments/EXP-V15-016"
)

csv_report = json.loads(
    (
        csv_directory / "validation_report.json"
    ).read_text()
)

for item in csv_report["exports"]:
    path = csv_directory / item["filename"]

    valid = (
        path.is_file()
        and path.stat().st_size == item["bytes"]
        and hashlib.sha256(
            path.read_bytes()
        ).hexdigest() == item["sha256"]
    )

    check(
        f"CSV integrity: {item['filename']}",
        valid,
    )


print("\n===== SENSITIVE DATA AUDIT =====")

tracked = git("ls-files").splitlines()

sensitive_paths = []

for name in tracked:
    path = Path(name)

    if (
        any(
            part in {
                ".venv",
                ".economic_cache",
                "__pycache__",
                ".pytest_cache",
            }
            for part in path.parts
        )
        or path.name == "secrets.toml"
        or (
            path.name.startswith(".env")
            and path.name != ".env.example"
        )
        or path.suffix in {
            ".pem",
            ".key",
            ".p12",
        }
    ):
        sensitive_paths.append(name)

check(
    "No sensitive tracked paths",
    not sensitive_paths,
)

if sensitive_paths:
    print("Review paths:", sensitive_paths)

key = os.environ.get("FRED_API_KEY", "")

key_matches = []
literal_matches = []

pattern = re.compile(
    r"""(?:FRED_API_KEY|api_key)\s*[:=]\s*"""
    r"""["'][a-z0-9]{32}["']""",
    re.IGNORECASE,
)

for name in tracked:
    path = Path(name)

    if not path.is_file():
        continue

    if path.suffix not in {
        ".py", ".md", ".txt",
        ".json", ".toml", ".yaml",
        ".yml", ".sh",
    }:
        continue

    content = path.read_text(
        errors="ignore"
    )

    if key and key in content:
        key_matches.append(name)

    # Test fixtures may intentionally contain
    # dummy credentials.
    if (
        "tests" not in path.parts
        and pattern.search(content)
    ):
        literal_matches.append(name)

check(
    "No configured API key in tracked text",
    not key_matches,
)

check(
    "No suspicious literal API keys outside tests",
    not literal_matches,
)

if key_matches or literal_matches:
    print(
        "Review files:",
        sorted(
            set(key_matches + literal_matches)
        ),
    )

print(
    "Current environment key configured:",
    bool(key),
)


print("\n===== IGNORE RULES =====")

for path in [
    ".economic_cache/example.json",
    ".streamlit/secrets.toml",
    ".env",
    ".venv/example",
]:
    result = subprocess.run(
        ["git", "check-ignore", "-q", path]
    )

    check(
        f"Ignored: {path}",
        result.returncode == 0,
    )


print("\n===== DEPENDENCY AUDIT =====")

result = subprocess.run(
    ["python", "-m", "pip", "check"],
    capture_output=True,
    text=True,
)

print(result.stdout.strip())

check(
    "Dependency consistency",
    result.returncode == 0,
)


passed = sum(
    item["passed"] for item in checks
)

report = {
    "experiment": "EXP-V15-020",
    "audited_commit": git("rev-parse", "HEAD"),
    "competition_commit": BASELINE,
    "tracked_files": len(tracked),
    "experiment_results": experiment_results,
    "environment_key_configured": bool(key),
    "checks": checks,
    "passed": passed,
    "total": len(checks),
}

(OUTPUT / "validation_report.json").write_text(
    json.dumps(report, indent=2)
)

print("\n===== FINAL AUDIT RESULTS =====")

print(f"Tracked files: {len(tracked)}")
print(f"Checks: {passed}/{len(checks)}")
print("Report:", OUTPUT / "validation_report.json")

assert passed == len(checks)
