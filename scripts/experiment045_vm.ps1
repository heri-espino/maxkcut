param()
$ErrorActionPreference = 'Stop'

if ($env:RUNNER_NAME -ne 'action-runner-maxkut') {
  throw "Wrong runner: expected action-runner-maxkut, got '$env:RUNNER_NAME'."
}

$prefix = $null
if ($env:MAXKCUT_CONDA_PREFIX -and (Split-Path $env:MAXKCUT_CONDA_PREFIX -Leaf) -ieq 'maxkcut') {
  $prefix = $env:MAXKCUT_CONDA_PREFIX
}
if (-not $prefix -and $env:CONDA_PREFIX -and (Split-Path $env:CONDA_PREFIX -Leaf) -ieq 'maxkcut') {
  $prefix = $env:CONDA_PREFIX
}
if (-not $prefix -and (Get-Command conda -ErrorAction SilentlyContinue)) {
  $json = (& conda env list --json | Out-String | ConvertFrom-Json)
  foreach ($e in @($json.envs)) {
    if ((Split-Path $e -Leaf) -ieq 'maxkcut' -and (Test-Path (Join-Path $e 'python.exe'))) {
      $prefix = $e
      break
    }
  }
}
if (-not $prefix) {
  foreach ($candidate in @(
    "$env:LOCALAPPDATA\miniconda3\envs\maxkcut",
    "$env:USERPROFILE\miniconda3\envs\maxkcut",
    'C:\ProgramData\miniconda3\envs\maxkcut'
  )) {
    if (Test-Path (Join-Path $candidate 'python.exe')) {
      $prefix = $candidate
      break
    }
  }
}
if (-not $prefix -or -not (Test-Path (Join-Path $prefix 'python.exe'))) {
  throw 'The existing maxkcut Conda environment is unavailable; no environment was created or modified.'
}

$env:CONDA_PREFIX = $prefix
$env:CONDA_DEFAULT_ENV = 'maxkcut'
foreach ($part in @('Library\mingw-w64\bin', 'Library\usr\bin', 'Library\bin', 'Scripts', '')) {
  $p = Join-Path $prefix $part
  if (Test-Path $p) { $env:PATH = "$p;$env:PATH" }
}
$env:PYTHONPATH = (Join-Path (Get-Location).Path 'src') + ';' + (Join-Path (Get-Location).Path 'scripts')
$env:NUMBA_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'

$python = Join-Path $prefix 'python.exe'
& $python -c "import sys, numpy, scipy, numba, threadpoolctl, psutil, h5py; v=psutil.virtual_memory(); print('Python:',sys.executable,sys.version); print('NumPy:',numpy.__version__,'SciPy:',scipy.__version__,'Numba:',numba.__version__,'threadpoolctl:',threadpoolctl.__version__,'psutil:',psutil.__version__,'h5py:',h5py.__version__); print('Total RAM bytes:',v.total); print('Available RAM bytes:',v.available); print('CPU count:',psutil.cpu_count(logical=True)); assert v.available >= 8*2**30"
if ($LASTEXITCODE -ne 0) {
  throw 'The existing Conda environment or minimum RAM preflight failed; no EVA factorization started.'
}

$archive = Join-Path $env:USERPROFILE 'maxkcut-archives\experiment045\snap-memory-calibrated-eva-v1'
New-Item -ItemType Directory -Force -Path $archive | Out-Null
$disk = [System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($archive))
Write-Host "Runner: $env:RUNNER_NAME"
Write-Host "Conda prefix: $prefix"
Write-Host "Archive: $archive"
Write-Host ("Free disk bytes: " + $disk.AvailableFreeSpace)
