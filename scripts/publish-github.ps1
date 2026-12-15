# Publish only this project into a new, public GitHub repository.
# No existing repository or GitHub credentials are changed. No automatic release.
[CmdletBinding(SupportsShouldProcess=$true)]
param([ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9._-]{2,79}$')][string]$Name='utility-factory')
$ErrorActionPreference='Stop'
$Root = Split-Path -Parent $PSScriptRoot
function Run([string]$Command,[string[]]$Arguments) {
  & $Command @Arguments
  if ($LASTEXITCODE -ne 0) { throw "$Command failed ($LASTEXITCODE)." }
}
Get-Command git,gh -ErrorAction Stop | Out-Null
Run gh @('auth','status','--hostname','github.com')
$Owner = (& gh api user --jq '.login').Trim()
if ($LASTEXITCODE -ne 0 -or $Owner -notmatch '^[A-Za-z0-9-]+$') { throw 'Cannot identify GitHub account.' }
$Repo="$Owner/$Name"
if (Test-Path (Join-Path $Root '.git')) { throw 'This folder already has Git history; refusing to alter it.' }
# Query repository list instead of treating arbitrary network errors as absence.
$Existing=(& gh api --paginate 'user/repos?affiliation=owner&per_page=100' --jq '.[].full_name')
if ($LASTEXITCODE -ne 0) { throw 'Cannot check for an existing repository.' }
if ($Existing -contains $Repo) { throw "Repository $Repo already exists. Choose a new name; no changes made." }
$Files=@('.github','.gitignore','PDF-Toolkit','site','scripts','tests','distribution','README.md','netlify.toml','SOURCE-NOTICE.md','PUBLISH.cmd')
foreach($File in $Files) { if(!(Test-Path (Join-Path $Root $File))){throw "Missing: $File"} }
$SecretFiles=Get-ChildItem -LiteralPath $Root -File -Recurse -Force | Where-Object { $_.Name -match '^\.env($|\.)|\.(pem|pfx|key)$|^credentials\.json$' }
if($SecretFiles){ throw 'Possible credential files found. Review before publishing.' }
if(-not $PSCmdlet.ShouldProcess("https://github.com/$Repo",'Create new PUBLIC source repository and start Windows CI')) {return}
Push-Location $Root
try {
  Run git @('init','-b','main')
  Run git (@('add','--') + $Files)
  Run git @('diff','--cached','--stat')
  Run git @('commit','-m','Initial Utility Factory preview v0.3')
  Run gh @('repo','create',$Repo,'--public','--source=.','--remote=origin','--push','--description','Free local PDF tools and browser image converters (preview)')
  Write-Host "Repository: https://github.com/$Repo" -ForegroundColor Green
  Write-Host "Windows build: https://github.com/$Repo/actions"
  Write-Host 'The first push starts Windows CI. No release is published automatically.'
  Write-Host 'After a successful run, download PDF-Toolkit-Windows, verify SHA256, and test on Windows.'
} finally { Pop-Location }
