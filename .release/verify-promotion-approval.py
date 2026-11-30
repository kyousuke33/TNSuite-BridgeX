#!/usr/bin/env python3
"""Validate the existing issue #18 Owner approval, not a machine AV scan."""
import json
import os
import re
import sys


def expected_body(env):
    fields = ("BRIDGEX_SOURCE_SHA", "BUILD_RUN_ID", "INSTALLER_SHA256", "PORTABLE_SHA256")
    for key, pattern in zip(fields, (r"[0-9a-f]{40}", r"[1-9][0-9]*", r"[0-9a-f]{64}", r"[0-9a-f]{64}")):
        if not re.fullmatch(pattern, env[key]):
            raise ValueError("invalid " + key)
    return "\n".join((
        "BRIDGEX_RC2_RELEASE_APPROVAL_V1",
        "SOURCE_SHA=" + env["BRIDGEX_SOURCE_SHA"],
        "BUILD_RUN_ID=" + env["BUILD_RUN_ID"],
        "SETUP_SHA256=" + env["INSTALLER_SHA256"],
        "PORTABLE_SHA256=" + env["PORTABLE_SHA256"],
        "SETUP_VT=https://www.virustotal.com/gui/file/" + env["INSTALLER_SHA256"],
        "PORTABLE_VT=https://www.virustotal.com/gui/file/" + env["PORTABLE_SHA256"],
        "SETUP_AV_MALICIOUS=0",
        "SETUP_AV_SUSPICIOUS=0",
        "PORTABLE_AV_MALICIOUS=0",
        "PORTABLE_AV_SUSPICIOUS=0",
        "EXACT_REPORTS_INDEPENDENTLY_REVIEWED=YES",
        "EXACT_CANDIDATE_OWNER_UAT=PASS",
        "UNSIGNED_MANUAL_RC2_PUBLICATION=APPROVED",
    ))


def validate(comment, env):
    if not re.fullmatch(r"[1-9][0-9]*", env["APPROVAL_COMMENT_ID"]):
        raise ValueError("invalid approval id")
    if comment.get("id") != int(env["APPROVAL_COMMENT_ID"]):
        raise ValueError("approval id mismatch")
    if comment.get("issue_url") != "https://api.github.com/repos/" + env["GITHUB_REPOSITORY"] + "/issues/18":
        raise ValueError("wrong issue")
    user = comment.get("user") or {}
    if (user.get("type") != "User" or
            user.get("login", "").casefold() != env["OWNER_LOGIN"].casefold() or
            comment.get("author_association") != "OWNER"):
        raise ValueError("not repository Owner")
    if comment.get("body", "").replace("\r\n", "\n").strip() != expected_body(env):
        raise ValueError("approval body does not bind exact candidate/AV/UAT/authorization")


if __name__ == "__main__":
    try:
        validate(json.load(sys.stdin), os.environ)
    except (ValueError, KeyError, TypeError) as exc:
        print("OWNER_CANDIDATE_APPROVAL=FAIL: " + str(exc), file=sys.stderr)
        sys.exit(42)
    print("OWNER_CANDIDATE_APPROVAL=PASS")
    print("AV_EVIDENCE=OWNER_ATTESTED_REPORT_REVIEW_NOT_MACHINE_SCAN")
