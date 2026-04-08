. "$PSScriptRoot\\common.ps1"
Enter-LookLibEnv
Ensure-DbContainer
Wait-ForPort -HostName "127.0.0.1" -Port 5432

Push-Location $Script:RepoRoot
try {
  & "$PSScriptRoot\\db-migrate.ps1"
  & $Script:PythonExe -m looklib_db.cli reset-db
  & "$PSScriptRoot\\catalog-import.ps1"
  & "$PSScriptRoot\\catalog-download-images.ps1"
  & "$PSScriptRoot\\db-seed.ps1"
  & "$PSScriptRoot\\pos-import-fixture.ps1"
} finally {
  Pop-Location
}
