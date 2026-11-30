param([Parameter(Mandatory=$true)][string]$Cli)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if (-not (Test-Path -LiteralPath $Cli -PathType Leaf)) { throw 'HF25_CLI_MISSING' }
$version = & $Cli --version
if ($LASTEXITCODE -ne 0 -or ($version -join "`n").Trim() -ne 'TNSuite BridgeX CLI 0.5-Build12-Hotfix25') { throw 'HF25_CLI_VERSION_FAIL' }
$help = & $Cli --help
if ($LASTEXITCODE -ne 0 -or ($help -join "`n") -notmatch 'TNSuite BridgeX CLI 0\.5-Build12-Hotfix25' -or ($help -join "`n") -match '0\.5-Build12-Hotfix16') { throw 'HF25_CLI_HELP_VERSION_FAIL' }
$raw = & $Cli --selftest --json
if ($LASTEXITCODE -ne 0) { throw 'HF25_CLI_SELFTEST_EXIT_FAIL' }
$result = ($raw -join "`n") | ConvertFrom-Json
if ($result.ok -ne $true -or $result.selftest -ne 'PASS' -or $result.version -ne '0.5-Build12-Hotfix25') { throw 'HF25_CLI_SELFTEST_FAIL' }
Write-Host 'HF25_CLI_RUNTIME_VERSION_HELP_SELFTEST=PASS'
