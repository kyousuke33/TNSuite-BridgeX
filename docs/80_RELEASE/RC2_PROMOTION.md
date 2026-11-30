# RC2 manual promotion procedure

This operational procedure implements the existing issue #18 and SIGNING-002/003 gates. It is not a new approval authority.

1. Use only the canonical-main successful build run and immutable Setup/portable bytes. Verify source/runtime/MSI/Setup provenance, Windows QA, both hashes, and Owner final candidate UAT.
2. Independently inspect actual VirusTotal reports for both exact hashes outside public CI. Record evidence and scan time/engine results on issue #18. No report, missing analysis, or nonzero malicious/suspicious count means no promotion. Do not use a historical hash or a single local scan as substitute.
3. After verifying evidence, the repository Owner personally authors a standalone plain-text comment on issue #18. Do not have an agent create approval on the Owner's behalf. Replace every placeholder with the actual exact value and attest only what was verified. No code fences, extra lines, or duplicate fields:

~~~text
BRIDGEX_RC2_RELEASE_APPROVAL_V1
SOURCE_SHA=<40-character lowercase main SHA>
BUILD_RUN_ID=<canonical run ID>
SETUP_SHA256=<64-character lowercase Setup SHA>
PORTABLE_SHA256=<64-character lowercase portable SHA>
SETUP_VT=https://www.virustotal.com/gui/file/<Setup SHA>
PORTABLE_VT=https://www.virustotal.com/gui/file/<portable SHA>
SETUP_AV_MALICIOUS=0
SETUP_AV_SUSPICIOUS=0
PORTABLE_AV_MALICIOUS=0
PORTABLE_AV_SUSPICIOUS=0
EXACT_REPORTS_INDEPENDENTLY_REVIEWED=YES
EXACT_CANDIDATE_OWNER_UAT=PASS
UNSIGNED_MANUAL_RC2_PUBLICATION=APPROVED
~~~

4. The Owner may remove/edit the approval comment to revoke approval before publication. Dispatch the existing promotion workflow only from protected main with the exact source SHA, build run ID, two hashes and comment ID. CI validates current Owner authorship and exact body twice; it does **not** query VirusTotal or prove the human review independently. No AV API credentials enter public CI.
5. Workflow stages a draft, verifies downloaded bytes, rechecks current main and approval, publishes pre-release (not Latest) and checks tag and published hashes. Failure/cancellation triggers a best-effort run-owned withdrawal; a successful withdrawal is only reported after release and tag absence are verified. If cleanup is interrupted or fails, stop and investigate/withdraw the exact RC2 under authorized release incident handling. Do not replace published bytes or reuse the tag for changed bytes.

Auto Update remains disabled. RC1 is not modified.
