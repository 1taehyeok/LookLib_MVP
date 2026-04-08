. "$PSScriptRoot\\common.ps1"
Enter-LookLibEnv
Ensure-DbContainer
Wait-ForPort -HostName "127.0.0.1" -Port 5432
& "$PSScriptRoot\\db-reset.ps1"

Push-Location $Script:RepoRoot
try {
  $apiJob = Start-Job -ScriptBlock {
    param($Root, $PythonExe)
    Set-Location $Root
    $env:PYTHONPATH = "$Root\\apps\\api\\src;$Root\\packages\\db\\src"
    $env:LOOKLIB_PROJECT_ROOT = $Root
    $env:LOOKLIB_DATABASE_URL = "postgresql+psycopg://looklib:looklib@localhost:5432/looklib"
    $env:LOOKLIB_STORAGE_DIR = "$Root\\storage"
    & $PythonExe -m uvicorn looklib_api.main:app --host 127.0.0.1 --port 8000
  } -ArgumentList $Script:RepoRoot, $Script:PythonExe

  $webJob = Start-Job -ScriptBlock {
    param($Root)
    Set-Location $Root
    $env:NEXT_PUBLIC_API_BASE_URL = "http://127.0.0.1:8000"
    $env:NEXT_PUBLIC_ASSET_BASE_URL = "http://127.0.0.1:8000"
    npm exec --yes pnpm@9.15.4 -- --dir apps/web dev --hostname 127.0.0.1 --port 3000
  } -ArgumentList $Script:RepoRoot

  Wait-ForPort -HostName "127.0.0.1" -Port 8000
  Wait-ForPort -HostName "127.0.0.1" -Port 3000
  npm exec --yes pnpm@9.15.4 -- --dir apps/web test:e2e
} finally {
  if ($apiJob) { Stop-Job $apiJob -ErrorAction SilentlyContinue; Remove-Job $apiJob -Force -ErrorAction SilentlyContinue }
  if ($webJob) { Stop-Job $webJob -ErrorAction SilentlyContinue; Remove-Job $webJob -Force -ErrorAction SilentlyContinue }
  Pop-Location
}
