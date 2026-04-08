. "$PSScriptRoot\\common.ps1"
Enter-LookLibEnv
Ensure-DbContainer
Wait-ForPort -HostName "127.0.0.1" -Port 5432

Push-Location $Script:RepoRoot
try {
  & $Script:AlembicExe -c packages/db/alembic.ini upgrade head
} finally {
  Pop-Location
}
