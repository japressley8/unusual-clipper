<#
.SYNOPSIS
  Builds the shareable Unusual Clipper package (UnusualClipper.zip).

.DESCRIPTION
  1. Creates a .venv (if missing) and installs PyInstaller.
  2. Downloads the latest standalone yt-dlp.exe and a static FFmpeg build into build_cache\.
  3. Builds UnusualClipper.exe with PyInstaller (single file).
  4. Assembles release\UnusualClipper\ :
         UnusualClipper.exe
         tools\yt-dlp.exe, ffmpeg.exe, ffprobe.exe
         urls.txt, README.md
  5. Zips it to release\UnusualClipper.zip (upload THIS to the Google Drive folder).

  Re-run this script whenever you change unusual_clipper.py or want fresh tools.
  Use -Refresh to force re-downloading yt-dlp.exe and FFmpeg.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
  powershell -ExecutionPolicy Bypass -File .\build_exe.ps1 -Refresh
#>
param([switch]$Refresh)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # makes Invoke-WebRequest much faster
Set-Location $PSScriptRoot
$root = $PSScriptRoot

function Step($msg) { Write-Host "`n=== $msg ===" -ForegroundColor Cyan }

# --- 1. Python venv + PyInstaller -------------------------------------------
Step "Preparing Python environment"
$venvPy = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create the virtual environment. Is Python installed?" }
}
& $venvPy -m pip install --quiet --upgrade pip pyinstaller
if ($LASTEXITCODE -ne 0) { throw "pip install failed." }

# --- 2. Download tools ------------------------------------------------------
Step "Downloading tools (yt-dlp, FFmpeg)"
$cache = Join-Path $root "build_cache"
New-Item -ItemType Directory -Force -Path $cache | Out-Null

$ytdlp = Join-Path $cache "yt-dlp.exe"
if ($Refresh -or -not (Test-Path $ytdlp)) {
    Write-Host "Downloading yt-dlp.exe ..."
    Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe" -OutFile $ytdlp
}

$ffmpeg  = Join-Path $cache "ffmpeg.exe"
$ffprobe = Join-Path $cache "ffprobe.exe"
if ($Refresh -or -not (Test-Path $ffmpeg) -or -not (Test-Path $ffprobe)) {
    $zip = Join-Path $cache "ffmpeg.zip"
    $extract = Join-Path $cache "ffmpeg_extract"
    $urls = @(
        "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip",
        "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
    )
    $ok = $false
    foreach ($u in $urls) {
        try {
            Write-Host "Downloading FFmpeg from $u ..."
            Invoke-WebRequest -UseBasicParsing -Uri $u -OutFile $zip
            $ok = $true; break
        } catch { Write-Warning "Failed: $($_.Exception.Message)" }
    }
    if (-not $ok) { throw "Could not download FFmpeg from any source." }
    Remove-Item $extract -Recurse -Force -ErrorAction SilentlyContinue
    Expand-Archive -Path $zip -DestinationPath $extract -Force
    $ffmpegSrc  = Get-ChildItem $extract -Recurse -Filter "ffmpeg.exe"  | Select-Object -First 1
    $ffprobeSrc = Get-ChildItem $extract -Recurse -Filter "ffprobe.exe" | Select-Object -First 1
    if (-not $ffmpegSrc -or -not $ffprobeSrc) { throw "ffmpeg.exe / ffprobe.exe not found in the download." }
    Copy-Item $ffmpegSrc.FullName  $ffmpeg  -Force
    Copy-Item $ffprobeSrc.FullName $ffprobe -Force
    Remove-Item $extract -Recurse -Force
    Remove-Item $zip -Force
}

# --- 3. Build the exe -------------------------------------------------------
Step "Building UnusualClipper.exe with PyInstaller"
$buildOut = Join-Path $root "build_out"
Remove-Item $buildOut -Recurse -Force -ErrorAction SilentlyContinue
& $venvPy -m PyInstaller --noconfirm --clean --onefile --console `
    --name UnusualClipper `
    --distpath $buildOut `
    --workpath (Join-Path $root "build_work") `
    --specpath (Join-Path $root "build_work") `
    (Join-Path $root "unusual_clipper.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

# --- 4. Assemble the release folder ----------------------------------------
Step "Assembling release folder"
$release = Join-Path $root "release"
$pkg = Join-Path $release "UnusualClipper"
Remove-Item $pkg -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path (Join-Path $pkg "tools") | Out-Null

Copy-Item (Join-Path $buildOut "UnusualClipper.exe") $pkg -Force
Copy-Item $ytdlp   (Join-Path $pkg "tools") -Force
Copy-Item $ffmpeg  (Join-Path $pkg "tools") -Force
Copy-Item $ffprobe (Join-Path $pkg "tools") -Force
Copy-Item (Join-Path $root "README.md") $pkg -Force

@"
# Optional: put YouTube compilation links here, one per line.
# Lines starting with # are ignored. Blank lines are ignored.
# If this file contains links, UnusualClipper.exe will offer to use them.
#
# Example:
# https://www.youtube.com/watch?v=XXXXXXXXXXX
"@ | Set-Content -Path (Join-Path $pkg "urls.txt") -Encoding UTF8

# --- 5. Zip it --------------------------------------------------------------
Step "Creating UnusualClipper.zip"
$zipPath = Join-Path $release "UnusualClipper.zip"
Remove-Item $zipPath -Force -ErrorAction SilentlyContinue
Compress-Archive -Path $pkg -DestinationPath $zipPath -CompressionLevel Optimal

$sizeMB = [math]::Round((Get-Item $zipPath).Length / 1MB, 1)
Write-Host "`nDONE." -ForegroundColor Green
Write-Host "Folder: $pkg"
Write-Host "Zip:    $zipPath  ($sizeMB MB)  <- upload this to Google Drive"
