. "$PSScriptRoot\\common.ps1"
Enter-LookLibEnv

Push-Location $Script:RepoRoot
try {
  & $Script:PythonExe -m looklib_db.cli import-pos-fixture
} finally {
  Pop-Location
}
