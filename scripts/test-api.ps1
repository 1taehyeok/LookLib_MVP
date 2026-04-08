. "$PSScriptRoot\\common.ps1"
Enter-LookLibEnv

Push-Location $Script:RepoRoot
try {
  & $Script:PytestExe packages/db/tests apps/api/tests
} finally {
  Pop-Location
}
