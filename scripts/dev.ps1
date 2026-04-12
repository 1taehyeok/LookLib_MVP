param(
  [switch]$Build
)

. "$PSScriptRoot\\common.ps1"
Enter-LookLibEnv
Ensure-DbContainer
Wait-ForPort -HostName "127.0.0.1" -Port 5432
& "$PSScriptRoot\\db-reset.ps1"

Push-Location $Script:RepoRoot
try {
  if ($Build) {
    docker compose -f $Script:ComposeFile up --build
  } else {
    docker compose -f $Script:ComposeFile up
  }
} finally {
  Pop-Location
}
