Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Script:RepoRoot = Split-Path -Parent $PSScriptRoot
$Script:VenvDir = Join-Path $Script:RepoRoot ".venv"
$Script:PythonExe = Join-Path $Script:VenvDir "Scripts\\python.exe"
$Script:AlembicExe = Join-Path $Script:VenvDir "Scripts\\alembic.exe"
$Script:PytestExe = Join-Path $Script:VenvDir "Scripts\\pytest.exe"
$Script:ComposeFile = Join-Path $Script:RepoRoot "infra\\docker\\docker-compose.yml"

function Assert-Venv {
  if (-not (Test-Path $Script:PythonExe)) {
    throw "Virtual environment not found. Run pwsh ./scripts/setup.ps1 first."
  }
}

function Enter-LookLibEnv {
  Assert-Venv
  $env:PYTHONPATH = "$Script:RepoRoot\\apps\\api\\src;$Script:RepoRoot\\packages\\db\\src"
  if (-not $env:LOOKLIB_PROJECT_ROOT) {
    $env:LOOKLIB_PROJECT_ROOT = $Script:RepoRoot
  }
  if (-not $env:LOOKLIB_DATABASE_URL) {
    $env:LOOKLIB_DATABASE_URL = "postgresql+psycopg://looklib:looklib@localhost:5432/looklib"
  }
  if (-not $env:LOOKLIB_STORAGE_DIR) {
    $env:LOOKLIB_STORAGE_DIR = "$Script:RepoRoot\\storage"
  }
  if (-not $env:LOOKLIB_PLACEHOLDER_IMAGE) {
    $env:LOOKLIB_PLACEHOLDER_IMAGE = "$Script:RepoRoot\\tests\\fixtures\\images\\catalog-placeholder.png"
  }
}

function Ensure-DbContainer {
  docker compose -f $Script:ComposeFile up -d db | Out-Null
}

function Wait-ForPort {
  param(
    [Parameter(Mandatory = $true)][string]$HostName,
    [Parameter(Mandatory = $true)][int]$Port,
    [int]$Retries = 60
  )

  for ($i = 0; $i -lt $Retries; $i++) {
    try {
      $socket = New-Object System.Net.Sockets.TcpClient
      $async = $socket.BeginConnect($HostName, $Port, $null, $null)
      if ($async.AsyncWaitHandle.WaitOne(500)) {
        $socket.EndConnect($async)
        $socket.Close()
        return
      }
    } catch {
    }
    Start-Sleep -Seconds 1
  }

  throw "Timed out waiting for ${HostName}:${Port}"
}
