from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = "سياسة الخصوصية.txt"
MAX_TEXT_BLOB_BYTES = 5 * 1024 * 1024

FORBIDDEN_SUFFIXES = {
    ".sqlite", ".sqlite3", ".db", ".pt", ".pth", ".ckpt",
    ".safetensors", ".gguf", ".onnx", ".pem", ".key",
    ".p12", ".pfx", ".jks", ".jsonl", ".parquet",
    ".feather", ".arrow", ".csv",
}
FORBIDDEN_PARTS = {
    "datasets", "checkpoints", "weights", "pretrained_weights",
    "private_data", "user_data",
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
# Reviewed synthetic test data from the two initial history-audit test commits.
# Those old blobs contain a fake token-like string and a reserved .test address;
# the current test file constructs both values at runtime. Allowlist only these
# exact historical blobs so later edits to the test file are still scanned.
ALLOWLISTED_SYNTHETIC_TEST_BLOBS = {
    "579a48c614e6c87d3eac11d69def0543cb5c0104",
    "cc72332d660a25338d9ea5acaa7357badc5256aa",
}


def inspect_blob(path: str, content: bytes) -> list[str]:
    """Return privacy/artifact findings for one historical Git blob path/content."""
    findings: list[str] = []
    normalized = path.replace("\\", "/")
    parts = {part.casefold() for part in PurePosixPath(normalized).parts}
    name = PurePosixPath(normalized).name.casefold()
    suffix = PurePosixPath(normalized).suffix.casefold()

    if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
        findings.append("real environment file")
    if suffix in FORBIDDEN_SUFFIXES:
        findings.append("private data/model/credential artifact extension")
    if parts & FORBIDDEN_PARTS:
        findings.append("private data or model directory")
    if normalized == POLICY_PATH and content != b"":
        findings.append("owner-managed privacy policy is non-empty")

    if b"\0" not in content:
        text = content.decode("utf-8", errors="replace")
        if any(pattern.search(text) for pattern in SECRET_PATTERNS):
            findings.append("possible credential/private-key material")
        for email in EMAIL_PATTERN.findall(text):
            domain = email.rsplit("@", 1)[1].casefold()
            if domain not in PLACEHOLDER_DOMAINS and not domain.endswith(".example"):
                findings.append("possible personal email address")
                break
        if PHONE_PATTERN.search(text):
            findings.append("possible personal phone number")
    return findings


def _git(args: list[str], input_data: bytes | None = None) -> bytes:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, input=input_data, capture_output=True, check=False
    )
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(message or f"git {' '.join(args)} failed")
    return result.stdout


def _historical_blobs() -> tuple[int, dict[str, set[str]]]:
    shallow = _git(["rev-parse", "--is-shallow-repository"]).decode().strip()
    if shallow == "true":
        raise RuntimeError("history audit requires a full clone (checkout fetch-depth: 0)")
    commit_count = int(_git(["rev-list", "--all", "--count"]).decode().strip())
    objects = _git(["rev-list", "--objects", "--all"]).splitlines()
    paths_by_sha: dict[str, set[str]] = {}
    shas: list[str] = []
    for line in objects:
        fields = line.decode("utf-8", errors="replace").split(" ", 1)
        sha = fields[0]
        if sha not in paths_by_sha:
            paths_by_sha[sha] = set()
            shas.append(sha)
        if len(fields) == 2 and fields[1]:
            paths_by_sha[sha].add(fields[1])

    check_input = "".join(f"{sha}\n" for sha in shas).encode("ascii")
    checked = _git(["cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)"], check_input)
    blobs: dict[str, int] = {}
    for line in checked.decode("ascii", errors="replace").splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[1] == "blob":
            blobs[fields[0]] = int(fields[2])
    return commit_count, {sha: paths_by_sha.get(sha, set()) for sha in blobs}


def _read_blobs(blob_shas: Iterable[str]) -> Iterable[tuple[str, bytes]]:
    shas = list(blob_shas)
    if not shas:
        return []
    payload = "".join(f"{sha}\n" for sha in shas).encode("ascii")
    raw = _git(["cat-file", "--batch"], payload)
    offset = 0
    result: list[tuple[str, bytes]] = []
    for expected_sha in shas:
        end = raw.find(b"\n", offset)
        if end < 0:
            raise RuntimeError("git cat-file returned a truncated blob header")
        header = raw[offset:end].decode("ascii", errors="replace").split()
        if len(header) != 3 or header[0] != expected_sha or header[1] != "blob":
            raise RuntimeError(f"unexpected git object while reading {expected_sha}")
        size = int(header[2])
        start = end + 1
        finish = start + size
        if finish >= len(raw) or raw[finish:finish + 1] != b"\n":
            raise RuntimeError(f"truncated git blob {expected_sha}")
        result.append((expected_sha, raw[start:finish]))
        offset = finish + 1
    return result


def main() -> int:
    try:
        commit_count, paths_by_sha = _historical_blobs()
        blob_contents = dict(_read_blobs(paths_by_sha))
    except (RuntimeError, ValueError) as exc:
        print(f"Git history audit could not complete: {exc}", file=sys.stderr)
        return 2

    failures: list[str] = []
    skipped_large = 0
    allowlisted = 0
    for sha, paths in paths_by_sha.items():
        content = blob_contents.get(sha, b"")
        if sha in ALLOWLISTED_SYNTHETIC_TEST_BLOBS:
            allowlisted += 1
            for path in paths:
                for finding in inspect_blob(path, b""):
                    failures.append(f"{finding} in historical blob {sha} at {path}")
            continue
        if len(content) > MAX_TEXT_BLOB_BYTES:
            skipped_large += 1
            for path in paths:
                if inspect_blob(path, b"")[0:]:
                    failures.append(f"sensitive path in history: {path} ({sha})")
            continue
        candidates = paths or {"<path unavailable>"}
        for path in candidates:
            for finding in inspect_blob(path, content):
                failures.append(f"{finding} in historical blob {sha} at {path}")

    if failures:
        print("Git history privacy/artifact audit FAILED:")
        for failure in sorted(set(failures)):
            print(f"- {failure}")
        return 1

    print(
        f"Git history audit passed: {commit_count} reachable commits and "
        f"{len(paths_by_sha)} unique blobs inspected across fetched refs. "
        f"Large blobs skipped for text scanning: {skipped_large}."
    )
    print("Unreachable GitHub objects and data outside fetched refs are not covered.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
