$ErrorActionPreference = "Continue"
$project = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $project

Write-Host "=== HANDPROJECT: O'RNATISH VA TEST ===" -ForegroundColor Cyan
Write-Host "Papka: $project"

# MediaPipe uchun Python 3.12 eng mos tanlov.
$pythonTag = $null
foreach ($version in @("3.12", "3.11")) {
    & py "-$version" --version 2>$null
    if ($LASTEXITCODE -eq 0) {
        $pythonTag = "-$version"
        break
    }
}

# Kerakli versiya bo'lmasa, Windows Package Manager orqali o'rnatishga urinadi.
if (-not $pythonTag) {
    Write-Host "Python 3.12 topilmadi. Winget orqali o'rnatish tekshirilmoqda..." -ForegroundColor Yellow
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $winget) {
        Write-Host "WINGET TOPILMADI. Microsoft Store yoki python.org saytidan Python 3.12 o'rnatish kerak." -ForegroundColor Red
        Read-Host "Enter bosing"
        exit 1
    }

    & winget install --id Python.Python.3.12 --exact --scope user --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Python 3.12 avtomatik o'rnatilmadi. Xato kodi: $LASTEXITCODE" -ForegroundColor Red
        Read-Host "Enter bosing"
        exit 1
    }

    # Python Launcher yangi o'rnatilgan versiyani ko'rishi uchun qayta tekshirish.
    $env:Path = [Environment]::GetEnvironmentVariable("Path","User") + ";" + [Environment]::GetEnvironmentVariable("Path","Machine")
    & py -3.12 --version 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Python o'rnatildi, lekin Launcher hali ko'rmayapti. PowerShell'ni yopib qayta oching va skriptni qayta ishga tushiring." -ForegroundColor Red
        Read-Host "Enter bosing"
        exit 1
    }
    $pythonTag = "-3.12"
}

Write-Host "Tanlangan Python: $pythonTag" -ForegroundColor Green

# Oldingi virtual muhit boshqa Python versiyasida bo'lsa, yangidan yaratiladi.
$venvPython = Join-Path $project ".venv\Scripts\python.exe"
$rebuild = $false
if (Test-Path $venvPython) {
    & $venvPython --version
    if ($LASTEXITCODE -ne 0) { $rebuild = $true }
} else {
    $rebuild = $true
}
if ($rebuild) {
    if (Test-Path ".\.venv") { Remove-Item ".\.venv" -Recurse -Force }
    Write-Host "Virtual muhit yaratilmoqda..." -ForegroundColor Yellow
    & py $pythonTag -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Virtual muhit yaratilmadi." -ForegroundColor Red
        Read-Host "Enter bosing"
        exit 1
    }
}

$python = Join-Path $project ".venv\Scripts\python.exe"
Write-Host "Kutubxonalar o'rnatilmoqda..." -ForegroundColor Yellow
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    Write-Host "pip yangilanmadi." -ForegroundColor Red
    Read-Host "Enter bosing"
    exit 1
}

& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "Kutubxonalar o'rnatilmadi." -ForegroundColor Red
    Read-Host "Enter bosing"
    exit 1
}

Write-Host "Kutubxonalar tekshirilmoqda..." -ForegroundColor Yellow
& $python -c "import cv2, mediapipe, numpy; print('OpenCV:', cv2.__version__); print('MediaPipe:', mediapipe.__version__); print('NumPy:', numpy.__version__)"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Kutubxona import testi xato berdi." -ForegroundColor Red
    Read-Host "Enter bosing"
    exit 1
}

Write-Host "=== 1-TEST: KAMERA ===" -ForegroundColor Green
& $python ".\camera_test.py"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Kamera testi o'tmadi. Asosiy dastur ishga tushirilmadi." -ForegroundColor Red
    Read-Host "Xabarni ko'rib bo'lgach Enter bosing"
    exit 1
}

Write-Host "=== 2-TEST: HAND PROJECTOR ===" -ForegroundColor Green
& $python ".\hand_projector.py"
$exitCode = $LASTEXITCODE
Write-Host "HandProject tugadi. Kod: $exitCode" -ForegroundColor Yellow
Read-Host "Natijani ko'rish uchun Enter bosing"
