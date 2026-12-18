# Install the trained detector with NVIDIA GPU support into .venv (Windows, PowerShell).
#   powershell -ExecutionPolicy Bypass -File vision\setup_gpu.ps1
# RTX 50xx (Blackwell, e.g. RTX 5060 Ti) needs a PyTorch build for CUDA 12.8 or newer:
#   cu130 build (PyTorch 2.14) needs NVIDIA driver >= 580, cu128 build (PyTorch 2.11) needs driver >= 570.
# ultralytics is installed WITHOUT its opencv-python dependency: the backend uses opencv-python-headless,
# and both packages ship the same `cv2` module, so installing both breaks it.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if (-not $smi) { throw "nvidia-smi not found: install the NVIDIA driver (570 or newer) first." }
$gpu, $driver = (& nvidia-smi --query-gpu=name,driver_version --format=csv,noheader | Select-Object -First 1).Split(",").Trim()
$major = [int]($driver.Split(".")[0])
Write-Host "GPU: $gpu, driver $driver"
if ($major -ge 580) { $cuda = "cu130" } elseif ($major -ge 570) { $cuda = "cu128" }
else { throw "Driver $driver is too old for $gpu. Update the NVIDIA driver to 570 or newer." }

$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "Creating .venv (Python 3.11) and installing the backend..."
    py -3.11 -m venv .venv
    & $py -m pip install -r backend\requirements-dev.txt
}

$torchCuda = & $py -c "import importlib.util as u; import sys; sys.exit(0) if u.find_spec('torch') is None else None; import torch; print(torch.version.cuda or '')" 2>$null
if (-not $torchCuda) {
    Write-Host "Installing PyTorch ($cuda build)..."
    & $py -m pip install --upgrade --force-reinstall torch torchvision --index-url "https://download.pytorch.org/whl/$cuda"
} else { Write-Host "PyTorch with CUDA $torchCuda already installed." }

Write-Host "Installing ultralytics (keeping opencv-python-headless)..."
& $py -m pip install ultralytics "lap>=0.5" --no-deps
& $py -m pip install matplotlib pillow pyyaml requests scipy psutil polars ultralytics-thop ultralytics-platform

Write-Host "Checking the GPU with the street model..."
& $py -c @"
import time, numpy as np, torch
from ultralytics import YOLO
assert torch.cuda.is_available(), 'PyTorch cannot see the GPU'
print('torch', torch.__version__, 'CUDA', torch.version.cuda, '->', torch.cuda.get_device_name(0))
model = YOLO('models/yolo12m_street_v5.pt')
frame = np.zeros((1080, 1920, 3), np.uint8)
for _ in range(3): model.predict(frame, imgsz=960, device=0, verbose=False)
t = time.perf_counter(); n = 20
for _ in range(n): model.predict(frame, imgsz=960, device=0, verbose=False)
print(f'{(time.perf_counter() - t) / n * 1000:.0f} ms per 1080p frame at 960 px')
"@
Write-Host "Done. Cameras use the GPU automatically (leave detector_options.device empty)."
