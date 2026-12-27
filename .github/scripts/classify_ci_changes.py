"""Route a complete PR diff. Only a verified documentation change selects nothing."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from check_profiles import GROUPS, affected_groups


_SHA = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_HEADER = re.compile(
    rb":([0-7]{6}) ([0-7]{6}) ([0-9a-f]{40}|[0-9a-f]{64}) "
    rb"([0-9a-f]{40}|[0-9a-f]{64}) ([A-Z])\Z"
)


def _allowed_document(path: str) -> bool:
    # README.md is package metadata. Some analysis designs are executable inputs.
    if path in {"AGENTS.md", "CONTRIBUTING.md", "README.zh-CN.md", "SECURITY.md", "SUPPORT.md",
                "analysis/acceleration_delivery.zh-CN.md", "analysis/historical_evidence.zh-CN.md"}:
        return True
    if path.startswith("docs/"):
        return path.endswith(".md")
    return path == "analysis/README.md" or bool(re.fullmatch(
        r"analysis/[^/]+_(?:report|usage|proofs|theorem)(?:\.zh-CN)?\.md", path
    ))


def classify_diff(raw: bytes) -> set[str]:
    """Read complete NUL-delimited --raw --no-renames output conservatively."""
    if not raw or not raw.endswith(b"\0"):
        return set(GROUPS)
    fields = raw[:-1].split(b"\0")
    if len(fields) % 2:
        return set(GROUPS)
    paths = []
    for index in range(0, len(fields), 2):
        header = _HEADER.fullmatch(fields[index])
        if header is None:
            return set(GROUPS)
        old_mode, new_mode, old_oid, new_oid, status = header.groups()
        # Renames include a deletion under --no-renames. Deleted sources may
        # have consumers that can no longer be identified in the checkout.
        added = status == b"A" and old_mode == b"000000" and not old_oid.strip(b"0")
        changed = status == b"M" and old_mode == b"100644" and bool(old_oid.strip(b"0"))
        if (not (added or changed) or new_mode != b"100644" or not new_oid.strip(b"0")
                or len(old_oid) != len(new_oid) or old_oid == new_oid):
            return set(GROUPS)
        try:
            path = fields[index + 1].decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            return set(GROUPS)
        if "\\" in path or any(part in {"", ".", ".."} for part in path.split("/")):
            return set(GROUPS)
        if not _allowed_document(path):
            paths.append(path)
    if not paths:
        return set()
    selected = affected_groups(paths)
    return selected if selected and selected <= GROUPS else set(GROUPS)


def _git(repo: Path, *arguments: str) -> bytes:
    return subprocess.run(
        ["git", "--no-pager", "-C", str(repo), *arguments],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
    ).stdout


def _sha(value: object) -> str:
    if not isinstance(value, str) or _SHA.fullmatch(value) is None or not value.strip("0"):
        raise ValueError("missing or invalid commit SHA")
    return value


def _pr_diff(repo: Path, event: object) -> bytes:
    if not isinstance(event, dict):
        raise ValueError("event must be an object")
    pull_request = event.get("pull_request")
    if not isinstance(pull_request, dict):
        raise ValueError("missing pull request")
    endpoints = []
    for endpoint in ("base", "head"):
        ref = pull_request.get(endpoint)
        if not isinstance(ref, dict):
            raise ValueError("missing pull request endpoint")
        commit = _sha(ref.get("sha"))
        verified = _git(repo, "rev-parse", "--verify", "--end-of-options", commit + "^{commit}").decode("ascii").strip()
        if verified != commit:
            raise ValueError("commit verification disagrees")
        endpoints.append(commit)
    if _git(repo, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise ValueError("history is incomplete")
    common = _git(repo, "merge-base", "--all", *endpoints).decode("ascii").splitlines()
    if len(common) != 1:
        raise ValueError("common ancestor is not unique")
    ancestor = _sha(common[0])
    return _git(
        repo, "diff", "--raw", "--no-abbrev", "-z", "--no-renames",
        "--no-ext-diff", "--no-textconv", "--ignore-submodules=none",
        ancestor, endpoints[1], "--",
    )


def classify_event(event_name: str, event_path: Path | None, repo: Path) -> set[str]:
    if event_name != "pull_request" or event_path is None:
        return set(GROUPS)
    try:
        event = json.loads(event_path.read_bytes())
        return classify_diff(_pr_diff(repo, event))
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        return set(GROUPS)


def pr_groups() -> set[str]:
    """Shared by the workflow classifier and scripts/check.py --ci."""
    if os.environ.get("MAXCOVER_FORCE_FULL", "").lower() == "true":
        return set(GROUPS)
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    return classify_event(os.environ.get("GITHUB_EVENT_NAME", ""),
                          Path(event_path) if event_path else None, Path.cwd())


def write_profile_output(groups: set[str], output_path: Path) -> str:
    """Publish fixed decisions only. Never interpolate changed paths into Actions."""
    if type(groups) is not set or not groups <= GROUPS:
        groups = set(GROUPS)
    profile = "full" if groups == GROUPS else "targeted" if groups else "docs"
    rust = "diagnostics" if "diagnostics" in groups else "contracts" if "rust" in groups else "skip"
    research = "numerical" if groups & {"coverage", "accel"} else "scipy" if "matching" in groups else "stdlib"
    with output_path.open("a", encoding="utf-8", newline="\n") as output:
        output.write(f"profile={profile}\nrust={rust}\nresearch={research}\n")
    return profile


def main() -> int:
    destination = os.environ.get("GITHUB_OUTPUT")
    if not destination:
        print("CI classification output is unavailable", file=sys.stderr)
        return 1
    try:
        groups = pr_groups()
        profile = write_profile_output(groups, Path(destination))
    except OSError:
        print("CI classification output could not be written", file=sys.stderr)
        return 1
    print(f"CI profile: {profile}, groups: {sorted(groups)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
