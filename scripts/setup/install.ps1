param(
    [Parameter(Mandatory = $true)]
    [string]$InstallRoot
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$InstallRoot = [System.IO.Path]::GetFullPath($InstallRoot)
$Backend = Join-Path $InstallRoot "backend"
$Frontend = Join-Path $InstallRoot "frontend"
$Data = Join-Path $InstallRoot "DaniClip-Data"
$ModelsDirectory = Join-Path $Data "models"
$LogDirectory = Join-Path $Data "logs"
$LogFile = Join-Path $LogDirectory "setup.log"

$RuntimeRoot = Join-Path $InstallRoot "Runtime"
$PythonRoot = Join-Path $RuntimeRoot "Python311"
$NodeRoot = Join-Path $RuntimeRoot "node"
$FfmpegRoot = Join-Path $RuntimeRoot "ffmpeg"
$DownloadCache = Join-Path $RuntimeRoot ".daniclip-downloads"

$PythonArchiveUrl = "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.11.18+20261215-x86_64-pc-windows-msvc-install_only.tar.gz"
$PythonArchiveSha256 = "5a58e2f6b1dae96d8c6494b9d6452ef428498a6513a6097a157a6569f7aeb489"
$NodeArchiveUrl = "https://nodejs.org/dist/v24.24.0/node-v24.24.0-win-x64.zip"
$NodeArchiveSha256 = "97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc"
$FfmpegArchiveUrl = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
$FfmpegChecksumUrl = "$FfmpegArchiveUrl.sha256"


$ModelName = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
$Model = Join-Path $ModelsDirectory $ModelName
$ModelUrl = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$ModelName.tar.bz2"

function Write-Step {
    param([string]$Message)

    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan

    Add-Content -Path $LogFile -Value "[$(Get-Date -Format s)] $Message"
}

function Stop-Setup {
    param([string]$Message)

    Write-Host ""
    Write-Host "[ERROR] $Message" -ForegroundColor Red

    try {
        Add-Content -Path $LogFile -Value "ERROR: $Message"
    }
    catch {}

    Write-Host ""
    Write-Host "Log file: $LogFile"
    exit 1
}

function Test-Command {
    param([string]$Name)

    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

function Refresh-Path {
    # Merge the latest system/user PATH values with the current process PATH.
    # This preserves paths already available to this installer process.
    $pathSources = @(
        [Environment]::GetEnvironmentVariable("Path", "Machine")
        [Environment]::GetEnvironmentVariable("Path", "User")
        $env:Path
    )

    $pathEntries = foreach ($source in $pathSources) {
        if (-not [string]::IsNullOrWhiteSpace($source)) {
            $source -split ';' |
                ForEach-Object { $_.Trim() } |
                Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
        }
    }

    $env:Path = ($pathEntries | Select-Object -Unique) -join ';'
}


function Write-OverallProgress {
    param(
        [int]$Percent,
        [string]$Stage
    )

    $Percent = [Math]::Max(0, [Math]::Min(100, $Percent))
    $filled = [int][Math]::Floor($Percent / 5)
    $bar = ('#' * $filled).PadRight(20, '-')
    Write-Host ("`rOVERALL [{0}] {1,3}%  {2}" -f $bar, $Percent, $Stage) -ForegroundColor Magenta
}

function Download-WithProgress {
    param(
        [string]$Url,
        [string]$Destination,
        [string]$DisplayName,
        [int]$TimeoutSeconds = 1800
    )

    $partialPath = "$Destination.part"
    $destinationDirectory = Split-Path -Parent $Destination
    if (-not (Test-Path -LiteralPath $destinationDirectory -PathType Container)) {
        New-Item -ItemType Directory -Force -Path $destinationDirectory | Out-Null
    }

    if (Test-Path -LiteralPath $Destination -PathType Leaf) {
        Write-Host "$DisplayName archive already exists; keeping it for validation." -ForegroundColor Yellow
        return
    }

    $maxAttempts = 3
    for ($attempt = 1; $attempt -le $maxAttempts; $attempt++) {
        $request = $null
        $response = $null
        $inputStream = $null
        $outputStream = $null
        $watch = [System.Diagnostics.Stopwatch]::StartNew()
        $sessionDownloaded = [int64]0
        $lastUpdate = [DateTime]::UtcNow
        $buffer = New-Object byte[] (1MB)

        try {
            $existingLength = [int64]0
            if (Test-Path -LiteralPath $partialPath -PathType Leaf) {
                $existingLength = (Get-Item -LiteralPath $partialPath).Length
            }

            Write-Host "Downloading $DisplayName (attempt $attempt/$maxAttempts)..." -ForegroundColor Cyan
            if ($existingLength -gt 0) {
                Write-Host ("Resuming existing partial download: {0:N1} MB" -f ($existingLength / 1MB)) -ForegroundColor Yellow
            }

            $request = [System.Net.HttpWebRequest]::Create($Url)
            $request.Method = 'GET'
            $request.AllowAutoRedirect = $true
            $request.Timeout = $TimeoutSeconds * 1000
            $request.ReadWriteTimeout = $TimeoutSeconds * 1000
            $request.UserAgent = 'DaniClipStudio-Setup/1.2'
            $request.KeepAlive = $true
            if ($existingLength -gt 0) {
                $request.AddRange($existingLength)
            }

            $response = $request.GetResponse()
            $statusCode = [int]$response.StatusCode
            $append = $false
            $expectedResponseLength = [int64]-1

            if ($statusCode -eq 206 -and $existingLength -gt 0) {
                # Never append a partial response until the server confirms the exact
                # byte offset requested. This prevents silently corrupting resumed files.
                $contentRange = [string]$response.Headers['Content-Range']
                $rangeMatch = [regex]::Match(
                    $contentRange,
                    '^bytes\s+(\d+)-(\d+)/(\d+|\*)$',
                    [System.Text.RegularExpressions.RegexOptions]::IgnoreCase
                )

                if (-not $rangeMatch.Success) {
                    throw "Server returned HTTP 206 without a valid Content-Range header. Partial data was not modified."
                }

                $rangeStart = [int64]$rangeMatch.Groups[1].Value
                $rangeEnd = [int64]$rangeMatch.Groups[2].Value
                if ($rangeStart -ne $existingLength -or $rangeEnd -lt $rangeStart) {
                    throw "Server returned an unexpected Content-Range ($contentRange). Expected start byte $existingLength. Partial data was not modified."
                }

                $expectedResponseLength = $rangeEnd - $rangeStart + 1
                $responseLength = [int64]$response.ContentLength
                if ($responseLength -gt 0 -and $responseLength -ne $expectedResponseLength) {
                    throw "Content-Range length does not match Content-Length. Partial data was not modified."
                }

                if ($rangeMatch.Groups[3].Value -ne '*') {
                    $total = [int64]$rangeMatch.Groups[3].Value
                    if ($rangeEnd -ge $total) {
                        throw "Server returned an invalid total size in Content-Range. Partial data was not modified."
                    }
                }
                else {
                    $total = [int64]-1
                }

                $append = $true
            }
            else {
                if ($statusCode -eq 206) {
                    throw "Server returned HTTP 206 without a resume request. Refusing an incomplete download."
                }

                # Some servers ignore Range and return the full file (HTTP 200).
                # Preserve the old partial before safely restarting from byte zero.
                if ($existingLength -gt 0) {
                    $preservedPartial = "$partialPath.range-ignored-$([guid]::NewGuid().ToString('N'))"
                    Move-Item -LiteralPath $partialPath -Destination $preservedPartial
                    Write-Host "Server ignored the resume request; previous partial was preserved as $preservedPartial" -ForegroundColor Yellow
                    $existingLength = 0
                }

                $responseLength = [int64]$response.ContentLength
                $total = if ($responseLength -gt 0) { $responseLength } else { [int64]-1 }
            }

            $inputStream = $response.GetResponseStream()

            if ($append) {
                $outputStream = [System.IO.File]::Open(
                    $partialPath,
                    [System.IO.FileMode]::Append,
                    [System.IO.FileAccess]::Write,
                    [System.IO.FileShare]::None
                )
            }
            else {
                $outputStream = [System.IO.File]::Open(
                    $partialPath,
                    [System.IO.FileMode]::Create,
                    [System.IO.FileAccess]::Write,
                    [System.IO.FileShare]::None
                )
            }

            while (($read = $inputStream.Read($buffer, 0, $buffer.Length)) -gt 0) {
                $outputStream.Write($buffer, 0, $read)
                $sessionDownloaded += $read
                $now = [DateTime]::UtcNow

                if (($now - $lastUpdate).TotalMilliseconds -ge 500) {
                    $elapsed = [Math]::Max(0.1, $watch.Elapsed.TotalSeconds)
                    $speed = ($sessionDownloaded / 1MB) / $elapsed
                    $doneMB = ($existingLength + $sessionDownloaded) / 1MB

                    if ($total -gt 0) {
                        $percent = [int][Math]::Floor((($existingLength + $sessionDownloaded) * 100.0) / $total)
                        $totalMB = $total / 1MB
                        $remainingMB = [Math]::Max(0, ($total - $existingLength - $sessionDownloaded) / 1MB)
                        $eta = if ($speed -gt 0) { [int][Math]::Ceiling($remainingMB / $speed) } else { 0 }
                        $line = "  {0,3}% | {1:N1}/{2:N1} MB | {3:N2} MB/s | {4:N1} MB left | ETA {5}s" -f $percent, $doneMB, $totalMB, $speed, $remainingMB, $eta
                    }
                    else {
                        $line = "  {0:N1} MB downloaded | {1:N2} MB/s | size unknown" -f $doneMB, $speed
                    }

                    Write-Host ("`r" + $line.PadRight(105)) -NoNewline
                    $lastUpdate = $now
                }
            }

            $outputStream.Flush()
            $outputStream.Dispose()
            $outputStream = $null

            if ($expectedResponseLength -gt 0 -and $sessionDownloaded -ne $expectedResponseLength) {
                throw "Resumed response ended early. Received $sessionDownloaded bytes; expected $expectedResponseLength bytes."
            }

            $finalLength = (Get-Item -LiteralPath $partialPath).Length
            if ($total -gt 0 -and $finalLength -ne $total) {
                throw "Download ended early. Received $finalLength bytes; expected $total bytes."
            }

            Move-Item -LiteralPath $partialPath -Destination $Destination -Force
            Write-Host ("`r  Download complete: {0:N1} MB" -f ($finalLength / 1MB)).PadRight(105) -ForegroundColor Green
            return
        }
        catch {
            Write-Host ""
            if ($attempt -ge $maxAttempts) {
                throw "Download failed for $DisplayName after $maxAttempts attempts. Partial data was kept for the next setup run. $($_.Exception.Message)"
            }

            Write-Host "Network interruption: $($_.Exception.Message)" -ForegroundColor Yellow
            Write-Host "Keeping partial data; retrying in $($attempt * 3) seconds..." -ForegroundColor Yellow
            Start-Sleep -Seconds ($attempt * 3)
        }
        finally {
            if ($outputStream) { $outputStream.Dispose() }
            if ($inputStream) { $inputStream.Dispose() }
            if ($response) { $response.Dispose() }
            $watch.Stop()
        }
    }
}

function Get-ArchiveSha256 {
    param([string]$Path)

    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Download-VerifiedArchive {
    param(
        [string]$Url,
        [string]$Destination,
        [string]$ExpectedSha256,
        [string]$DisplayName
    )

    if (Test-Path -LiteralPath $Destination -PathType Leaf) {
        $existingHash = Get-ArchiveSha256 -Path $Destination
        if ($existingHash -eq $ExpectedSha256.ToLowerInvariant()) {
            Write-Host "$DisplayName archive already downloaded and SHA-256 verified; skipping download." -ForegroundColor Green
            return
        }

        $badPath = "$Destination.invalid-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Move-Item -LiteralPath $Destination -Destination $badPath
        Write-Host "An invalid cached archive was preserved as: $badPath" -ForegroundColor Yellow
    }

    Download-WithProgress -Url $Url -Destination $Destination -DisplayName $DisplayName -TimeoutSeconds 1800

    if (-not (Test-Path -LiteralPath $Destination -PathType Leaf)) {
        Stop-Setup "$DisplayName download did not produce an archive."
    }

    $actualHash = Get-ArchiveSha256 -Path $Destination
    if ($actualHash -ne $ExpectedSha256.ToLowerInvariant()) {
        $badPath = "$Destination.invalid-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Move-Item -LiteralPath $Destination -Destination $badPath
        Stop-Setup "$DisplayName SHA-256 verification failed. The archive was preserved as $badPath."
    }
}

function Install-PortablePython {
    if (Test-Path -LiteralPath $PythonRoot) {
        $existingPython = Join-Path $PythonRoot "python.exe"
        if (-not (Test-Path -LiteralPath $existingPython -PathType Leaf)) {
            Stop-Setup "Runtime\Python311 already exists but is incomplete. It has been preserved; repair it manually before retrying."
        }

        $existingVersion = & $existingPython --version 2>&1
        if ($LASTEXITCODE -ne 0 -or $existingVersion -notmatch "^Python 3\.11\.") {
            Stop-Setup "Runtime\Python311 exists but is not a working Python 3.11 installation. It has been preserved."
        }

        & $existingPython -m pip --version *> $null
        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "Runtime\Python311 is missing pip or pip failed validation. Existing files have been preserved."
        }

        Write-Host "Existing portable Python: $existingVersion"
        return
    }

    $work = Join-Path $RuntimeRoot (".daniclip-python-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $work | Out-Null
    $archive = Join-Path $DownloadCache "python-3.11.18.tar.gz"
    New-Item -ItemType Directory -Force -Path $DownloadCache | Out-Null

    Download-VerifiedArchive -Url $PythonArchiveUrl -Destination $archive `
        -ExpectedSha256 $PythonArchiveSha256 -DisplayName "Python 3.11.18"

    Write-Step "Extracting portable Python 3.11.18"
    & tar.exe -xzf $archive -C $work
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Python archive extraction failed. Temporary files have been preserved."
    }

    $extracted = Join-Path $work "python"
    $extractedPython = Join-Path $extracted "python.exe"
    if (-not (Test-Path -LiteralPath $extractedPython -PathType Leaf)) {
        Stop-Setup "Python archive did not contain the expected python\python.exe file."
    }

    $version = & $extractedPython --version 2>&1
    if ($LASTEXITCODE -ne 0 -or $version -notmatch "^Python 3\.11\.18") {
        Stop-Setup "Downloaded Python failed version validation."
    }

    & $extractedPython -m pip --version *> $null
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Downloaded Python archive does not have a working pip module."
    }

    & $extractedPython -m venv (Join-Path $work "venv-test")
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $work "venv-test\Scripts\python.exe"))) {
        Stop-Setup "Downloaded Python failed virtual-environment validation."
    }

    if (Test-Path -LiteralPath $PythonRoot) {
        Stop-Setup "Runtime\Python311 appeared during installation. No existing files were overwritten."
    }

    Move-Item -LiteralPath $extracted -Destination $PythonRoot
    Remove-Item -LiteralPath $work -Recurse -Force
    if (Test-Path -LiteralPath $archive -PathType Leaf) {
        Remove-Item -LiteralPath $archive -Force
    }

    Write-Host "Portable Python installed: $version" -ForegroundColor Green
}

function Install-PortableNode {
    if (Test-Path -LiteralPath $NodeRoot) {
        $existingNode = Join-Path $NodeRoot "node.exe"
        $existingNpm = Join-Path $NodeRoot "npm.cmd"
        if (-not (Test-Path -LiteralPath $existingNode -PathType Leaf) -or
            -not (Test-Path -LiteralPath $existingNpm -PathType Leaf)) {
            Stop-Setup "Runtime\node already exists but is incomplete. It has been preserved."
        }

        & $existingNode --version *> $null
        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "Existing Runtime\node failed validation. It has been preserved."
        }

        & $existingNpm --version *> $null
        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "Existing Runtime\node npm failed validation. It has been preserved."
        }

        Write-Host "Existing portable Node: $(& $existingNode --version); npm: $(& $existingNpm --version)"
        return
    }

    $work = Join-Path $RuntimeRoot (".daniclip-node-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $work | Out-Null
    $archive = Join-Path $DownloadCache "node-v24.24.0-win-x64.zip"
    New-Item -ItemType Directory -Force -Path $DownloadCache | Out-Null

    Download-VerifiedArchive -Url $NodeArchiveUrl -Destination $archive `
        -ExpectedSha256 $NodeArchiveSha256 -DisplayName "Node.js 24.24.0"

    Write-Step "Extracting portable Node.js and npm"
    Expand-Archive -LiteralPath $archive -DestinationPath $work -Force
    $extracted = Get-ChildItem -LiteralPath $work -Directory |
        Where-Object { $_.Name -like "node-v24.24.0-win-x64" } |
        Select-Object -First 1

    if (-not $extracted -or
        -not (Test-Path -LiteralPath (Join-Path $extracted.FullName "node.exe") -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $extracted.FullName "npm.cmd") -PathType Leaf)) {
        Stop-Setup "Node.js archive did not contain the expected node.exe and npm.cmd files."
    }

    if (Test-Path -LiteralPath $NodeRoot) {
        Stop-Setup "Runtime\node appeared during installation. No existing files were overwritten."
    }

    Move-Item -LiteralPath $extracted.FullName -Destination $NodeRoot
    Remove-Item -LiteralPath $work -Recurse -Force
    if (Test-Path -LiteralPath $archive -PathType Leaf) {
        Remove-Item -LiteralPath $archive -Force
    }

    $nodeVersion = & (Join-Path $NodeRoot "node.exe") --version
    $npmVersion = & (Join-Path $NodeRoot "npm.cmd") --version
    if ($LASTEXITCODE -ne 0 -or $nodeVersion -ne "v24.24.0") {
        Stop-Setup "Installed portable Node.js failed version validation."
    }

    Write-Host "Portable Node installed: $nodeVersion; npm: $npmVersion" -ForegroundColor Green
}

function Install-PortableFfmpeg {
    $ffmpegExe = Join-Path $FfmpegRoot "bin\ffmpeg.exe"
    $ffprobeExe = Join-Path $FfmpegRoot "bin\ffprobe.exe"

    if (Test-Path -LiteralPath $FfmpegRoot) {
        if (-not (Test-Path -LiteralPath $ffmpegExe -PathType Leaf) -or
            -not (Test-Path -LiteralPath $ffprobeExe -PathType Leaf)) {
            Stop-Setup "Runtime\ffmpeg already exists but is incomplete. It has been preserved."
        }

        & $ffmpegExe -version *> $null
        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "Existing portable FFmpeg failed validation. It has been preserved."
        }

        & $ffprobeExe -version *> $null
        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "Existing portable FFprobe failed validation. It has been preserved."
        }

        Write-Host "Existing portable FFmpeg and FFprobe are available."
        return
    }

    $work = Join-Path $RuntimeRoot (".daniclip-ffmpeg-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $work | Out-Null
    New-Item -ItemType Directory -Force -Path $DownloadCache | Out-Null
    $archive = Join-Path $DownloadCache "ffmpeg-release-essentials.zip"
    $checksumFile = Join-Path $DownloadCache "ffmpeg-release-essentials.sha256"

    Download-WithProgress -Url $FfmpegArchiveUrl -Destination $archive `
        -DisplayName "FFmpeg 9.1 Essentials archive" -TimeoutSeconds 1800

    # Gyan's release archive is rolling; fetch its current checksum for this exact download.
    if (Test-Path -LiteralPath $checksumFile -PathType Leaf) {
        Remove-Item -LiteralPath $checksumFile -Force
    }
    Download-WithProgress -Url $FfmpegChecksumUrl -Destination $checksumFile `
        -DisplayName "FFmpeg SHA-256 checksum" -TimeoutSeconds 60

    if (-not (Test-Path -LiteralPath $archive -PathType Leaf) -or
        -not (Test-Path -LiteralPath $checksumFile -PathType Leaf)) {
        Stop-Setup "FFmpeg archive or checksum download failed. Temporary files have been preserved."
    }

    $checksumText = Get-Content -LiteralPath $checksumFile -Raw
    $expectedHash = [regex]::Match($checksumText, "(?i)\b[0-9a-f]{64}\b").Value.ToLowerInvariant()
    if ([string]::IsNullOrWhiteSpace($expectedHash)) {
        Stop-Setup "Could not read the official FFmpeg SHA-256 checksum."
    }

    $actualHash = Get-ArchiveSha256 -Path $archive
    if ($actualHash -ne $expectedHash) {
        $badArchive = "$archive.invalid-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Move-Item -LiteralPath $archive -Destination $badArchive
        Stop-Setup "FFmpeg SHA-256 verification failed. The archive was preserved as $badArchive."
    }

    Write-Step "Extracting FFmpeg and FFprobe"
    Expand-Archive -LiteralPath $archive -DestinationPath $work -Force

    $extractedFfmpeg = Get-ChildItem -LiteralPath $work -Filter "ffmpeg.exe" -File -Recurse |
        Select-Object -First 1
    if (-not $extractedFfmpeg) {
        Stop-Setup "FFmpeg archive did not contain ffmpeg.exe."
    }

    $sourceBin = $extractedFfmpeg.Directory.FullName
    $sourceProbe = Join-Path $sourceBin "ffprobe.exe"
    if (-not (Test-Path -LiteralPath $sourceProbe -PathType Leaf)) {
        Stop-Setup "FFmpeg archive did not contain ffprobe.exe beside ffmpeg.exe."
    }

    $destinationBin = Join-Path $FfmpegRoot "bin"
    New-Item -ItemType Directory -Path $destinationBin -Force | Out-Null
    Copy-Item -LiteralPath $extractedFfmpeg.FullName -Destination (Join-Path $destinationBin "ffmpeg.exe")
    Copy-Item -LiteralPath $sourceProbe -Destination (Join-Path $destinationBin "ffprobe.exe")

    & (Join-Path $destinationBin "ffmpeg.exe") -version *> $null
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Installed FFmpeg failed validation."
    }

    & (Join-Path $destinationBin "ffprobe.exe") -version *> $null
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Installed FFprobe failed validation."
    }

    Remove-Item -LiteralPath $work -Recurse -Force
    if (Test-Path -LiteralPath $archive -PathType Leaf) {
        Remove-Item -LiteralPath $archive -Force
    }
    if (Test-Path -LiteralPath $checksumFile -PathType Leaf) {
        Remove-Item -LiteralPath $checksumFile -Force
    }
    Write-Host "Portable FFmpeg and FFprobe installed successfully." -ForegroundColor Green
}

function Test-ModelFiles {
    param([string]$Directory)

    # The Sherpa archive has appeared in two valid layouts:
    # 1) A large encoder.int8.onnx file containing all encoder weights.
    # 2) A smaller encoder.int8.onnx plus adjacent encoder.int8.weights external data.
    $minimumSizes = @{
        "decoder.int8.onnx" = 1MB
        "joiner.int8.onnx"  = 500KB
        "tokens.txt"        = 1KB
    }

    foreach ($file in $minimumSizes.Keys) {
        $path = Join-Path $Directory $file

        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            return $false
        }

        $info = Get-Item -LiteralPath $path
        if ($info.Length -lt $minimumSizes[$file]) {
            return $false
        }
    }

    $encoderPath = Join-Path $Directory "encoder.int8.onnx"
    if (-not (Test-Path -LiteralPath $encoderPath -PathType Leaf)) {
        return $false
    }

    $encoderSize = (Get-Item -LiteralPath $encoderPath).Length
    if ($encoderSize -lt 10MB) {
        return $false
    }

    # Older archives store all weights inside the ONNX file. Newer archives
    # store the large tensor data in encoder.int8.weights beside the ONNX file.
    if ($encoderSize -lt 500MB) {
        $weightsPath = Join-Path $Directory "encoder.int8.weights"
        if (-not (Test-Path -LiteralPath $weightsPath -PathType Leaf)) {
            return $false
        }

        if ((Get-Item -LiteralPath $weightsPath).Length -lt 500MB) {
            return $false
        }
    }

    return $true
}

try {
    New-Item -ItemType Directory -Force -Path $LogDirectory | Out-Null
    Set-Location $InstallRoot

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Magenta
    Write-Host "       DANICLIP STUDIO INSTALLER" -ForegroundColor Magenta
    Write-Host "==========================================" -ForegroundColor Magenta
    Write-OverallProgress -Percent 0 -Stage "Starting setup"

    Write-Step "Checking Windows compatibility"

    $os = Get-CimInstance Win32_OperatingSystem

    if ($os.Caption -notmatch "Windows 10|Windows 11") {
        Stop-Setup "Windows 10 or Windows 11 is required."
    }

    if (-not [Environment]::Is64BitOperatingSystem) {
        Stop-Setup "64-bit Windows is required."
    }

    Write-Host "Windows: $($os.Caption)"
    Write-Host "Architecture: 64-bit"

    Write-Step "Checking internet connection"

    try {
        Invoke-WebRequest -Uri "https://github.com" `
            -Method Head -UseBasicParsing -TimeoutSec 30 | Out-Null
    }
    catch {
        Stop-Setup "Internet connection is required."
    }

    Write-Step "Checking available disk space"

    $drive = [System.IO.Path]::GetPathRoot($InstallRoot)
    $driveInfo = New-Object System.IO.DriveInfo($drive)
    $freeGB = [math]::Round($driveInfo.AvailableFreeSpace / 1GB, 2)

    Write-Host "Install drive: $drive"
    Write-Host "Available space: $freeGB GB"

    if ($driveInfo.AvailableFreeSpace -lt 5GB) {
        Stop-Setup "At least 5 GB free disk space is required on the drive containing DaniClip Studio."
    }

    foreach ($path in @($Backend, $Frontend)) {
        if (-not (Test-Path -LiteralPath $path -PathType Container)) {
            Stop-Setup "Required application folder is missing: $path"
        }
    }


    Write-Step "Preparing portable runtimes (no Winget required)"
    Write-OverallProgress -Percent 10 -Stage "Preparing portable runtimes"

    New-Item -ItemType Directory -Force -Path $RuntimeRoot | Out-Null
    New-Item -ItemType Directory -Force -Path $DownloadCache | Out-Null

    Install-PortablePython
    Install-PortableNode
    Install-PortableFfmpeg
    Write-OverallProgress -Percent 35 -Stage "Portable runtimes ready"

    $python = Join-Path $PythonRoot "python.exe"
    $node = Join-Path $NodeRoot "node.exe"
    $npm = Join-Path $NodeRoot "npm.cmd"
    $ffmpeg = Join-Path $FfmpegRoot "bin\ffmpeg.exe"
    $ffprobe = Join-Path $FfmpegRoot "bin\ffprobe.exe"

    foreach ($runtimePath in @($python, $node, $npm, $ffmpeg, $ffprobe)) {
        if (-not (Test-Path -LiteralPath $runtimePath -PathType Leaf)) {
            Stop-Setup "Required portable runtime file is missing: $runtimePath"
        }
    }

    $env:Path = "$PythonRoot;$NodeRoot;$(Join-Path $FfmpegRoot 'bin');$env:Path"

    Write-Host "Python: $(& $python --version)"
    Write-Host "Node: $(& $node --version)"
    Write-Host "npm: $(& $npm --version)"

    $ffmpegVersion = & $ffmpeg -version 2>&1
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "FFmpeg version check failed."
    }
    Write-Host ($ffmpegVersion | Select-Object -First 1)

    $ffprobeVersion = & $ffprobe -version 2>&1
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "FFprobe version check failed."
    }
    Write-Host ($ffprobeVersion | Select-Object -First 1)

    Write-Step "Preparing application data folders"
    Write-OverallProgress -Percent 40 -Stage "Preparing application folders"

    foreach ($folder in @(
        $Data,
        $ModelsDirectory,
        (Join-Path $Data "projects"),
        (Join-Path $Data "backups"),
        (Join-Path $Data "exports"),
        $LogDirectory
    )) {
        New-Item -ItemType Directory -Force -Path $folder |
            Out-Null
    }

    Write-Step "Preparing backend Python environment"
    Write-OverallProgress -Percent 45 -Stage "Preparing backend environment"

    $VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"
    $Requirements = Join-Path $Backend "requirements.txt"

    if (-not (Test-Path -LiteralPath $Requirements -PathType Leaf)) {
        Stop-Setup "backend\requirements.txt is missing."
    }

    $VenvDirectory = Join-Path $Backend ".venv"
    $VenvBackup = Join-Path $Backend ".venv.before_portable_runtime"

    if (Test-Path -LiteralPath $VenvDirectory) {
        $reuseVenv = $false

        if (Test-Path -LiteralPath $VenvPython -PathType Leaf) {
            try {
                $venvBase = (& $VenvPython -c "import sys; print(sys.base_prefix)" 2>$null).Trim()
                if ($LASTEXITCODE -eq 0 -and
                    $venvBase.StartsWith($PythonRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
                    $reuseVenv = $true
                }
            }
            catch {}
        }

        if (-not $reuseVenv) {
            if (Test-Path -LiteralPath $VenvBackup) {
                Stop-Setup "Existing .venv uses a different Python and .venv.before_portable_runtime already exists. Both are preserved; rename the backup before retrying."
            }

            Write-Host "Preserving the previous backend .venv as .venv.before_portable_runtime"
            Move-Item -LiteralPath $VenvDirectory -Destination $VenvBackup
        }
    }

    if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
        & $python -m venv $VenvDirectory

        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "Could not create backend Python environment."
        }
    }

    $venvVersion = & $VenvPython --version 2>&1

    if ($LASTEXITCODE -ne 0 -or $venvVersion -notmatch "Python 3\.11") {
        Stop-Setup "Existing backend .venv is not using Python 3.11. It has been preserved. Please back it up and rename backend\.venv before retrying."
    }

    Write-Host "Backend environment: $venvVersion"

    Write-Step "Checking backend dependencies"
    Write-OverallProgress -Percent 52 -Stage "Checking backend dependencies"

    # --no-index makes this a local-only check: no packages are downloaded.
    $dependencyCheckOutput = & $VenvPython -m pip install --dry-run --no-index -r $Requirements 2>&1
    $dependencyCheckExit = $LASTEXITCODE

    if ($dependencyCheckExit -eq 0) {
        Write-Host "Backend dependencies already satisfy requirements; skipping pip downloads." -ForegroundColor Green
    }
    else {
        Write-Host "Some backend dependencies are missing or outdated; installing only what is required." -ForegroundColor Yellow

        & $VenvPython -m pip install --upgrade pip
        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "Could not upgrade pip."
        }

        Write-Host "Trying the official PyPI package index first..." -ForegroundColor Cyan
        & $VenvPython -m pip install --disable-pip-version-check --retries 5 --timeout 60 `
            --index-url "https://pypi.org/simple" -r $Requirements
        $pipInstallExit = $LASTEXITCODE

        if ($pipInstallExit -ne 0) {
            Write-Host "Official PyPI did not complete successfully. Retrying with the Aliyun PyPI mirror..." -ForegroundColor Yellow
            & $VenvPython -m pip install --disable-pip-version-check --retries 5 --timeout 60 `
                --index-url "https://mirrors.aliyun.com/pypi/simple" -r $Requirements
            $pipInstallExit = $LASTEXITCODE
        }

        if ($pipInstallExit -ne 0) {
            Stop-Setup "Backend dependency installation failed on both official PyPI and the Aliyun fallback."
        }
    }

    & $VenvPython -m pip check
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Backend dependency validation failed."
    }

    Write-Step "Preparing frontend production build"
    Write-OverallProgress -Percent 72 -Stage "Installing frontend dependencies and building"

    Push-Location $Frontend

    if (-not (Test-Path -LiteralPath "package.json" -PathType Leaf)) {
        Pop-Location
        Stop-Setup "frontend\package.json is missing."
    }

    if (-not (Test-Path -LiteralPath "package-lock.json" -PathType Leaf)) {
        Pop-Location
        Stop-Setup "frontend\package-lock.json is missing. Cannot perform a reproducible npm ci installation."
    }

    $lockHash = (Get-FileHash -LiteralPath "package-lock.json" -Algorithm SHA256).Hash.ToLowerInvariant()
    $frontendMarker = Join-Path "node_modules" ".daniclip-dependencies.sha256"
    $frontendDependenciesReady = $false

    if ((Test-Path -LiteralPath "node_modules" -PathType Container) -and
        (Test-Path -LiteralPath $frontendMarker -PathType Leaf)) {
        $savedLockHash = (Get-Content -LiteralPath $frontendMarker -Raw).Trim()
        if ($savedLockHash -eq $lockHash) {
            $frontendDependenciesReady = $true
        }
    }

    if (-not $frontendDependenciesReady -and (Test-Path -LiteralPath "node_modules" -PathType Container)) {
        Write-Host "Checking existing frontend packages before downloading anything..."
        & $npm ls --depth=0 *> $null
        if ($LASTEXITCODE -eq 0) {
            $frontendDependenciesReady = $true
            Set-Content -LiteralPath $frontendMarker -Value $lockHash -Encoding ASCII
        }
    }

    if ($frontendDependenciesReady) {
        Write-Host "Frontend dependencies already installed; skipping npm ci." -ForegroundColor Green
    }
    else {
        Write-Host "Frontend dependencies need installation; running npm ci..."
        & $npm ci --no-audit --no-fund

        if ($LASTEXITCODE -ne 0) {
            Pop-Location
            Stop-Setup "Frontend dependency installation failed."
        }

        if (-not (Test-Path -LiteralPath "node_modules" -PathType Container)) {
            Pop-Location
            Stop-Setup "npm ci completed but node_modules was not created."
        }

        Set-Content -LiteralPath $frontendMarker -Value $lockHash -Encoding ASCII
    }

    & $npm run build

    if ($LASTEXITCODE -ne 0) {
        Pop-Location
        Stop-Setup "Frontend production build failed."
    }

    Pop-Location

    if (-not (Test-Path -LiteralPath (Join-Path $Frontend "dist\index.html") -PathType Leaf)) {
        Stop-Setup "Frontend production build output is missing."
    }

    Write-Step "Checking existing ASR model"
    Write-OverallProgress -Percent 85 -Stage "Preparing ASR model"

    if (Test-Path -LiteralPath $Model) {
        if (-not (Test-Path -LiteralPath $Model -PathType Container)) {
            Stop-Setup "The ASR model destination exists but is not a folder. No existing file was changed."
        }

        if (-not (Test-ModelFiles -Directory $Model)) {
            Stop-Setup "An incomplete ASR model folder already exists. It has been preserved. Repair or back it up manually before retrying."
        }

        Write-Host "Existing ASR model is present and required files passed size validation."
    }
    else {
        Write-Step "Downloading official Sherpa-ONNX ASR model"

        $WorkDirectory = Join-Path $ModelsDirectory ".daniclip-model-download"
        New-Item -ItemType Directory -Force -Path $WorkDirectory | Out-Null
        $Archive = Join-Path $WorkDirectory "$ModelName.tar.bz2"

        # Recover the partial archive created by the previous installer version.
        if (-not (Test-Path -LiteralPath "$Archive.part" -PathType Leaf) -and
            -not (Test-Path -LiteralPath $Archive -PathType Leaf)) {
            $oldDownloadFolders = Get-ChildItem -LiteralPath $ModelsDirectory -Directory -Filter ".daniclip-model-download-*" -ErrorAction SilentlyContinue
            foreach ($oldFolder in $oldDownloadFolders) {
                $oldArchive = Join-Path $oldFolder.FullName "$ModelName.tar.bz2"
                if (Test-Path -LiteralPath $oldArchive -PathType Leaf) {
                    Move-Item -LiteralPath $oldArchive -Destination "$Archive.part"
                    Write-Host ("Recovered previous partial model download: {0:N1} MB" -f ((Get-Item -LiteralPath "$Archive.part").Length / 1MB)) -ForegroundColor Green
                    break
                }
            }
        }

        Write-Host "Downloading approximately 460 MB..."
        Write-Host "Source: official Sherpa-ONNX GitHub release"

        if (-not (Test-Path -LiteralPath $Archive -PathType Leaf)) {
            Download-WithProgress -Url $ModelUrl -Destination $Archive `
                -DisplayName "Sherpa-ONNX ASR model" -TimeoutSeconds 1800
        }
        else {
            Write-Host "A completed model archive is already present; skipping download." -ForegroundColor Green
        }

        if (-not (Test-Path -LiteralPath $Archive -PathType Leaf)) {
            Stop-Setup "Model archive download failed."
        }

        $archiveSize = (Get-Item -LiteralPath $Archive).Length

        if ($archiveSize -lt 100MB) {
            Stop-Setup "Downloaded model archive is unexpectedly small. It has been preserved for inspection."
        }

        Write-Step "Extracting ASR model archive"

        & tar -xjf $Archive -C $WorkDirectory

        if ($LASTEXITCODE -ne 0) {
            Stop-Setup "ASR model archive extraction failed. Temporary download has been preserved."
        }

        $ExtractedModel = Join-Path $WorkDirectory $ModelName

        if (-not (Test-ModelFiles -Directory $ExtractedModel)) {
            Stop-Setup "Extracted model did not pass required file validation. Temporary files have been preserved."
        }

        if (Test-Path -LiteralPath $Model) {
            Stop-Setup "ASR destination appeared during installation. Existing files have not been overwritten."
        }

        Move-Item -LiteralPath $ExtractedModel -Destination $Model

        if (-not (Test-ModelFiles -Directory $Model)) {
            Stop-Setup "Installed ASR model failed final validation."
        }

        Write-Host "ASR model installed successfully." -ForegroundColor Green

        # This installer-owned staging folder is removed only after the model passes validation.
        Remove-Item -LiteralPath $WorkDirectory -Recurse -Force
    }

    Write-Step "Final installation checks"
    Write-OverallProgress -Percent 97 -Stage "Running final checks"

    if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
        Stop-Setup "Backend Python executable is missing."
    }

    if (-not (Test-Path -LiteralPath (Join-Path $Frontend "dist\index.html") -PathType Leaf)) {
        Stop-Setup "Frontend production build is missing."
    }

    if (-not (Test-ModelFiles -Directory $Model)) {
        Stop-Setup "ASR model final validation failed."
    }

    Write-Step "Creating DaniClip Studio Desktop shortcut"

    $Launcher = Join-Path $InstallRoot "scripts\start.bat"

    if (-not (Test-Path -LiteralPath $Launcher -PathType Leaf)) {
        Stop-Setup "scripts\start.bat is missing. Desktop shortcut cannot be created."
    }

    $Desktop = [Environment]::GetFolderPath("DesktopDirectory")

    if ([string]::IsNullOrWhiteSpace($Desktop)) {
        Stop-Setup "Could not locate the Windows Desktop folder."
    }

    $ShortcutPath = Join-Path $Desktop "DaniClip Studio.lnk"

    try {
        $Shell = New-Object -ComObject WScript.Shell
        $Shortcut = $Shell.CreateShortcut($ShortcutPath)

        # Launch batch files through cmd.exe for reliable handling of spaces in paths.
        $Shortcut.TargetPath = $env:ComSpec
        $Shortcut.Arguments = "/c `"$Launcher`""
        $Shortcut.WorkingDirectory = $InstallRoot
        $Shortcut.Description = "Launch DaniClip Studio"
        $Shortcut.WindowStyle = 1
        $Shortcut.Save()
    }
    catch {
        Stop-Setup "Could not create the Desktop shortcut: $($_.Exception.Message)"
    }

    if (-not (Test-Path -LiteralPath $ShortcutPath -PathType Leaf)) {
        Stop-Setup "Desktop shortcut creation failed."
    }

    Write-Host "Desktop shortcut created successfully." -ForegroundColor Green
    Write-OverallProgress -Percent 100 -Stage "Installation preparation complete"

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host "       INSTALLATION PREPARATION COMPLETE" -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next step:"
    Write-Host "Double-click the DaniClip Studio shortcut on your Desktop."
    Write-Host ""
    Write-Host "Alternative launcher:"
    Write-Host "scripts\start.bat"
    Write-Host ""
    Write-Host "Application URL: http://127.0.0.1:8000"
    Write-Host ""
    Write-Host "Database initialization and migrations run automatically on first application startup."
    Write-Host "Your DaniClip-Data folder has been preserved."
    Write-Host ""
    Write-Host "Desktop shortcut: $ShortcutPath"
    Write-Host "Log file: $LogFile"
}
catch {
    Stop-Setup $_.Exception.Message
}
