param([switch]$RepairDependencies)
$ErrorActionPreference='Stop'
$prefix=$null
if ($env:MAXKCUT_CONDA_PREFIX -and (Split-Path $env:MAXKCUT_CONDA_PREFIX -Leaf) -ieq 'maxkcut') { $prefix=$env:MAXKCUT_CONDA_PREFIX }
if (-not $prefix -and $env:CONDA_PREFIX -and (Split-Path $env:CONDA_PREFIX -Leaf) -ieq 'maxkcut') { $prefix=$env:CONDA_PREFIX }
if (-not $prefix -and (Get-Command conda -ErrorAction SilentlyContinue)) {
  $json=(& conda env list --json | Out-String | ConvertFrom-Json)
  foreach ($e in @($json.envs)) { if ((Split-Path $e -Leaf) -ieq 'maxkcut' -and (Test-Path (Join-Path $e 'python.exe'))) { $prefix=$e; break } }
}
if (-not $prefix) {
  foreach ($candidate in @("$env:LOCALAPPDATA\miniconda3\envs\maxkcut","$env:USERPROFILE\miniconda3\envs\maxkcut",'C:\ProgramData\miniconda3\envs\maxkcut')) {
    if (Test-Path (Join-Path $candidate 'python.exe')) { $prefix=$candidate; break }
  }
}
if (-not $prefix -or -not (Test-Path (Join-Path $prefix 'python.exe'))) { throw 'Existing Conda unavailable' }
$env:CONDA_PREFIX=$prefix; $env:CONDA_DEFAULT_ENV='maxkcut'
foreach ($part in @('Library\mingw-w64\bin','Library\usr\bin','Library\bin','Scripts','')) {
  $p=Join-Path $prefix $part; if (Test-Path $p) { $env:PATH="$p;$env:PATH" }
}
$env:PYTHONPATH=(Join-Path (Get-Location).Path 'src')+';'+(Join-Path (Get-Location).Path 'scripts')
$env:NUMBA_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'; $env:OMP_NUM_THREADS='1'

$python=Join-Path $prefix 'python.exe'
$archive=Join-Path $env:USERPROFILE 'maxkcut-archives\experiment043\snap-recommended-rank-v1'
New-Item -ItemType Directory -Force -Path $archive | Out-Null
# Only the explicitly authorized preflight may change this Conda environment.
# Install the missing, dependency-free wheel without upgrading NumPy/Numba/BLAS.
& $python -c "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('psutil') is not None else 42)"
$probeExit=$LASTEXITCODE
if ($probeExit -eq 42) {
  if (-not $RepairDependencies) { throw 'psutil missing; run the Experiment043 VM preflight with -RepairDependencies' }
  Write-Host "Installing psutil 7.2.2 in existing Conda prefix: $prefix"
  & $python -m pip --disable-pip-version-check install --no-user --no-deps --only-binary=:all: 'psutil==7.2.2'
  if ($LASTEXITCODE -ne 0) { throw 'Targeted psutil installation failed; no numerical stages started' }
} elseif ($probeExit -ne 0) { throw "Conda dependency probe failed: $probeExit" }
# HDF5 loader is needed for the four SuiteSparse SNAP MATLAB v7.3 files.
& $python -c "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('h5py') is not None else 42)"
$probeExit=$LASTEXITCODE
if ($probeExit -eq 42) {
  if (-not $RepairDependencies) { throw 'h5py missing; run Experiment043 VM preflight' }
  Write-Host "Installing h5py in existing Conda prefix without dependency upgrades: $prefix"
  & $python -m pip --disable-pip-version-check install --no-user --no-deps --only-binary=:all: 'h5py>=3.12,<4'
  if ($LASTEXITCODE -ne 0) { throw 'Targeted h5py installation failed; archive retained' }
} elseif ($probeExit -ne 0) { throw "h5py dependency probe failed: $probeExit" }
& $python -c "import sys, numpy, scipy, numba, threadpoolctl, psutil, h5py; print('Python:',sys.executable,sys.version); print('NumPy:',numpy.__version__,'SciPy:',scipy.__version__,'Numba:',numba.__version__,'threadpoolctl:',threadpoolctl.__version__,'psutil:',psutil.__version__,'h5py:',h5py.__version__); print('Available RAM:',psutil.virtual_memory().available); assert psutil.virtual_memory().available > 0"
if ($LASTEXITCODE -ne 0) { throw 'Conda import or RAM probe failed; do not upgrade numerical dependencies automatically' }

