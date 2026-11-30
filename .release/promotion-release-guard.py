#!/usr/bin/env python3
"""Fail-closed GitHub release/tag lookup and run-owned withdrawal."""
import json
import os
import re
import subprocess
import sys

REPO = "kyousuke33/TNSuite-BridgeX"
RC2 = "v0.5.0-build12-hotfix25-rc2"
WITHDRAWN = "v0.5-Build12-Hotfix16"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def run(*args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, text=True).stdout


def releases(tag):
    pages = json.loads(run("gh", "api", "--paginate", "--slurp",
                           f"repos/{REPO}/releases?per_page=100"))
    require(isinstance(pages, list) and all(isinstance(page, list) for page in pages), "RELEASE_LOOKUP_INVALID")
    records = [row for page in pages for row in page]
    require(all(isinstance(row, dict) and isinstance(row.get("tag_name"), str) for row in records), "RELEASE_LOOKUP_INVALID")
    return [row for row in records if row["tag_name"] == tag]


def refs(*patterns):
    result = {}
    for line in run("git", "ls-remote", "origin", *patterns).splitlines():
        sha, ref = line.split("\t")
        require(re.fullmatch(r"[0-9a-f]{40}", sha) and ref not in result, "REF_LOOKUP_INVALID")
        result[ref] = sha
    return result


def guard(mode, target, sha=None):
    require(os.environ["GITHUB_REPOSITORY"] == REPO, "WRONG_REPO")
    if mode == "assert-main":
        require(re.fullmatch(r"[0-9a-f]{40}", target), "BAD_SHA")
        require(refs("refs/heads/main") == {"refs/heads/main": target}, "MAIN_MOVED")
        return
    require(mode in ("assert-tag", "assert-absent", "withdraw"), "BAD_MODE")
    require(target in (RC2, WITHDRAWN), "BAD_TAG")
    ref = "refs/tags/" + target
    if mode == "assert-tag":
        require(sha and re.fullmatch(r"[0-9a-f]{40}", sha), "BAD_SHA")
        found = refs(ref, ref+"^{}")
        require(found.get(ref) and found.get(ref+"^{}", found[ref]) == sha, "TAG_SOURCE_MISMATCH")
        return
    records = releases(target)
    if mode == "withdraw":
        require(target == RC2, "WITHDRAW_SCOPE")
        require(len(records) <= 1, "AMBIGUOUS_RELEASE")
        if records:
            marker = "Promotion run: " + os.environ["GITHUB_RUN_ID"] + "/" + os.environ["GITHUB_RUN_ATTEMPT"]
            record = records[0]
            require(marker in (record.get("body") or "").splitlines() and
                    record.get("target_commitish") == os.environ["BRIDGEX_SOURCE_SHA"], "RELEASE_OWNERSHIP")
            tag_before = refs(ref, ref+"^{}")
            if tag_before:
                require(tag_before.get(ref) and tag_before.get(ref+"^{}", tag_before[ref]) ==
                        os.environ["BRIDGEX_SOURCE_SHA"], "TAG_OWNERSHIP")
            # If a draft has no tag, don't attempt to delete a nonexistent ref.
            args = ["gh", "release", "delete", target, "--repo", REPO, "--yes"]
            if tag_before:
                args.append("--cleanup-tag")
            run(*args)
        records = releases(target)
    require(not records, "RELEASE_PRESENT")
    require(not refs(ref, ref+"^{}"), "TAG_PRESENT")
    if mode == "withdraw":
        print("FAILED_PROMOTION_RELEASE_ABSENCE_VERIFIED=PASS")
    else:
        print("RELEASE_AND_TAG_ABSENT=PASS tag=" + target)


if __name__ == "__main__":
    try:
        guard(*sys.argv[1:])
    except (KeyError, ValueError, TypeError, subprocess.CalledProcessError, OSError) as exc:
        print("PROMOTION_RELEASE_GUARD=FAIL reason=" + str(exc), file=sys.stderr)
        sys.exit(42)
