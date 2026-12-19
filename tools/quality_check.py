"""Run JARVIS offline quality checks without starting the desktop runtime."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def run(label: str, command: list[str], cwd: Path = ROOT, timeout: int = 180) -> bool:
    print(f"\n== {label} ==", flush=True)
    try:
        return subprocess.run(command, cwd=cwd, timeout=timeout, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"{label} could not finish: {type(exc).__name__}", file=sys.stderr)
        return False


def syntax() -> bool:
    try:
        files = subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", "*.py"],
            cwd=ROOT,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"Could not enumerate Python source: {type(exc).__name__}", file=sys.stderr)
        return False
    names = sorted(set(os.fsdecode(item) for item in files.split(b"\0") if item))
    if not names:
        print("No Python files found", file=sys.stderr)
        return False
    failures = 0
    for name in names:
        try:
            path = ROOT / name
            if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
                raise OSError("source path must be inside the checkout")
            compile(path.read_bytes(), name, "exec", dont_inherit=True)
        except SyntaxError as exc:
            print(f"{name}:{exc.lineno}: {exc.msg}", file=sys.stderr)
            failures += 1
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"{name}: cannot read or compile source ({type(exc).__name__})", file=sys.stderr)
            failures += 1
    print(f"Python syntax: {len(names) - failures}/{len(names)} passed", flush=True)
    return failures == 0


def frontend(label: str, directory: str, check_types: bool) -> bool:
    project = ROOT / directory
    node = shutil.which("node")
    vite = project / "node_modules/vite/bin/vite.js"
    tsc = project / "node_modules/typescript/bin/tsc"
    if not node or not vite.is_file() or (check_types and not tsc.is_file()):
        print(f"{label}: Node or dependencies missing; see docs/quality-watch.md", file=sys.stderr)
        return False
    try:
        with TemporaryDirectory(prefix="jarvis-quality-") as tmp:
            typed = not check_types or run(
                f"{label} TypeScript", [node, str(tsc), "--noEmit", "--incremental", "false"], project,
            )
            built = run(f"{label} production build", [node, str(vite), "build", "--outDir", tmp], project)
            return typed and built
    except OSError as exc:
        print(f"{label}: temporary output unavailable ({type(exc).__name__})", file=sys.stderr)
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", choices=["all", "python", "hud", "chat"], default="all", nargs="?")
    args = parser.parse_args()
    checks: list[tuple[str, bool]] = []
    if args.scope in ("all", "python"):
        checks.append(("Python syntax", syntax()))
        checks.append(("Python offline regressions", run("Offline regressions", [
            sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v",
        ])))
    if args.scope in ("all", "hud"):
        checks.append(("React HUD", frontend("React HUD", "JARVIS_HUD_V2", False)))
    if args.scope in ("all", "chat"):
        checks.append(("Chat Workspace", frontend("Chat Workspace", "JARVIS_CHAT_WORKSPACE", True)))
    lines = ["## JARVIS quality results", ""]
    failures = [label for label, ok in checks if not ok]
    print("\nQuality summary:", flush=True)
    for label, ok in checks:
        result = f"{'PASS' if ok else 'FAIL'}: {label}"
        print(result)
        lines.append(f"- {result}")
    if failures:
        next_step = (
            f"Open the failing step for details, then reproduce with "
            f"`python -B tools/quality_check.py {args.scope}`. Fix on a separate branch "
            "and rerun before merging."
        )
        print(next_step)
        lines += ["", next_step]
    coverage = "Not covered: live Windows desktop, microphone, WhatsApp, AI providers, website uptime."
    print(coverage)
    lines += ["", coverage]
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        try:
            with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
                summary.write("\n".join(lines) + "\n")
        except OSError:
            print("Could not write the GitHub job summary", file=sys.stderr)
    return int(not checks or bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
