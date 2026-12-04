$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $project

Write-Host "=== HANDPROJECT: O'RNATISH VA TEST ===" -ForegroundColor Cyan
Write-Host "Papka: $project"

# Python 3.12 tavsiya qilinadi; bo'lmasa 3.11, keyin standart Python.
$launcherArgs = @()
$foundPython = $false
foreach ($version in @("3.12", "3.11")) {
    & py "-$version" --version *> $null
    if ($LASTEXITCODE -eq 0) {
        $launcherArgs = @("-$version")
        $foundPython = $true
        break
    }
}
if (-not $foundPython) {
    & py --version
    if ($LASTEXITCODE -ne 0) {
        throw "Python topilmadi. Python 3.12 ni o'rnating."
    }
}

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Host "Virtual muhit yaratilmoqda..." -ForegroundColor Yellow
    & py @launcherArgs -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Virtual muhit yaratilmadi." }
}

$python = Join-Path $project ".venv\Scripts\python.exe"
Write-Host "Kutubxonalar o'rnatilmoqda..." -ForegroundColor Yellow
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip yangilanmadi." }

& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Kutubxonalar o'rnatilmadi. Python 3.12 kerak bo'lishi mumkin." }

Write-Host "Kutubxonalar tekshirilmoqda..." -ForegroundColor Yellow
& $python -c "import cv2, mediapipe, numpy; print('OpenCV:', cv2.__version__); print('MediaPipe:', mediapipe.__version__); print('NumPy:', numpy.__version__)"
if ($LASTEXITCODE -ne 0) { throw "Kutubxona import testi xato berdi." }

Write-Host "=== 1-TEST: KAMERA ===" -ForegroundColor Green
& $python ".\camera_test.py"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Kamera testi o'tmadi. Asosiy dastur hozircha ishga tushirilmadi." -ForegroundColor Red
    Read-Host "Xabarni ko'rib bo'lgach Enter bosing"
    exit 1
}

Write-Host "=== 2-TEST: HAND PROJECTOR ===" -ForegroundColor Green
& $python ".\hand_projector.py"
$exitCode = $LASTEXITCODE
Write-Host "HandProject tugadi. Kod: $exitCode" -ForegroundColor Yellow
Read-Host "Natijani ko'rish uchun Enter bosing"
