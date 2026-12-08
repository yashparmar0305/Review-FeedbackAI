<#
.SYNOPSIS
Creates a clean, portable ZIP archive (ReviewIQ_Project_For_Friend.zip)
containing all source code, guides, sample datasets, and fine-tuned DistilBERT weights,
while excluding bulky node_modules, __pycache__, build artifacts, and machine-specific .env paths.
#>

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ZipPath = Join-Path $Root "ReviewIQ_Project_For_Friend.zip"
$StageRoot = Join-Path $env:TEMP ("reviewiq_stage_" + [guid]::NewGuid().ToString("N").Substring(0, 8))
$StageProject = Join-Path $StageRoot "ReviewIQ_Project"

Write-Host "Staging clean project files to $StageProject..."
New-Item -ItemType Directory -Force -Path $StageProject | Out-Null

$ExcludeDirs = @(
    "node_modules",
    "dist",
    ".vite",
    "__pycache__",
    ".pytest_cache",
    ".git",
    "_checkpoints",
    ".venv",
    "venv"
)

# Copy files while skipping excluded directories and transient files
Get-ChildItem -Path $Root -Force | ForEach-Object {
    $name = $_.Name
    if ($name -eq "ReviewIQ_Project_For_Friend.zip" -or $name -eq ".env") {
        return
    }
    if ($_.PSIsContainer) {
        if ($ExcludeDirs -contains $name) {
            return
        }
        $destDir = Join-Path $StageProject $name
        & robocopy $_.FullName $destDir /E /XD $ExcludeDirs /XF *.pyc *.pyo *.db _test_suite.db ReviewIQ_Project_For_Friend.zip /NFL /NDL /NJH /NJS /NC /NS | Out-Null
        if ($LASTEXITCODE -ge 8) {
            throw "Robocopy failed for $name with exit code $LASTEXITCODE"
        }
    } else {
        Copy-Item $_.FullName -Destination (Join-Path $StageProject $name) -Force
    }
}

# Clean uploaded user artifacts inside staging/uploads while preserving .gitkeep
$StageUploads = Join-Path $StageProject "uploads"
if (Test-Path $StageUploads) {
    Get-ChildItem -Path $StageUploads -Force | Where-Object { $_.Name -ne ".gitkeep" } | Remove-Item -Recurse -Force
}

# Provide a clean universal .env copied from .env.example (no host-specific E:/ paths or keys)
Copy-Item (Join-Path $Root ".env.example") -Destination (Join-Path $StageProject ".env") -Force

if (Test-Path $ZipPath) {
    Remove-Item $ZipPath -Force
}

Write-Host "Compressing into $ZipPath..."
Compress-Archive -Path $StageProject -DestinationPath $ZipPath -CompressionLevel Optimal

Remove-Item -Recurse -Force $StageRoot -ErrorAction SilentlyContinue

$sizeMB = [math]::Round((Get-Item $ZipPath).Length / 1MB, 2)
Write-Host "Done! Created $ZipPath ($sizeMB MB)"
