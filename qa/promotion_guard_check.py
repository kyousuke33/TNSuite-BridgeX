#!/usr/bin/env python3
"""Exact approval and withdrawal regression, using only existing QA stdlib allowlist."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def approval_cases():
    env = dict(os.environ, BRIDGEX_SOURCE_SHA="a"*40, BUILD_RUN_ID="123",
               INSTALLER_SHA256="b"*64, PORTABLE_SHA256="c"*64,
               APPROVAL_COMMENT_ID="321", GITHUB_REPOSITORY="kyousuke33/TNSuite-BridgeX",
               OWNER_LOGIN="kyousuke33")
    body = r"\n".join(("BRIDGEX_RC2_RELEASE_APPROVAL_V1", "SOURCE_SHA="+"a"*40,
        "BUILD_RUN_ID=123", "SETUP_SHA256="+"b"*64, "PORTABLE_SHA256="+"c"*64,
        "SETUP_VT=https://www.virustotal.com/gui/file/"+"b"*64,
        "PORTABLE_VT=https://www.virustotal.com/gui/file/"+"c"*64,
        "SETUP_AV_MALICIOUS=0", "SETUP_AV_SUSPICIOUS=0",
        "PORTABLE_AV_MALICIOUS=0", "PORTABLE_AV_SUSPICIOUS=0",
        "EXACT_REPORTS_INDEPENDENTLY_REVIEWED=YES", "EXACT_CANDIDATE_OWNER_UAT=PASS",
        "UNSIGNED_MANUAL_RC2_PUBLICATION=APPROVED"))
    fixture = ('{"id":321,"issue_url":"https://api.github.com/repos/kyousuke33/TNSuite-BridgeX/issues/18",'
               '"user":{"type":"User","login":"kyousuke33"},"author_association":"OWNER","body":"' + body + '"}')
    cases = [("exact", fixture, True)]
    for old, new in (("a"*40, "d"*40), ("b"*64, "d"*64), ("c"*64, "d"*64),
                     ("BUILD_RUN_ID=123", "BUILD_RUN_ID=124"), ("SETUP_AV_MALICIOUS=0", "SETUP_AV_MALICIOUS=1"),
                     ("EXACT_CANDIDATE_OWNER_UAT=PASS", "EXACT_CANDIDATE_OWNER_UAT=UNKNOWN"),
                     ("UNSIGNED_MANUAL_RC2_PUBLICATION=APPROVED", "UNSIGNED_MANUAL_RC2_PUBLICATION=HOLD"),
                     ('"id":321', '"id":322'), ('issues/18"', 'issues/180"'),
                     ('"author_association":"OWNER"', '"author_association":"MEMBER"'),
                     ('"login":"kyousuke33"', '"login":"attacker"'),
                     ('EXACT_REPORTS_INDEPENDENTLY_REVIEWED=YES', 'EXACT_REPORTS_INDEPENDENTLY_REVIEWED=NO')):
        assert old in fixture
        cases.append((old, fixture.replace(old, new, 1), False))
    for name, payload, ok in cases:
        p = subprocess.run(["python3", str(ROOT/".release/verify-promotion-approval.py")],
                           input=payload, env=env, capture_output=True, text=True)
        assert (p.returncode == 0) == ok, (name, p.stdout, p.stderr)
        assert ("OWNER_CANDIDATE_APPROVAL=PASS" in p.stdout) == ok
    print("PROMOTION_APPROVAL_CASES=PASS count=" + str(len(cases)))


def withdrawal_cases():
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        gh = tmp / "gh"
        gh.write_text("""#!/bin/bash
if [[ "$1" == api ]]; then
  [[ "$CASE" != api_failure ]] || exit 1
  if [[ "$CASE" == unrelated ]]; then
    printf '%s\\n' '[[{"tag_name":"v0.5.0-build12-hotfix25-rc2","body":"unrelated","target_commitish":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}]]'
  elif [[ "$CASE" == delete_failure || "$CASE" == residual_release || "$CASE" == success || "$CASE" == foreign_tag ]]; then
    if [[ ! -e "$MOCK_ROOT/deleted" || "$CASE" == residual_release ]]; then
      printf '%s\\n' '[[{"tag_name":"v0.5.0-build12-hotfix25-rc2","body":"Promotion run: 1/1","target_commitish":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}]]'
    else
      printf '%s\\n' '[[]]'
    fi
  else
    printf '%s\\n' '[[]]'
  fi
elif [[ "$1" == release && "$2" == delete ]]; then
  [[ "$CASE" != delete_failure ]] || exit 1
  touch "$MOCK_ROOT/deleted"
else
  exit 99
fi
""")
        git = tmp / "git"
        git.write_text("""#!/bin/bash
[[ "$CASE" != tag_lookup_failure ]] || exit 1
if [[ "$CASE" == residual_tag || "$CASE" == foreign_tag ]]; then
  printf '%s\\t%s\\n' 'dddddddddddddddddddddddddddddddddddddddd' 'refs/tags/v0.5.0-build12-hotfix25-rc2'
fi
""")
        gh.chmod(0o755)
        git.chmod(0o755)
        cases = (("success", True), ("absent", True), ("api_failure", False),
                 ("unrelated", False), ("delete_failure", False), ("residual_release", False),
                 ("residual_tag", False), ("foreign_tag", False), ("tag_lookup_failure", False))
        for case, ok in cases:
            (tmp/"deleted").unlink(missing_ok=True)
            env = dict(os.environ, PATH=str(tmp)+os.pathsep+os.environ["PATH"], CASE=case,
                       MOCK_ROOT=str(tmp), GITHUB_REPOSITORY="kyousuke33/TNSuite-BridgeX",
                       GITHUB_RUN_ID="1", GITHUB_RUN_ATTEMPT="1", BRIDGEX_SOURCE_SHA="a"*40)
            p = subprocess.run(["bash", str(ROOT/".release/promotion-release-guard.sh"), "withdraw",
                                "v0.5.0-build12-hotfix25-rc2"], env=env, capture_output=True, text=True)
            assert (p.returncode == 0) == ok, (case, p.stdout, p.stderr)
            assert ("ABSENCE_VERIFIED=PASS" in p.stdout) == ok, (case, p.stdout, p.stderr)
            if case in ("unrelated", "foreign_tag"):
                assert not (tmp/"deleted").exists(), case
    print("PROMOTION_WITHDRAWAL_CASES=PASS count=" + str(len(cases)))


if __name__ == "__main__":
    approval_cases()
    withdrawal_cases()
    print("PROMOTION_GUARD_QA=PASS")
