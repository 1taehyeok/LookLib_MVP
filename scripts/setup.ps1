. "$PSScriptRoot\\common.ps1"

Push-Location $Script:RepoRoot
try {
  if (-not (Test-Path $Script:PythonExe)) {
    py -3 -m venv .venv
  }

  & $Script:PythonExe -m pip install --upgrade pip
  & $Script:PythonExe -m pip install -e .\packages\db[dev] -e .\apps\api[dev]
  npm exec --yes pnpm@9.15.4 -- install
  npm exec --yes pnpm@9.15.4 -- --dir apps/web exec playwright install chromium
} finally {
  Pop-Location
}
