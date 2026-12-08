<#
.SYNOPSIS
  Packs the built SCRIBE desktop executable into an UNSIGNED MSIX for the Microsoft Store route.

.DESCRIPTION
  Finds scribe-viewer.exe in the Tauri release output, stages it with this folder's
  AppxManifest.xml and logo assets, substitutes the identity placeholders, and runs
  MakeAppx.exe from the Windows SDK. The result is never signed here: the Microsoft
  Store re-signs MSIX packages on publication, and the standalone MSI (primary route)
  is signed separately through SignPath.

  Identity values default to placeholders. Pass the exact Partner Center values
  (Product management > Product identity) through the parameters or the matching
  environment variables MSIX_IDENTITY_NAME, MSIX_PUBLISHER and
  MSIX_PUBLISHER_DISPLAY_NAME before any Store submission.
#>
[CmdletBinding()]
param(
  [string]$ExePath = "",
  [string]$OutputDir = "msix-out",
  [string]$IdentityName = $(if ($env:MSIX_IDENTITY_NAME) { $env:MSIX_IDENTITY_NAME } else { "PLACEHOLDER.ScribeIdentityName" }),
  [string]$Publisher = $(if ($env:MSIX_PUBLISHER) { $env:MSIX_PUBLISHER } else { "CN=PLACEHOLDER-PARTNER-CENTER-PUBLISHER-ID" }),
  [string]$PublisherDisplayName = $(if ($env:MSIX_PUBLISHER_DISPLAY_NAME) { $env:MSIX_PUBLISHER_DISPLAY_NAME } else { "PLACEHOLDER Publisher Display Name" }),
  [string]$Version = ""
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Resolve-Path (Join-Path $here "..\..")

if (-not $ExePath) {
  $candidates = Get-ChildItem -Path (Join-Path $repo "app\src-tauri\target") -Recurse -Filter "scribe-viewer.exe" -ErrorAction SilentlyContinue |
    Where-Object { $_.Directory.Name -eq "release" }
  if (-not $candidates) { throw "scribe-viewer.exe not found under app\src-tauri\target\...\release. Build the desktop app first." }
  $ExePath = ($candidates | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
}
Write-Host "Executable: $ExePath"

if (-not $Version) {
  $conf = Get-Content (Join-Path $repo "app\src-tauri\tauri.conf.json") -Raw | ConvertFrom-Json
  $Version = [string]$conf.version
}
$parts = $Version.Split("-")[0].Split(".")
while ($parts.Count -lt 4) { $parts += "0" }
$Version = ($parts[0..3] -join ".")
foreach ($p in $parts[0..3]) {
  if ([int]$p -gt 65535) { throw "MSIX version parts must be 0..65535: $Version" }
}
Write-Host "MSIX version: $Version"

function Escape-Xml([string]$s) { return [System.Security.SecurityElement]::Escape($s) }

$stage = Join-Path $env:RUNNER_TEMP "scribe-msix-stage"
if (-not $env:RUNNER_TEMP) { $stage = Join-Path ([System.IO.Path]::GetTempPath()) "scribe-msix-stage" }
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Path (Join-Path $stage "Assets") | Out-Null

Copy-Item $ExePath (Join-Path $stage "scribe-viewer.exe")
Copy-Item (Join-Path $here "*.png") (Join-Path $stage "Assets")

$manifest = Get-Content (Join-Path $here "AppxManifest.xml") -Raw
$manifest = $manifest.Replace("@MSIX_IDENTITY_NAME@", (Escape-Xml $IdentityName))
$manifest = $manifest.Replace("@MSIX_PUBLISHER@", (Escape-Xml $Publisher))
$manifest = $manifest.Replace("@MSIX_PUBLISHER_DISPLAY_NAME@", (Escape-Xml $PublisherDisplayName))
$manifest = $manifest.Replace("@MSIX_VERSION@", $Version)
[System.IO.File]::WriteAllText((Join-Path $stage "AppxManifest.xml"), $manifest, (New-Object System.Text.UTF8Encoding($false)))

$makeappx = Get-Command makeappx.exe -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source
if (-not $makeappx) {
  $kits = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin"
  $makeappx = Get-ChildItem -Path $kits -Recurse -Filter makeappx.exe -ErrorAction SilentlyContinue |
    Where-Object { $_.Directory.Name -eq "x64" } |
    Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $makeappx) { throw "MakeAppx.exe not found. Install the Windows SDK." }
Write-Host "MakeAppx: $makeappx"

New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
$out = Join-Path $OutputDir "SCRIBE_${Version}_x64-unsigned.msix"
& $makeappx pack /d $stage /p $out /o
if ($LASTEXITCODE -ne 0) { throw "MakeAppx failed with exit code $LASTEXITCODE" }

$hash = (Get-FileHash -Algorithm SHA256 $out).Hash.ToLower()
"$hash  $(Split-Path -Leaf $out)" | Set-Content -Path (Join-Path $OutputDir "SHA256SUMS") -Encoding ascii
Write-Host "Unsigned MSIX: $out"
if ($IdentityName -like "PLACEHOLDER*" -or $Publisher -like "*PLACEHOLDER*") {
  Write-Host "Identity still uses placeholders. Replace them with the Partner Center values before a Store submission."
}
