param()
$ErrorActionPreference = 'Stop'

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$environmentFile = Join-Path $repoRoot 'environment-eva046.yml'
if (-not (Test-Path $environmentFile)) { throw "Missing environment specification: $environmentFile" }

if ($env:RUNNER_NAME -ne 'action-runner-maxkut') {
  throw "Wrong runner: expected action-runner-maxkut, got '$env:RUNNER_NAME'."
}
if ($env:COMPUTERNAME -ne 'PCAG103A-15') {
  throw "Wrong physical VM: expected PCAG103A-15, got '$env:COMPUTERNAME'."
}

# Discover and use the Miniconda installation already present on the VM.
# Never load the user's PowerShell profile and never call conda activate:
# the profile previously attempted to activate a stale analisis-textos env.
$condaRoots = @(
  (Join-Path $env:LOCALAPPDATA 'miniconda3'),
  (Join-Path $env:USERPROFILE 'miniconda3'),
  'C:\ProgramData\miniconda3',
  'C:\Miniconda3'
)
$condaExe = $null
$condaRoot = $null
foreach ($root in $condaRoots) {
  foreach ($relative in @('Scripts\conda.exe', 'condabin\conda.bat', 'condabin\conda.exe')) {
    $candidate = Join-Path $root $relative
    if (Test-Path $candidate) { $condaExe = $candidate; $condaRoot = $root; break }
  }
  if ($condaExe) { break }
}
if (-not $condaExe) {
  $command = Get-Command conda -ErrorAction SilentlyContinue
  if ($command -and $command.Source -and (Test-Path $command.Source)) {
    $condaExe = $command.Source
    $condaRoot = Split-Path -Parent (Split-Path -Parent $condaExe)
  }
}
if (-not $condaExe -or -not (Test-Path $condaExe)) {
  throw 'Existing Miniconda installation not found; no environment was created.'
}
& $condaExe --version
if ($LASTEXITCODE -ne 0) { throw 'Existing Conda installation failed its version check.' }

# Dedicated environment; no existing user environment is changed.
$prefix = Join-Path $condaRoot 'envs\maxkcut-eva046'
$python = Join-Path $prefix 'python.exe'
if (-not (Test-Path $python)) {
  if (Test-Path (Join-Path $prefix 'conda-meta\history')) {
    & $condaExe env update --prefix $prefix --file $environmentFile --prune --yes
  } else {
    if (Test-Path $prefix) { Remove-Item -LiteralPath $prefix -Recurse -Force }
    & $condaExe env create --prefix $prefix --file $environmentFile --yes
  }
  if ($LASTEXITCODE -ne 0) { throw 'Experiment046 Conda environment provisioning failed.' }
}

$env:CONDA_PREFIX = $prefix
$env:CONDA_DEFAULT_ENV = 'maxkcut-eva046'
$env:MAXKCUT_CONDA_PREFIX = $prefix
foreach ($part in @('Library\mingw-w64\bin', 'Library\usr\bin', 'Library\bin', 'Scripts', '')) {
  $directory = Join-Path $prefix $part
  if (Test-Path $directory) { $env:PATH = "$directory;$env:PATH" }
}
$env:PYTHONPATH = (Join-Path $repoRoot 'src') + ';' + (Join-Path $repoRoot 'scripts')
$env:NUMBA_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'

$probe = "import sys,numpy,scipy,numba,threadpoolctl,psutil,h5py; print('Python:',sys.executable,sys.version); print('NumPy:',numpy.__version__,'SciPy:',scipy.__version__,'Numba:',numba.__version__,'threadpoolctl:',threadpoolctl.__version__,'psutil:',psutil.__version__,'h5py:',h5py.__version__); v=psutil.virtual_memory(); print('Total RAM bytes:',v.total); print('Available RAM bytes:',v.available); print('CPU count:',psutil.cpu_count(logical=True)); assert v.available >= 8*2**30"
& $python -c $probe
if ($LASTEXITCODE -ne 0) { throw 'Experiment046 numerical environment preflight failed.' }

$archive = Join-Path $env:USERPROFILE 'maxkcut-archives\experiment046\snap-remaining-ten-mixed-precision-v2'
New-Item -ItemType Directory -Force -Path $archive | Out-Null
$explicit = Join-Path $archive 'conda-explicit.txt'
& $condaExe list --explicit --prefix $prefix | Set-Content -Path $explicit -Encoding ascii
if ($LASTEXITCODE -ne 0) { throw 'Could not save explicit Conda package manifest.' }
$drive = [System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($archive))
Write-Host "Runner: $env:RUNNER_NAME"
Write-Host "Physical VM: $env:COMPUTERNAME"
Write-Host "Repository checkout: $repoRoot"
Write-Host "Conda environment: $prefix"
Write-Host "Python executable: $python"
Write-Host "Persistent archive: $archive"
Write-Host ("Free disk bytes: " + $drive.AvailableFreeSpace)
