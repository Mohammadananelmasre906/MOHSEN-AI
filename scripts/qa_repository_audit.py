from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = Path("سياسة الخصوصية.txt")

FORBIDDEN_SUFFIXES = {
    ".sqlite",
    ".sqlite3",
    ".db",
    ".pt",
    ".pth",
    ".ckpt",
    ".safetensors",
    ".gguf",
    ".onnx",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".jsonl",
    ".parquet",
    ".feather",
    ".arrow",
    ".csv",
}
FORBIDDEN_PARTS = {
    "datasets",
    "checkpoints",
    "weights",
    "pretrained_weights",
    "private_data",
    "user_data",
}
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{24,}\b"),
)
EMAIL_PATTERN = re.compile(r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b")
PHONE_PATTERN = re.compile(r"(?<!\w)\+\d{1,3}(?:[ .()-]*\d){8,14}(?!\w)")
PLACEHOLDER_DOMAINS = {"example.com", "example.org", "example.net"}


def main() -> int:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        print(result.stderr.decode("utf-8", errors="replace"), file=sys.stderr)
        return 2

    tracked = [
        Path(item.decode("utf-8"))
        for item in result.stdout.split(b"\0")
        if item
    ]
    failures: list[str] = []

    for relative in tracked:
        name = relative.name.casefold()
        parts = {part.casefold() for part in relative.parts}
        if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
            failures.append(f"real environment file is tracked: {relative}")
        if relative.suffix.casefold() in FORBIDDEN_SUFFIXES:
            failures.append(f"private data/model/credential artifact is tracked: {relative}")
        if parts & FORBIDDEN_PARTS:
            failures.append(f"private data or model directory is tracked: {relative}")

        absolute = ROOT / relative
        if absolute.is_symlink():
            resolved = absolute.resolve()
            if ROOT != resolved and ROOT not in resolved.parents:
                failures.append(f"tracked symlink escapes repository: {relative}")
            continue
        if not absolute.is_file():
            continue

        try:
            content = absolute.read_bytes()
        except OSError as exc:
            failures.append(f"cannot inspect tracked file {relative}: {type(exc).__name__}")
            continue

        if relative == POLICY_PATH and content != b"":
            failures.append("the owner-managed privacy policy is no longer empty")

        if b"\0" in content:
            continue
        text = content.decode("utf-8", errors="replace")

        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                failures.append(f"possible credential/private-key material in: {relative}")
                break

        for email in EMAIL_PATTERN.findall(text):
            domain = email.rsplit("@", 1)[1].casefold()
            if domain not in PLACEHOLDER_DOMAINS and not domain.endswith(".example"):
                failures.append(f"possible personal email address in tracked file: {relative}")
                break

        if PHONE_PATTERN.search(text):
            failures.append(f"possible personal phone number in tracked file: {relative}")

    gitignore = ROOT / ".gitignore"
    if not gitignore.is_file():
        failures.append(".gitignore is missing")
    else:
        rules = set(gitignore.read_text(encoding="utf-8").splitlines())
        required = {".env", ".env.*", "!.env.example", "datasets/", "checkpoints/", "weights/", "*.sqlite3", "*.db"}
        missing = sorted(required - rules)
        if missing:
            failures.append(f".gitignore is missing required protections: {', '.join(missing)}")

    if not (ROOT / POLICY_PATH).is_file():
        failures.append("the owner-managed privacy policy file is missing")

    if failures:
        print("Repository privacy/artifact audit FAILED:")
        for failure in sorted(set(failures)):
            print(f"- {failure}")
        return 1

    print(
        f"Repository audit passed for {len(tracked)} tracked files. "
        "No known secret patterns, personal contact details, private datasets, "
        "model checkpoints, real .env files, or non-empty privacy policy were detected."
    )
    print("This is a heuristic repository-content scan, not a guarantee about Git history or commit metadata.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
