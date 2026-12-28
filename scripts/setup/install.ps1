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

function Get-Aria2Executable {
    $aria2Version = "1.37.0"
    $aria2FolderName = "aria2-1.37.0-win-64bit-build1"
    $aria2Root = Join-Path $RuntimeRoot ".daniclip-aria2"
    $aria2Exe = Join-Path $aria2Root "$aria2FolderName\aria2c.exe"

    $aria2Zip = Join-Path $DownloadCache "aria2-1.37.0-win-64bit-build1.zip"
    $aria2Url = "https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-win-64bit-build1.zip"
    $aria2Sha256 = "67d015301eef0b612191212d564c5bb0a14b5b9c4796b76454276a4d28d9b288"

    if (Test-Path -LiteralPath $aria2Exe -PathType Leaf) {
        & $aria2Exe --version *> $null

        if ($LASTEXITCODE -eq 0) {
            return $aria2Exe
        }

        Stop-Setup "Existing aria2 executable failed validation. It has been preserved."
    }

    if (Test-Path -LiteralPath $aria2Root) {
        Stop-Setup "Incomplete aria2 folder exists. It has been preserved."
    }

    New-Item -ItemType Directory -Force -Path $DownloadCache | Out-Null

    if (Test-Path -LiteralPath $aria2Zip -PathType Leaf) {
        $cachedHash = Get-ArchiveSha256 -Path $aria2Zip

        if ($cachedHash -ne $aria2Sha256) {
            $staleZip = "$aria2Zip.invalid-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
            Move-Item -LiteralPath $aria2Zip -Destination $staleZip
            Write-Host "Preserved invalid aria2 archive: $staleZip" -ForegroundColor Yellow
        }
    }

    if (-not (Test-Path -LiteralPath $aria2Zip -PathType Leaf)) {
        Download-WithProgress -Url $aria2Url -Destination $aria2Zip `
            -DisplayName "aria2 download helper" -TimeoutSeconds 600
    }

    $actualHash = Get-ArchiveSha256 -Path $aria2Zip

    if ($actualHash -ne $aria2Sha256) {
        Stop-Setup "aria2 SHA-256 verification failed. The archive has been preserved."
    }

    $extractRoot = Join-Path $RuntimeRoot (".daniclip-aria2-" + [guid]::NewGuid().ToString("N"))

    try {
        Expand-Archive -LiteralPath $aria2Zip -DestinationPath $extractRoot -Force

        $extractedExe = Join-Path $extractRoot "$aria2FolderName\aria2c.exe"

        if (-not (Test-Path -LiteralPath $extractedExe -PathType Leaf)) {
            throw "Expected aria2 executable was not found."
        }

        Move-Item -LiteralPath $extractRoot -Destination $aria2Root
    }
    catch {
        Stop-Setup "aria2 extraction failed. Temporary files have been preserved. $($_.Exception.Message)"
    }

    & $aria2Exe --version *> $null

    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Extracted aria2 executable failed validation."
    }

    Write-Host "aria2 $aria2Version is ready." -ForegroundColor Green

    return $aria2Exe
}

function Get-ArchiveSha256 {
    param([string]$Path)

    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Download-LargeFileWithAria2 {
    param(
        [string]$Url,
        [string]$Destination,
        [string]$DisplayName,
        [int]$TimeoutSeconds = 1800
    )

    if (Test-Path -LiteralPath $Destination -PathType Leaf) {
        Write-Host "$DisplayName already exists; keeping it for validation." -ForegroundColor Yellow
        return
    }

    $legacyPartialPath = "$Destination.part"

    # Resume partial downloads created by the previous PowerShell downloader.
    if (Test-Path -LiteralPath $legacyPartialPath -PathType Leaf) {
        Write-Host "Previous PowerShell partial download found. Resuming it safely..." -ForegroundColor Yellow

        Download-WithProgress -Url $Url -Destination $Destination `
            -DisplayName $DisplayName -TimeoutSeconds $TimeoutSeconds

        return
    }

    $aria2Exe = Get-Aria2Executable
    $destinationDirectory = Split-Path -Parent $Destination
    $aria2PartialName = (Split-Path -Leaf $Destination) + ".aria2.part"
    $aria2PartialPath = Join-Path $destinationDirectory $aria2PartialName

    Write-Host "Downloading $DisplayName using aria2..." -ForegroundColor Cyan

    $aria2Args = @(
        "--continue=true"
        "--allow-overwrite=false"
        "--auto-file-renaming=false"
        "--file-allocation=none"
        "--max-tries=3"
        "--retry-wait=3"
        "--timeout=$TimeoutSeconds"
        "--connect-timeout=30"
        "--summary-interval=1"
        "-x8"
        "-s8"
        "-k1M"
        "-d"
        $destinationDirectory
        "-o"
        $aria2PartialName
        $Url
    )

    & $aria2Exe @aria2Args
    $aria2ExitCode = $LASTEXITCODE

    if ($aria2ExitCode -eq 0 -and
        (Test-Path -LiteralPath $aria2PartialPath -PathType Leaf)) {

        try {
            Move-Item -LiteralPath $aria2PartialPath -Destination $Destination -ErrorAction Stop
            Write-Host "$DisplayName download completed with aria2." -ForegroundColor Green
            return
        }
        catch {
            Write-Host "Could not finalize aria2 download. Preserving partial files and using PowerShell fallback." -ForegroundColor Yellow
        }
    }

    Download-WithProgress -Url $Url -Destination $Destination `
        -DisplayName $DisplayName -TimeoutSeconds $TimeoutSeconds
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

        $existingArchitecture = (& $existingPython -c "import struct; print(struct.calcsize('P') * 8)" 2>$null | Out-String).Trim()
        if ($LASTEXITCODE -ne 0 -or $existingArchitecture -ne '64') {
            Stop-Setup "Runtime\Python311 is not a working 64-bit Python installation. Existing files have been preserved."
        }

        Write-Host "Existing portable Python: $existingVersion (64-bit)"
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

    $extractedArchitecture = (& $extractedPython -c "import struct; print(struct.calcsize('P') * 8)" 2>$null | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $extractedArchitecture -ne '64') {
        Stop-Setup "Downloaded Python archive did not pass 64-bit architecture validation."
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

        $existingNodeVersion = (& $existingNode --version 2>&1 | Out-String).Trim()
        if ($LASTEXITCODE -ne 0 -or $existingNodeVersion -ne 'v24.24.0') {
            Stop-Setup "Existing Runtime\node is not the required Node.js v24.24.0. It has been preserved."
        }

        $existingNpmVersion = (& $existingNpm --version 2>&1 | Out-String).Trim()
        if ($LASTEXITCODE -ne 0 -or $existingNpmVersion -notmatch '^11\.') {
            Stop-Setup "Existing Runtime\node npm is not a working npm 11 installation. It has been preserved."
        }

        Write-Host "Existing portable Node: $existingNodeVersion; npm: $existingNpmVersion"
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

    $stagedNode = Join-Path $extracted.FullName 'node.exe'
    $stagedNpm = Join-Path $extracted.FullName 'npm.cmd'
    $stagedNodeVersion = (& $stagedNode --version 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $stagedNodeVersion -ne 'v24.24.0') {
        Stop-Setup "Extracted portable Node.js failed version validation."
    }
    $stagedNpmVersion = (& $stagedNpm --version 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $stagedNpmVersion -notmatch '^11\.') {
        Stop-Setup "Extracted portable npm failed version validation."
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
    if ($LASTEXITCODE -ne 0 -or $nodeVersion -ne "v24.24.0") {
        Stop-Setup "Installed portable Node.js failed version validation."
    }
    $npmVersion = (& (Join-Path $NodeRoot "npm.cmd") --version 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $npmVersion -notmatch '^11\.') {
        Stop-Setup "Installed portable npm failed version validation."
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

    # Gyan's FFmpeg URL is rolling. Fetch the current checksum first so a cached
    # archive from an older release is never compared to a newer checksum blindly.
    if (Test-Path -LiteralPath $checksumFile -PathType Leaf) {
        Remove-Item -LiteralPath $checksumFile -Force
    }
    Download-WithProgress -Url $FfmpegChecksumUrl -Destination $checksumFile `
        -DisplayName "FFmpeg SHA-256 checksum" -TimeoutSeconds 60

    if (-not (Test-Path -LiteralPath $checksumFile -PathType Leaf)) {
        Stop-Setup "FFmpeg checksum download failed. Temporary files have been preserved."
    }

    $checksumText = Get-Content -LiteralPath $checksumFile -Raw
    $expectedHash = [regex]::Match($checksumText, "(?i)\b[0-9a-f]{64}\b").Value.ToLowerInvariant()
    if ([string]::IsNullOrWhiteSpace($expectedHash)) {
        Stop-Setup "Could not read the official FFmpeg SHA-256 checksum."
    }

    $archiveIsValid = $false
    if (Test-Path -LiteralPath $archive -PathType Leaf) {
        $archiveIsValid = ((Get-ArchiveSha256 -Path $archive) -eq $expectedHash)
        if (-not $archiveIsValid) {
            $staleArchive = "$archive.stale-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
            Move-Item -LiteralPath $archive -Destination $staleArchive
            Write-Host "Cached FFmpeg archive belongs to a different release; preserved as $staleArchive" -ForegroundColor Yellow
        }
    }

    if (-not $archiveIsValid) {
        # The URL is rolling, so a partial file may belong to an older release.
        # Do not append bytes from two different FFmpeg releases.
        if (Test-Path -LiteralPath "$archive.part" -PathType Leaf) {
            $stalePartial = "$archive.part.stale-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
            Move-Item -LiteralPath "$archive.part" -Destination $stalePartial
            Write-Host "Preserved an old partial FFmpeg download as $stalePartial" -ForegroundColor Yellow
        }
          Download-LargeFileWithAria2 -Url $FfmpegArchiveUrl -Destination $archive `
            -DisplayName "FFmpeg essentials archive" -TimeoutSeconds 1800
    }

    if (-not (Test-Path -LiteralPath $archive -PathType Leaf)) {
        Stop-Setup "FFmpeg archive download failed. Temporary files have been preserved."
    }

    $actualHash = Get-ArchiveSha256 -Path $archive
    if ($actualHash -ne $expectedHash) {
        $badArchive = "$archive.invalid-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Move-Item -LiteralPath $archive -Destination $badArchive
        Stop-Setup "FFmpeg SHA-256 verification failed. The downloaded archive was preserved as $badArchive. Retry setup to download the current release again."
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

    # Build and validate FFmpeg in the temporary work folder first. Only move
    # the complete validated runtime into Runtime\ffmpeg at the end.
    $stagedFfmpegRoot = Join-Path $work 'ffmpeg-stage'
    $destinationBin = Join-Path $stagedFfmpegRoot 'bin'
    New-Item -ItemType Directory -Path $destinationBin -Force | Out-Null
    Copy-Item -LiteralPath $extractedFfmpeg.FullName -Destination (Join-Path $destinationBin "ffmpeg.exe")
    Copy-Item -LiteralPath $sourceProbe -Destination (Join-Path $destinationBin "ffprobe.exe")

    & (Join-Path $destinationBin "ffmpeg.exe") -version *> $null
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Staged FFmpeg failed validation. Temporary files have been preserved."
    }

    & (Join-Path $destinationBin "ffprobe.exe") -version *> $null
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Staged FFprobe failed validation. Temporary files have been preserved."
    }

    if (Test-Path -LiteralPath $FfmpegRoot) {
        Stop-Setup "Runtime\ffmpeg appeared during installation. No existing files were overwritten."
    }
    Move-Item -LiteralPath $stagedFfmpegRoot -Destination $FfmpegRoot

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


function Test-FrontendDependencies {
    param(
        [string]$NodeExecutable,
        [string]$FrontendDirectory
    )

    $lockPath = Join-Path $FrontendDirectory "package-lock.json"
    if (-not (Test-Path -LiteralPath $lockPath -PathType Leaf)) {
        Write-Host "Frontend lockfile is missing; dependencies cannot be verified." -ForegroundColor Yellow
        return $false
    }

    # Node.js reads package-lock v3 safely and compares every direct dependency
    # and devDependency with the exact version installed in node_modules.
    $verificationScript = @'
const fs = require("fs");
const path = require("path");

const lockPath = process.argv[1];
const frontendDirectory = process.argv[2];

function fail(message) {
    console.error("[MISMATCH] " + message);
    process.exitCode = 1;
}

try {
    const lock = JSON.parse(fs.readFileSync(lockPath, "utf8"));

    if (lock.lockfileVersion !== 3) {
        throw new Error("Expected package-lock version 3; found " + lock.lockfileVersion);
    }

    const rootPackage = lock.packages && lock.packages[""];
    if (!rootPackage) {
        throw new Error("The package-lock root package entry is missing.");
    }

    const dependencies = Object.assign(
        {},
        rootPackage.dependencies || {},
        rootPackage.devDependencies || {}
    );

    const names = Object.keys(dependencies);
    if (names.length === 0) {
        throw new Error("No root dependencies were found in package-lock.json.");
    }

    let validCount = 0;

    for (const name of names) {
        const lockedPackage = lock.packages["node_modules/" + name];
        if (!lockedPackage || typeof lockedPackage.version !== "string") {
            fail(name + ": exact version is missing from package-lock.json.");
            continue;
        }

        const packageJsonPath = path.join(
            frontendDirectory,
            "node_modules",
            name,
            "package.json"
        );

        if (!fs.existsSync(packageJsonPath)) {
            fail(name + ": package is not installed (expected " + lockedPackage.version + ").");
            continue;
        }

        let installedPackage;
        try {
            installedPackage = JSON.parse(fs.readFileSync(packageJsonPath, "utf8"));
        } catch (error) {
            fail(name + ": installed package.json cannot be read.");
            continue;
        }

        if (installedPackage.version !== lockedPackage.version) {
            fail(
                name + ": expected " + lockedPackage.version +
                ", found " + (installedPackage.version || "unknown") + "."
            );
            continue;
        }

        validCount++;
        console.log("[OK] " + name + "@" + lockedPackage.version);
    }

    if (process.exitCode !== 1) {
        console.log("Verified " + validCount + " exact root dependency versions.");
    }
} catch (error) {
    console.error("[ERROR] " + error.message);
    process.exitCode = 1;
}
'@

    $verificationOutput = @(
        & $NodeExecutable -e $verificationScript $lockPath $FrontendDirectory 2>&1
    )
    $verificationExitCode = $LASTEXITCODE

    foreach ($line in $verificationOutput) {
        Write-Host ([string]$line)
    }

    return ($verificationExitCode -eq 0)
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


    Write-Step "Checking installed runtimes (system-first, portable fallback)"
    Write-OverallProgress -Percent 10 -Stage "Checking installed runtimes"

    $python = $null
    $pythonBasePrefix = $null
    $node = $null
    $npm = $null
    $ffmpeg = $null
    $ffprobe = $null

    # Python: reuse a working system Python 3.11 installation first.
    # Windows 10 may expose the Microsoft Store execution alias as python.exe.
    # Never invoke that alias; skip it and continue to the portable fallback.
    $pythonCommand = Get-Command "python.exe" -CommandType Application -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -notmatch '(?i)\\Microsoft\\WindowsApps\\' } |
        Select-Object -First 1

    if ($pythonCommand) {
        $candidatePython = $pythonCommand.Path
        try {
            $candidateVersion = (& $candidatePython --version 2>&1 | Out-String).Trim()
            $candidateExit = $LASTEXITCODE
        }
        catch {
            $candidateVersion = $_.Exception.Message
            $candidateExit = 1
        }

        if ($candidateExit -eq 0 -and $candidateVersion -match '^Python 3\.11\.') {
            try {
                $pipOutput = & $candidatePython -m pip --version *> $null
                $pipExit = $LASTEXITCODE
            }
            catch { $pipExit = 1 }

            if ($pipExit -eq 0) {
                $venvProbe = Join-Path $env:TEMP ("daniclip-python-venv-test-" + [guid]::NewGuid().ToString("N"))
                try {
                    & $candidatePython -m venv $venvProbe *> $null
                    $venvProbeExit = $LASTEXITCODE
                }
                catch { $venvProbeExit = 1 }

                $venvProbePython = Join-Path $venvProbe "Scripts\python.exe"
                $venvProbeRunExit = 1
                if ($venvProbeExit -eq 0 -and (Test-Path -LiteralPath $venvProbePython -PathType Leaf)) {
                    try {
                        & $venvProbePython --version *> $null
                        $venvProbeRunExit = $LASTEXITCODE
                    }
                    catch { $venvProbeRunExit = 1 }
                }

                if ($venvProbeExit -eq 0 -and $venvProbeRunExit -eq 0 -and
                    (Test-Path -LiteralPath $venvProbePython -PathType Leaf)) {
                    try {
                        $pythonBasePrefix = (& $candidatePython -c "import sys; print(sys.base_prefix)" 2>$null | Out-String).Trim()
                        $basePrefixExit = $LASTEXITCODE
                        $is64BitPython = (& $candidatePython -c "import struct; print(struct.calcsize('P') * 8)" 2>$null | Out-String).Trim()
                        $architectureExit = $LASTEXITCODE
                    }
                    catch {
                        $basePrefixExit = 1
                        $architectureExit = 1
                    }

                    if ($basePrefixExit -eq 0 -and $architectureExit -eq 0 -and
                        -not [string]::IsNullOrWhiteSpace($pythonBasePrefix) -and $is64BitPython -eq '64') {
                        $python = $candidatePython
                        Write-Host "System Python is ready: $candidateVersion ($python)" -ForegroundColor Green
                    }
                    else {
                        $pythonBasePrefix = $null
                        Write-Host "System Python failed base-prefix or 64-bit validation. Portable fallback will be used." -ForegroundColor Yellow
                    }
                }
                else {
                    Write-Host "System Python was found, but its venv support failed validation. Portable fallback will be used." -ForegroundColor Yellow
                }

                if (Test-Path -LiteralPath $venvProbe) {
                    Remove-Item -LiteralPath $venvProbe -Recurse -Force
                }
            }
            else {
                Write-Host "System Python was found, but pip is not working. Portable fallback will be used." -ForegroundColor Yellow
            }
        }
        else {
            Write-Host "System Python is not a working Python 3.11 installation. Portable fallback will be used." -ForegroundColor Yellow
        }
    }
    else {
        Write-Host "No usable system Python command found (Microsoft Store aliases are ignored)." -ForegroundColor Yellow
    }

    if (-not $python) {
        Write-Host "No suitable system Python 3.11 found. Preparing portable Python..." -ForegroundColor Yellow
        New-Item -ItemType Directory -Force -Path $RuntimeRoot, $DownloadCache | Out-Null
        Install-PortablePython
        $python = Join-Path $PythonRoot "python.exe"
        if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
            Stop-Setup "Portable Python installation did not produce python.exe."
        }
        try {
            $pythonBasePrefix = (& $python -c "import sys; print(sys.base_prefix)" 2>$null | Out-String).Trim()
            $basePrefixExit = $LASTEXITCODE
        }
        catch { $basePrefixExit = 1 }
        if ($basePrefixExit -ne 0 -or [string]::IsNullOrWhiteSpace($pythonBasePrefix)) {
            Stop-Setup "Could not determine the selected Python base prefix."
        }
        Write-Host "Using portable Python: $(& $python --version)" -ForegroundColor Green
    }

    # Node.js and npm: invalid commands must never prevent portable fallback.
    $nodeCommand = Get-Command "node.exe" -CommandType Application -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -notmatch '(?i)\\Microsoft\\WindowsApps\\' } |
        Select-Object -First 1
    $npmCommand = Get-Command "npm.cmd" -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1

    if ($nodeCommand -and $npmCommand) {
        $candidateNode = $nodeCommand.Path
        $candidateNpm = $npmCommand.Path
        try {
            $candidateNodeVersion = (& $candidateNode --version 2>&1 | Out-String).Trim()
            $nodeExit = $LASTEXITCODE
        }
        catch { $candidateNodeVersion = ''; $nodeExit = 1 }
        try {
            $candidateNpmVersion = (& $candidateNpm --version 2>&1 | Out-String).Trim()
            $npmExit = $LASTEXITCODE
        }
        catch { $candidateNpmVersion = ''; $npmExit = 1 }

        $nodeDirectory = [System.IO.Path]::GetDirectoryName($candidateNode)
        $npmDirectory = [System.IO.Path]::GetDirectoryName($candidateNpm)
        if ($nodeExit -eq 0 -and $npmExit -eq 0 -and
            $candidateNodeVersion -match '^v24\.' -and
            $candidateNpmVersion -match '^11\.' -and
            $nodeDirectory -ieq $npmDirectory) {
            $node = $candidateNode
            $npm = $candidateNpm
            Write-Host "System Node.js is ready: $candidateNodeVersion; npm: $candidateNpmVersion" -ForegroundColor Green
        }
        else {
            Write-Host "System Node.js/npm failed version or execution validation. Portable fallback will be used." -ForegroundColor Yellow
        }
    }

    if (-not $node -or -not $npm) {
        Write-Host "No suitable system Node.js 24 + npm found. Preparing portable Node.js..." -ForegroundColor Yellow
        New-Item -ItemType Directory -Force -Path $RuntimeRoot, $DownloadCache | Out-Null
        Install-PortableNode
        $node = Join-Path $NodeRoot "node.exe"
        $npm = Join-Path $NodeRoot "npm.cmd"
        if (-not (Test-Path -LiteralPath $node -PathType Leaf) -or
            -not (Test-Path -LiteralPath $npm -PathType Leaf)) {
            Stop-Setup "Portable Node.js installation did not produce node.exe and npm.cmd."
        }
    }

    # FFmpeg and FFprobe are validated as a pair; a broken system binary falls back.
    $ffmpegCommand = Get-Command "ffmpeg.exe" -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    $ffprobeCommand = Get-Command "ffprobe.exe" -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1

    if ($ffmpegCommand -and $ffprobeCommand) {
        $candidateFfmpeg = $ffmpegCommand.Path
        $candidateFfprobe = $ffprobeCommand.Path
        try {
            & $candidateFfmpeg -version *> $null
            $ffmpegExit = $LASTEXITCODE
        }
        catch { $ffmpegExit = 1 }
        try {
            & $candidateFfprobe -version *> $null
            $ffprobeExit = $LASTEXITCODE
        }
        catch { $ffprobeExit = 1 }

        if ($ffmpegExit -eq 0 -and $ffprobeExit -eq 0) {
            $ffmpeg = $candidateFfmpeg
            $ffprobe = $candidateFfprobe
            Write-Host "System FFmpeg and FFprobe are ready." -ForegroundColor Green
        }
        else {
            Write-Host "System FFmpeg/FFprobe failed validation. Portable fallback will be used." -ForegroundColor Yellow
        }
    }

    if (-not $ffmpeg -or -not $ffprobe) {
        Write-Host "No working system FFmpeg + FFprobe pair found. Preparing portable FFmpeg..." -ForegroundColor Yellow
        New-Item -ItemType Directory -Force -Path $RuntimeRoot, $DownloadCache | Out-Null
        Install-PortableFfmpeg
        $ffmpeg = Join-Path $FfmpegRoot "bin\ffmpeg.exe"
        $ffprobe = Join-Path $FfmpegRoot "bin\ffprobe.exe"
        if (-not (Test-Path -LiteralPath $ffmpeg -PathType Leaf) -or
            -not (Test-Path -LiteralPath $ffprobe -PathType Leaf)) {
            Stop-Setup "Portable FFmpeg installation did not produce ffmpeg.exe and ffprobe.exe."
        }
    }

    # Add only selected portable runtime folders. Existing system PATH remains intact.
    $selectedRuntimePaths = @()
    if ($python.StartsWith($PythonRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        $selectedRuntimePaths += $PythonRoot
    }
    if ($node.StartsWith($NodeRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        $selectedRuntimePaths += $NodeRoot
    }
    if ($ffmpeg.StartsWith($FfmpegRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        $selectedRuntimePaths += (Join-Path $FfmpegRoot "bin")
    }
    if ($selectedRuntimePaths.Count -gt 0) {
        $env:Path = (($selectedRuntimePaths + @($env:Path)) -join ';')
    }

    Write-Host "Selected Python: $(& $python --version) | $python"
    Write-Host "Selected Node: $(& $node --version) | $node"
    Write-Host "Selected npm: $(& $npm --version) | $npm"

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

    Write-OverallProgress -Percent 35 -Stage "Required runtimes ready"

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
    $VenvBackup = Join-Path $Backend ".venv.before_runtime_switch"

    if (Test-Path -LiteralPath $VenvDirectory) {
        $reuseVenv = $false

        if (Test-Path -LiteralPath $VenvPython -PathType Leaf) {
            try {
                $venvBase = (& $VenvPython -c "import sys; print(sys.base_prefix)" 2>$null).Trim()
                if ($LASTEXITCODE -eq 0 -and
                    -not [string]::IsNullOrWhiteSpace($venvBase) -and
                    -not [string]::IsNullOrWhiteSpace($pythonBasePrefix)) {
                    $venvBaseNormalized = [System.IO.Path]::GetFullPath($venvBase).TrimEnd([char[]]@('\', '/'))
                    $selectedBaseNormalized = [System.IO.Path]::GetFullPath($pythonBasePrefix).TrimEnd([char[]]@('\', '/'))

                    if ($venvBaseNormalized -ieq $selectedBaseNormalized) {
                        $reuseVenv = $true
                    }
                }
            }
            catch {
                Write-Host "Could not verify the existing .venv Python base. It will be preserved as a backup before recreation." -ForegroundColor Yellow
            }
        }

        if ($reuseVenv) {
            Write-Host "Existing backend .venv matches the selected Python installation; reusing it." -ForegroundColor Green
        }
        else {
            if (Test-Path -LiteralPath $VenvBackup) {
                Stop-Setup "Existing .venv is not compatible with the selected Python, and .venv.before_runtime_switch already exists. Both folders are preserved; rename the backup before retrying."
            }

            Write-Host "Existing .venv uses a different Python. Preserving it as .venv.before_runtime_switch." -ForegroundColor Yellow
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

    Write-Step "Checking backend dependencies"
    Write-OverallProgress -Percent 52 -Stage "Checking backend dependencies"

    # Record Python and pip environment for troubleshooting.
    Add-Content -LiteralPath $LogFile -Value "========== BACKEND PIP DIAGNOSTICS =========="
    Add-Content -LiteralPath $LogFile -Value "Python executable: $VenvPython"
    Add-Content -LiteralPath $LogFile -Value "Requirements file: $Requirements"

    $pipVersionOutput = & $VenvPython -m pip --version 2>&1
    Add-Content -LiteralPath $LogFile -Value ($pipVersionOutput | Out-String)

    $pythonVersionOutput = & $VenvPython --version 2>&1
    Add-Content -LiteralPath $LogFile -Value ($pythonVersionOutput | Out-String)

    # Local-only dependency check; no network downloads.
    $dependencyCheckOutput = & $VenvPython -m pip install --dry-run --no-index -r $Requirements 2>&1
    $dependencyCheckExit = $LASTEXITCODE

    Add-Content -LiteralPath $LogFile -Value "Local dependency check exit code: $dependencyCheckExit"
    Add-Content -LiteralPath $LogFile -Value ($dependencyCheckOutput | Out-String)

    if ($dependencyCheckExit -eq 0) {
        Write-Host "Backend dependencies already satisfy requirements; skipping pip downloads." -ForegroundColor Green
    }
    else {
        Write-Host "Some backend dependencies are missing or outdated; installing required packages." -ForegroundColor Yellow

        function Invoke-PipLogged {
            param(
                [string]$Label,
                [string[]]$Arguments
            )

            Write-Host ""
            Write-Host $Label -ForegroundColor Cyan

            Add-Content -LiteralPath $LogFile -Value ""
            Add-Content -LiteralPath $LogFile -Value "========== $Label =========="

            $output = & $VenvPython -m pip @Arguments 2>&1
            $exitCode = $LASTEXITCODE

            foreach ($line in $output) {
                Write-Host $line
            }

            Add-Content -LiteralPath $LogFile -Value ($output | Out-String)
            Add-Content -LiteralPath $LogFile -Value "Exit code: $exitCode"

            return [int]$exitCode
        }

        $commonPipOptions = @(
            "--disable-pip-version-check",
            "--retries", "5",
            "--timeout", "60"
        )

        $pipUpgradeExit = Invoke-PipLogged `
            -Label "Upgrading pip from official PyPI" `
            -Arguments ($commonPipOptions + @(
                "--index-url", "https://pypi.org/simple",
                "--upgrade", "pip"
            ))

        if ($pipUpgradeExit -ne 0) {
            Write-Host "Official PyPI pip upgrade failed. Trying Aliyun..." -ForegroundColor Yellow

            $pipUpgradeExit = Invoke-PipLogged `
                -Label "Upgrading pip from Aliyun fallback" `
                -Arguments ($commonPipOptions + @(
                    "--index-url", "https://mirrors.aliyun.com/pypi/simple",
                    "--upgrade", "pip"
                ))
        }

        if ($pipUpgradeExit -ne 0) {
            Stop-Setup "Pip upgrade failed on both indexes. Check setup.log for the complete errors."
        }

        $pipInstallExit = Invoke-PipLogged `
            -Label "Installing backend requirements from official PyPI" `
            -Arguments ($commonPipOptions + @(
                "--index-url", "https://pypi.org/simple",
                "-r", $Requirements
            ))

        if ($pipInstallExit -ne 0) {
            Write-Host "Official PyPI installation failed. Trying Aliyun..." -ForegroundColor Yellow

            $pipInstallExit = Invoke-PipLogged `
                -Label "Installing backend requirements from Aliyun fallback" `
                -Arguments ($commonPipOptions + @(
                    "--index-url", "https://mirrors.aliyun.com/pypi/simple",
                    "-r", $Requirements
                ))
        }

        if ($pipInstallExit -ne 0) {
            Stop-Setup "Backend dependency installation failed on both indexes. Complete diagnostics are available in setup.log."
        }
    }

    Write-Step "Validating backend dependencies"
    & $VenvPython -m pip check

    if ($LASTEXITCODE -ne 0) {
        Stop-Setup "Backend dependency validation failed. Check setup.log."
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
    $savedLockHash = ""

    if ((Test-Path -LiteralPath "node_modules" -PathType Container) -and
        (Test-Path -LiteralPath $frontendMarker -PathType Leaf)) {
        $savedLockHash = (Get-Content -LiteralPath $frontendMarker -Raw).Trim()
    }

    if (Test-Path -LiteralPath "node_modules" -PathType Container) {
        if ($savedLockHash -ne $lockHash) {
            Write-Host "Frontend lockfile marker is missing or outdated; exact lockfile installation is required." -ForegroundColor Yellow
        }
        else {
            Write-Host "Checking exact frontend dependency versions before reusing node_modules..."
            $frontendDependenciesReady = Test-FrontendDependencies `
                -NodeExecutable $node -FrontendDirectory $Frontend

            if ($frontendDependenciesReady) {
                & $npm ls --depth=0 *> $null
                if ($LASTEXITCODE -ne 0) {
                    Write-Host "npm reports an incomplete or invalid dependency tree." -ForegroundColor Yellow
                    $frontendDependenciesReady = $false
                }
            }
        }
    }

    if ($frontendDependenciesReady) {
        Write-Host "Lockfile hash and all direct dependency versions match; skipping npm ci." -ForegroundColor Green
    }
    else {
        $nodeModulesBackup = $null

        if (Test-Path -LiteralPath "node_modules" -PathType Container) {
            $backupName = "node_modules.before_setup_" + (Get-Date -Format "yyyyMMdd_HHmmss")
            $nodeModulesBackup = Join-Path $Frontend $backupName

            if (Test-Path -LiteralPath $nodeModulesBackup) {
                Pop-Location
                Stop-Setup "A frontend dependency backup already exists at $nodeModulesBackup. It has been preserved; resolve it before retrying."
            }

            Write-Host "Preserving existing node_modules before npm ci..."
            Move-Item -LiteralPath "node_modules" -Destination $nodeModulesBackup

            if (-not (Test-Path -LiteralPath $nodeModulesBackup -PathType Container)) {
                Pop-Location
                Stop-Setup "Could not preserve the previous node_modules folder. npm ci was not started."
            }
        }

        Write-Host "Frontend dependencies need installation; running npm ci..."
        & $npm ci --no-audit --no-fund
        $npmCiExitCode = $LASTEXITCODE

        if ($npmCiExitCode -ne 0) {
            if (Test-Path -LiteralPath "node_modules" -PathType Container) {
                Remove-Item -LiteralPath "node_modules" -Recurse -Force
            }

            if ($nodeModulesBackup -and (Test-Path -LiteralPath $nodeModulesBackup -PathType Container)) {
                Move-Item -LiteralPath $nodeModulesBackup -Destination "node_modules"
                Write-Host "Previous frontend dependencies have been restored." -ForegroundColor Yellow
            }

            Pop-Location
            Stop-Setup "Frontend dependency installation failed. Previous node_modules was restored when available."
        }

        if (-not (Test-Path -LiteralPath "node_modules" -PathType Container)) {
            if ($nodeModulesBackup -and (Test-Path -LiteralPath $nodeModulesBackup -PathType Container)) {
                Move-Item -LiteralPath $nodeModulesBackup -Destination "node_modules"
            }

            Pop-Location
            Stop-Setup "npm ci completed but node_modules was not created. Previous dependencies were restored when available."
        }

        Write-Host "Verifying newly installed frontend dependency versions..."
        $installedFrontendReady = Test-FrontendDependencies `
            -NodeExecutable $node -FrontendDirectory $Frontend

        if ($installedFrontendReady) {
            & $npm ls --depth=0 *> $null
            $installedFrontendReady = ($LASTEXITCODE -eq 0)
        }

        if (-not $installedFrontendReady) {
            Remove-Item -LiteralPath "node_modules" -Recurse -Force

            if ($nodeModulesBackup -and (Test-Path -LiteralPath $nodeModulesBackup -PathType Container)) {
                Move-Item -LiteralPath $nodeModulesBackup -Destination "node_modules"
                Write-Host "Previous frontend dependencies have been restored." -ForegroundColor Yellow
            }

            Pop-Location
            Stop-Setup "New frontend dependencies failed exact-version validation. Previous dependencies were restored when available."
        }

        Set-Content -LiteralPath $frontendMarker -Value $lockHash -Encoding ASCII

        if ($nodeModulesBackup -and (Test-Path -LiteralPath $nodeModulesBackup -PathType Container)) {
            try {
                Remove-Item -LiteralPath $nodeModulesBackup -Recurse -Force
            }
            catch {
                Write-Host "Warning: validated dependencies are ready, but the old backup remains at $nodeModulesBackup" -ForegroundColor Yellow
            }
        }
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
             Download-LargeFileWithAria2 -Url $ModelUrl -Destination $Archive `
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

        Write-Step "Validating ASR model archive"

        # Read the complete bzip2 tar stream before extraction. This verifies the
        # archive stream and lists each member path.
        $archiveEntries = @(& tar.exe -tjf $Archive 2>&1)
        $archiveTestExitCode = $LASTEXITCODE

        if ($archiveTestExitCode -ne 0 -or $archiveEntries.Count -eq 0) {
            $invalidArchive = "$Archive.invalid-$([guid]::NewGuid().ToString('N'))"
            Move-Item -LiteralPath $Archive -Destination $invalidArchive
            Stop-Setup "ASR model archive integrity test failed. The archive was preserved as $invalidArchive; extraction was not started."
        }

        # bsdtar verbose mode identifies member types. This model needs only
        # ordinary files and directories, so reject links and special entries.
        $archiveDetails = @(& tar.exe -tvvjf $Archive 2>&1)
        $archiveDetailsExitCode = $LASTEXITCODE

        if ($archiveDetailsExitCode -ne 0 -or $archiveDetails.Count -eq 0) {
            $invalidArchive = "$Archive.invalid-$([guid]::NewGuid().ToString('N'))"
            Move-Item -LiteralPath $Archive -Destination $invalidArchive
            Stop-Setup "ASR model archive member-type validation failed. The archive was preserved as $invalidArchive; extraction was not started."
        }

        foreach ($archiveDetail in $archiveDetails) {
            $detailText = ([string]$archiveDetail).Trim()

            if ([string]::IsNullOrWhiteSpace($detailText)) {
                continue
            }

            # bsdtar -tv output starts with the Unix file-type character:
            # '-' for regular files, 'd' for directories, 'l' for symlinks.
            # Hard links are reported with a "link to" target by bsdtar.
            if ($detailText -notmatch '^[\-d]' -or
                $detailText -match '(?i)\s(?:->|link to)\s') {
                $unsafeArchive = "$Archive.unsafe-$([guid]::NewGuid().ToString('N'))"
                Move-Item -LiteralPath $Archive -Destination $unsafeArchive
                Stop-Setup "ASR model archive contains a link or unsupported special entry. The archive was preserved as $unsafeArchive; extraction was not started."
            }
        }

               # Reject unsafe paths and Windows-incompatible archive entry names.
        foreach ($archiveEntry in $archiveEntries) {
            $entryPath = ([string]$archiveEntry).Trim().Replace('\', '/')

            while ($entryPath.StartsWith("./")) {
                $entryPath = $entryPath.Substring(2)
            }

            $entryPath = $entryPath.TrimEnd('/')
            $pathParts = $entryPath.Split('/')

            $unsafePath = (
                [string]::IsNullOrWhiteSpace($entryPath) -or
                $entryPath.StartsWith('/') -or
                $entryPath -match '^[A-Za-z]:' -or
                $entryPath -match '(^|/)\.\.(/|$)' -or
                $entryPath -match '[\x00-\x1F<>:"|?*]'
            )

            foreach ($pathPart in $pathParts) {
                if ([string]::IsNullOrWhiteSpace($pathPart) -or
                    $pathPart -match '[ .]$' -or
                    $pathPart -match '^(?i:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?$') {
                    $unsafePath = $true
                    break
                }
            }

            if ($unsafePath) {
                $unsafeArchive = "$Archive.unsafe-$([guid]::NewGuid().ToString('N'))"
                Move-Item -LiteralPath $Archive -Destination $unsafeArchive
                Stop-Setup "ASR model archive contains a Windows-incompatible or unsafe path. The archive was preserved as $unsafeArchive; extraction was not started."
            }
        }

        Write-Host "ASR archive integrity, member types, and entry paths passed validation." -ForegroundColor Green
        Write-Step "Extracting ASR model archive"

        & tar.exe -xjf $Archive -C $WorkDirectory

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

    # Preserve any existing shortcut before creating a new one.
    if (Test-Path -LiteralPath $ShortcutPath -PathType Leaf) {
        $ShortcutBackupPath = "$ShortcutPath.previous-$(Get-Date -Format 'yyyyMMdd-HHmmss').lnk"

        Move-Item -LiteralPath $ShortcutPath -Destination $ShortcutBackupPath -ErrorAction Stop

        Write-Host "Existing Desktop shortcut preserved: $ShortcutBackupPath" -ForegroundColor Yellow
    }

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
