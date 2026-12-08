param([string]$SourceCommit = $env:GITHUB_SHA)
$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'PCBI102-21') { throw 'Wrong physical machine' }
if ($env:RUNNER_NAME -and $env:RUNNER_NAME -ine 'PCBI102-21') { throw 'Wrong runner' }
if ($SourceCommit -notmatch '^[0-9a-f]{40}
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $repo
if (Test-Path (Join-Path $repo 'bootstrap-source-commit.txt')) {
    if ((Get-Content (Join-Path $repo 'bootstrap-source-commit.txt') -Raw).Trim() -ne $SourceCommit) { throw 'Source bundle commit mismatch' }
}
$active = Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('python.exe','pythonw.exe') -and $_.CommandLine -match 'maxkcut|experiment0[23456789]' }
if ($active) { throw 'Research process active; provisioning deferred to avoid interference' }
$runtime = Join-Path $env:LOCALAPPDATA 'maxkcut-runtime'
$root = Join-Path $runtime 'envs'
$conda = $null
$archive = Join-Path $env:USERPROFILE 'maxkcut-archives'
$runKey = if ($env:GITHUB_RUN_ID) { "$env:GITHUB_RUN_ID-$env:GITHUB_RUN_ATTEMPT" } else { [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') }
$receipt = Join-Path $runtime "bootstrap-receipts\pcbi102-21-$runKey"
New-Item -ItemType Directory -Force -Path $runtime,$archive,$receipt | Out-Null
if ($env:GITHUB_ENV) { Add-Content $env:GITHUB_ENV "MAXKCUT_BOOTSTRAP_RECEIPT=$receipt" }
$cpu = Get-CimInstance Win32_Processor
$machine = Get-CimInstance Win32_ComputerSystem
$disks = Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3'
$hardware = [ordered]@{ computer=$env:COMPUTERNAME; logical_processors=$machine.NumberOfLogicalProcessors; physical_cores=($cpu | Measure-Object NumberOfCores -Sum).Sum; cpu=@($cpu | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors); ram_bytes=$machine.TotalPhysicalMemory; disks=@($disks | Select-Object DeviceID,Size,FreeSpace); video=@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion); archive=$archive; runtime=$runtime; git_commit=$SourceCommit; utc=[DateTime]::UtcNow.ToString('o') }
$hardware | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 (Join-Path $receipt 'hardware.json')
$hardware | ConvertTo-Json -Depth 5 | Write-Host
# Use the existing installation; never reinstall or change the base environment.
$candidates = @($env:CONDA_EXE)
$cmd = Get-Command conda.exe -ErrorAction SilentlyContinue
if ($cmd) { $candidates += $cmd.Source }
foreach ($parent in @($env:USERPROFILE,$env:LOCALAPPDATA,$env:ProgramData,'C:\')) {
    if ($parent) {
        foreach ($name in @('miniconda3','Miniconda3','anaconda3','Anaconda3','miniforge3','Miniforge3','mambaforge')) {
            $candidates += Join-Path (Join-Path $parent $name) 'Scripts\conda.exe'
        }
    }
}
$conda = $candidates | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) } | Select-Object -First 1
if (-not $conda) { throw 'Existing conda.exe is not visible to the runner account. Set CONDA_EXE to its full path and restart listener if needed.' }
Write-Host "Existing Conda executable: $conda"
New-Item -ItemType Directory -Force -Path $root | Out-Null

& $conda --version
if ($LASTEXITCODE -ne 0) { throw 'Conda version check failed' }
$env:CONDA_CHANNEL_PRIORITY = 'strict'
$env:PYTHONPATH = "$repo\src;$repo\scripts"
$env:NUMBA_NUM_THREADS = [string][Math]::Max(1,[Math]::Min(32,[int]$machine.NumberOfLogicalProcessors))
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$prefix = Join-Path $root 'maxkcut'
if (-not (Test-Path "$prefix\python.exe")) {
    if (Test-Path $prefix) { throw 'Incomplete maxkcut prefix; inspect before retrying' }
    & $conda create --yes --prefix $prefix --override-channels -c conda-forge 'python=3.12' 'numpy>=1.26,<2.4' 'scipy>=1.11,<2' 'numba>=0.67,<0.69' 'threadpoolctl>=3.4' 'psutil=7.2.2' 'h5py>=3.12,<4' 'cvxpy>=1.5' scs matplotlib pandas scikit-learn networkx pytest pip
    if ($LASTEXITCODE -ne 0) { throw 'CPU environment creation failed' }
}
function Run-Env {
    param([string]$Prefix,[string[]]$Arguments)
    & $conda run --no-capture-output --prefix $Prefix @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Validation failed: $($Arguments -join ' ')" }
}
Run-Env -Prefix $prefix -Arguments @('python','-c','import sys,numpy,scipy,numba,psutil,h5py,cvxpy,threadpoolctl,matplotlib,pandas,sklearn; print(sys.version); print(numpy.__version__,scipy.__version__,numba.__version__); print(psutil.virtual_memory()); print(cvxpy.installed_solvers())')
Run-Env -Prefix $prefix -Arguments @('python','-u','scripts/experiment044_rank_comparison.py','test')
Run-Env -Prefix $prefix -Arguments @('python','-u','scripts/experiment049_eva.py','test','--backend','cpu')
& $conda list --explicit --prefix $prefix | Set-Content -Encoding ASCII (Join-Path $receipt 'cpu-explicit.txt')
if ($LASTEXITCODE -ne 0) { throw 'Failed to record CPU environment' }
$gpuStatus = 'not_detected'
$nvsmi = Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue
if (-not $nvsmi) { $candidate = Join-Path $env:ProgramFiles 'NVIDIA Corporation\NVSMI\nvidia-smi.exe'; if (Test-Path $candidate) { $nvsmi = Get-Item $candidate } }
if ($nvsmi) {
    $nvPath = if ($nvsmi.Source) { $nvsmi.Source } else { $nvsmi.FullName }
    $nvInfo = & $nvPath --query-gpu=name,driver_version,memory.total --format=csv,noheader
    if ($LASTEXITCODE -eq 0) {
        $nvInfo | Set-Content -Encoding UTF8 (Join-Path $receipt 'nvidia-smi.txt')
        $gpuStatus = 'detected_not_validated'
        try {
            $gpu = Join-Path $root 'maxkcut-eva049'
            if (-not (Test-Path "$gpu\python.exe")) {
                if (Test-Path $gpu) { throw 'Incomplete GPU prefix; inspect before retrying' }
                & $conda create --yes --prefix $gpu --override-channels -c conda-forge 'python=3.12' 'numpy>=1.26,<2.4' 'scipy>=1.11,<2' 'numba>=0.67,<0.69' 'threadpoolctl>=3.4' 'psutil=7.2.2' 'h5py>=3.12,<4' cupy 'cuda-version=12.8'
                if ($LASTEXITCODE -ne 0) { throw 'GPU environment creation failed' }
            }
            $env:CUDA_PATH = Join-Path $gpu 'Library'
            Run-Env -Prefix $gpu -Arguments @('python','-u','scripts/experiment049_eva.py','test','--backend','gpu')
            & $conda list --explicit --prefix $gpu | Set-Content -Encoding ASCII (Join-Path $receipt 'gpu-explicit.txt')
            if ($LASTEXITCODE -ne 0) { throw 'Failed to record GPU environment' }
            $gpuStatus = 'validated'
        } catch { $gpuStatus = 'failed'; Write-Warning $_.Exception.Message; $_.Exception.Message | Set-Content -Encoding UTF8 (Join-Path $receipt 'gpu-error.txt') }
    } else { $gpuStatus = 'driver_probe_failed' }
}
$status = [ordered]@{ cpu='validated'; gpu=$gpuStatus; conda=$conda; cpu_prefix=$prefix; gpu_prefix=(Join-Path $root 'maxkcut-eva049'); archive=$archive; receipt=$receipt; git_commit=$hardware.git_commit; utc=[DateTime]::UtcNow.ToString('o') }
$status | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $receipt 'status.json')
$status | ConvertTo-Json | Write-Host
if ($env:GITHUB_ENV) { Add-Content $env:GITHUB_ENV "MAXKCUT_BOOTSTRAP_RECEIPT=$receipt" }
) { throw 'A pinned source commit is required' }
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $repo
$active = Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('python.exe','pythonw.exe') -and $_.CommandLine -match 'maxkcut|experiment0[23456789]' }
if ($active) { throw 'Research process active; provisioning deferred to avoid interference' }
$runtime = Join-Path $env:LOCALAPPDATA 'maxkcut-runtime'
$root = Join-Path $runtime 'miniforge3'
$conda = Join-Path $root 'Scripts\conda.exe'
$archive = Join-Path $env:USERPROFILE 'maxkcut-archives'
$receipt = Join-Path $runtime 'bootstrap-receipts'
New-Item -ItemType Directory -Force -Path $runtime,$archive,$receipt | Out-Null
if ($env:GITHUB_ENV) { Add-Content $env:GITHUB_ENV "MAXKCUT_BOOTSTRAP_RECEIPT=$receipt" }
$cpu = Get-CimInstance Win32_Processor
$machine = Get-CimInstance Win32_ComputerSystem
$disks = Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3'
$hardware = [ordered]@{ computer=$env:COMPUTERNAME; logical_processors=$machine.NumberOfLogicalProcessors; physical_cores=($cpu | Measure-Object NumberOfCores -Sum).Sum; cpu=@($cpu | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors); ram_bytes=$machine.TotalPhysicalMemory; disks=@($disks | Select-Object DeviceID,Size,FreeSpace); video=@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion); archive=$archive; runtime=$runtime; git_commit=(& git rev-parse HEAD); utc=[DateTime]::UtcNow.ToString('o') }
$hardware | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 (Join-Path $receipt 'hardware.json')
$hardware | ConvertTo-Json -Depth 5 | Write-Host
if (-not (Test-Path $conda)) {
    if (Test-Path $root) { throw 'Incomplete Miniforge directory exists; inspect it before retrying, do not delete automatically' }
    $version = '26.3.2-3'
    $asset = "Miniforge3-$version-Windows-x86_64.exe"
    $url = "https://github.com/conda-forge/miniforge/releases/download/$version/$asset"
    $installer = Join-Path $runtime $asset
    $hashfile = "$installer.sha256"
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $installer
    Invoke-WebRequest -UseBasicParsing -Uri "$url.sha256" -OutFile $hashfile
    $expected = [regex]::Match((Get-Content -Raw $hashfile), '(?i)\b[0-9a-f]{64}\b').Value
    $actual = (Get-FileHash -Algorithm SHA256 $installer).Hash
    if (-not $expected -or $actual -ine $expected) { throw 'Installer SHA-256 verification failed' }
    $p = Start-Process -FilePath $installer -ArgumentList "/InstallationType=JustMe /RegisterPython=0 /AddToPath=0 /S /D=$root" -Wait -PassThru
    if ($p.ExitCode -ne 0 -or -not (Test-Path $conda)) { throw "Miniforge install failed: $($p.ExitCode)" }
}
& $conda --version
if ($LASTEXITCODE -ne 0) { throw 'Conda version check failed' }
$env:PYTHONPATH = "$repo\src;$repo\scripts"
$env:NUMBA_NUM_THREADS = [string][Math]::Max(1,[Math]::Min(32,[int]$machine.NumberOfLogicalProcessors))
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$prefix = Join-Path $root 'envs\maxkcut'
if (-not (Test-Path "$prefix\python.exe")) {
    if (Test-Path $prefix) { throw 'Incomplete maxkcut prefix; inspect before retrying' }
    & $conda create --yes --prefix $prefix --override-channels -c conda-forge 'python=3.12' 'numpy>=1.26,<2.4' 'scipy>=1.11,<2' 'numba>=0.67,<0.69' 'threadpoolctl>=3.4' 'psutil=7.2.2' 'h5py>=3.12,<4' 'cvxpy>=1.5' scs matplotlib pandas scikit-learn networkx pytest pip
    if ($LASTEXITCODE -ne 0) { throw 'CPU environment creation failed' }
}
function Run-Env {
    param([string]$Prefix,[string[]]$Arguments)
    & $conda run --no-capture-output --prefix $Prefix @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Validation failed: $($Arguments -join ' ')" }
}
Run-Env -Prefix $prefix -Arguments @('python','-c','import sys,numpy,scipy,numba,psutil,h5py,cvxpy,threadpoolctl,matplotlib,pandas,sklearn; print(sys.version); print(numpy.__version__,scipy.__version__,numba.__version__); print("RAM",psutil.virtual_memory()); print("CVXPY",cvxpy.installed_solvers())')
Run-Env -Prefix $prefix -Arguments @('python','-u','scripts/experiment044_rank_comparison.py','test')
Run-Env -Prefix $prefix -Arguments @('python','-u','scripts/experiment049_eva.py','test','--backend','cpu')
& $conda list --explicit --prefix $prefix | Set-Content -Encoding ASCII (Join-Path $receipt 'cpu-explicit.txt')
if ($LASTEXITCODE -ne 0) { throw 'Failed to record CPU environment' }
$gpuStatus = 'not_detected'
$nvsmi = Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue
if (-not $nvsmi) { $candidate = Join-Path $env:ProgramFiles 'NVIDIA Corporation\NVSMI\nvidia-smi.exe'; if (Test-Path $candidate) { $nvsmi = Get-Item $candidate } }
if ($nvsmi) {
    $nvPath = if ($nvsmi.Source) { $nvsmi.Source } else { $nvsmi.FullName }
    $nvInfo = & $nvPath --query-gpu=name,driver_version,memory.total --format=csv,noheader
    if ($LASTEXITCODE -eq 0) {
        $nvInfo | Set-Content -Encoding UTF8 (Join-Path $receipt 'nvidia-smi.txt')
        $gpuStatus = 'detected_not_validated'
        try {
            $gpu = Join-Path $root 'envs\maxkcut-eva049'
            if (-not (Test-Path "$gpu\python.exe")) {
                if (Test-Path $gpu) { throw 'Incomplete GPU prefix; inspect before retrying' }
                & $conda env create --yes --prefix $gpu --file (Join-Path $repo 'environment-eva049.yml')
                if ($LASTEXITCODE -ne 0) { throw 'GPU environment creation failed' }
            }
            $env:CUDA_PATH = Join-Path $gpu 'Library'
            Run-Env -Prefix $gpu -Arguments @('python','-u','scripts/experiment049_eva.py','test','--backend','gpu')
            & $conda list --explicit --prefix $gpu | Set-Content -Encoding ASCII (Join-Path $receipt 'gpu-explicit.txt')
            if ($LASTEXITCODE -ne 0) { throw 'Failed to record GPU environment' }
            $gpuStatus = 'validated'
        } catch { $gpuStatus = 'failed'; Write-Warning $_.Exception.Message; $_.Exception.Message | Set-Content -Encoding UTF8 (Join-Path $receipt 'gpu-error.txt') }
    } else { $gpuStatus = 'driver_probe_failed' }
}
$status = [ordered]@{ cpu='validated'; gpu=$gpuStatus; conda=$conda; cpu_prefix=$prefix; archive=$archive; receipt=$receipt; git_commit=$hardware.git_commit; utc=[DateTime]::UtcNow.ToString('o') }
$status | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $receipt 'status.json')
$status | ConvertTo-Json | Write-Host
if ($env:GITHUB_ENV) { Add-Content $env:GITHUB_ENV "MAXKCUT_BOOTSTRAP_RECEIPT=$receipt" }
