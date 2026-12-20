"""Release verification and presentation, not used by repository probes."""
from __future__ import annotations

import argparse
import difflib
import importlib.util
import io
import json
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any


def only_version_churn(adc, repo: Path, previous: str, tag: str, path: str, versions: set[str], previous_path: str | None = None) -> bool:
    """True when every changed line in a file carries a release version string."""
    if not versions:
        return False
    before = adc.git_output(repo, ["show", f"{previous}:{previous_path or path}"])
    after = adc.git_output(repo, ["show", f"{tag}:{path}"])
    if before is None or after is None:
        return False
    diff = "\n".join(difflib.unified_diff(before.splitlines(), after.splitlines(), n=0))
    changed = [
        line for line in diff.splitlines()
        if line[:1] in {"+", "-"} and not line.startswith(("+++", "---"))
    ]
    if not changed:
        return True
    return all(any(version in line for version in versions) for line in changed)


def changelog_section(text: str, version: str) -> str | None:
    """Return the notes for one version, from its heading to the next same-level heading."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.strip() == f"## {version}":
            start = index + 1
            break
    if start is None:
        return None
    end = len(lines)
    for index in range(start, len(lines)):
        if lines[index].startswith("## "):
            end = index
            break
    return "\n".join(lines[start:end])


def load_packaging_helper(adc) -> Any:
    # Load the reviewed helper beside this verifier, never code from the tag.
    path = adc.SKILL_ROOT / "scripts" / "adc_packaging.py"
    spec = importlib.util.spec_from_file_location("adc_packaging", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("plugin packaging helper unavailable")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def release_check(
    adc,
    repo: Path,
    tag: str,
    expect_core_digest: str | None = None,
    previous_tag: str | None = None,
    host_checks: bool = False,
) -> dict[str, Any]:
    """Gate a release on its own tag rather than on the working tree that produced it.

    Three questions the tag must answer for itself: does extracting it reproduce the
    digest the release publishes, does that extract pass distribution validation, and
    does every reference or asset it changed since the previous tag get named in its
    own notes. The extract is read-only here; running a test suite inside the directory
    under validation would create artifacts that fail it.
    """
    repo = repo.resolve()
    findings: dict[str, Any] = {
        "tag": tag,
        "previous_tag": previous_tag,
        "core_digest": None,
        "digest_expected": expect_core_digest.strip().lower() if expect_core_digest else None,
        "digest_match": None,
        "distribution_valid": None,
        "distribution_errors": [],
        "packaging_valid": None,
        "packaging_errors": [],
        "host_checks": [],
        "undescribed_files": [],
        "errors": [],
        "ok": False,
    }
    if not adc.git_output(repo, ["rev-parse", "--verify", f"{tag}^{{commit}}"]):
        findings["errors"].append(f"tag is not present in the repository: {adc.safe_diagnostic_label(tag)}")
        return findings

    with tempfile.TemporaryDirectory() as tmp:
        extract = Path(tmp) / "tag"
        extract.mkdir()
        archive = adc.git_bytes(repo, ["archive", tag], timeout=120)
        if archive is None:
            findings["errors"].append("could not extract the tag for verification")
            return findings
        try:
            with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
                bundle.extractall(extract, filter="data")
        except (tarfile.TarError, OSError) as exc:
            findings["errors"].append(f"could not read the tag archive: {exc.__class__.__name__}")
            return findings

        core = adc.distribution_core(extract)
        if not (core / "VERSION").exists():
            findings["errors"].append("the tag does not contain a distributable core at skills/anti-dark-code/ or legacy anti-dark-code/")
            return findings

        findings["core_digest"] = adc.core_digest(adc.managed_source_files(core))
        if findings["digest_expected"] is not None:
            findings["digest_match"] = findings["core_digest"] == findings["digest_expected"]

        errors, _warnings = adc.validate_skill(core, "distribution")
        findings["distribution_valid"] = not errors
        findings["distribution_errors"] = list(errors)

        if core.parent.name == "skills":
            packaging_errors = load_packaging_helper(adc).validate_package(extract, published_catalogs=True)
            findings["packaging_valid"] = not packaging_errors
            findings["packaging_errors"] = packaging_errors
            if host_checks and not packaging_errors and not errors:
                findings["host_checks"] = load_packaging_helper(adc).check_hosts(extract)

        version = (core / "VERSION").read_text(encoding="utf-8").strip()
        findings["version"] = version
        changelog = extract / "CHANGELOG.md"
        section = changelog_section(changelog.read_text(encoding="utf-8"), version) if changelog.exists() else None
        if section is None:
            findings["errors"].append(f"CHANGELOG.md has no section for version {version}")
        else:
            previous = previous_tag or adc.git_output(repo, ["describe", "--tags", "--abbrev=0", f"{tag}^"])
            findings["previous_tag"] = previous
            if previous:
                previous_prefix = "skills/anti-dark-code"
                previous_core_version = adc.git_output(repo, ["show", f"{previous}:{previous_prefix}/VERSION"])
                if previous_core_version is None:
                    previous_prefix = "anti-dark-code"
                    previous_core_version = adc.git_output(repo, ["show", f"{previous}:{previous_prefix}/VERSION"])
                current_prefix = core.relative_to(extract).as_posix()
                changed = adc.git_output(
                    repo, ["diff", "--name-only", f"{previous}..{tag}", "--",
                           "anti-dark-code/references", "anti-dark-code/assets",
                           "skills/anti-dark-code/references", "skills/anti-dark-code/assets"],
                ) or ""
                version_tokens = {token for token in (version, previous_core_version) if token}
                relatives = {line.split("anti-dark-code/", 1)[-1]
                             for line in changed.splitlines() if line.strip()}
                for relative in sorted(relatives):
                    before_path = f"{previous_prefix}/{relative}"
                    after_path = f"{current_prefix}/{relative}"
                    before = adc.git_bytes(repo, ["show", f"{previous}:{before_path}"])
                    after = adc.git_bytes(repo, ["show", f"{tag}:{after_path}"])
                    # A path-only move is documented once in MIGRATION.md; it
                    # must not hide any substantive edit made during that move.
                    if before is not None and before == after:
                        continue
                    if relative in section or Path(relative).name in section:
                        continue
                    if only_version_churn(adc, repo, previous, tag, after_path, version_tokens, before_path):
                        continue
                    findings["undescribed_files"].append(relative)

    findings["ok"] = (
        not findings["errors"]
        and not findings["undescribed_files"]
        and bool(findings["distribution_valid"])
        and findings["packaging_valid"] is not False
        and not any(check["status"] == "failed" for check in findings["host_checks"])
        and findings["digest_match"] is not False
    )
    return findings


def command_release_check(adc, args: argparse.Namespace) -> int:
    findings = release_check(
        adc,
        Path(args.repo).expanduser(),
        args.tag,
        expect_core_digest=args.expect_core_digest,
        previous_tag=args.previous_tag,
        host_checks=getattr(args, "host_checks", False),
    )
    print(json.dumps(findings, indent=2))
    if findings["ok"]:
        print(f"RELEASE OK: {args.tag} reproduces its core and describes its own changes")
        return 0
    for item in findings["errors"]:
        print(f"ERROR {item}")
    if findings["digest_match"] is False:
        print(f"ERROR tag core digest {findings['core_digest']} does not match the expected release digest")
    for item in findings["distribution_errors"]:
        print(f"ERROR distribution validation: {item}")
    for item in findings["undescribed_files"]:
        print(f"ERROR changed but not described in the release notes: {item}")
    return 1


