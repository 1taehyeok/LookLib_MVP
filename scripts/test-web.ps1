. "$PSScriptRoot\\common.ps1"

Push-Location $Script:RepoRoot
try {
  npm exec --yes pnpm@9.15.4 -- --dir apps/web test
} finally {
  Pop-Location
}
