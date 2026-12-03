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
$archive=Join-Path $env:USERPROFILE 'maxkcut-archives\experiment041\snap-rounding-v1'
New-Item -ItemType Directory -Force -Path $archive | Out-Null
& $python -c "import numpy, scipy, numba, threadpoolctl, psutil; print(numpy.__version__, numba.__version__)"
if ($LASTEXITCODE -ne 0) { throw 'Existing Conda lacks experiment dependencies; do not modify active environment silently' }
