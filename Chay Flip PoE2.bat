@echo off
chcp 65001 >nul
title Tong hop PoE
cd /d "%~dp0"
if not exist flip_poe2.py goto chuagiainen
if exist "python\python.exe" goto rieng
py -3 -c "import sys;sys.exit(sys.version_info<(3,9))" >nul 2>nul
if not errorlevel 1 goto dungpy
python -c "import sys;sys.exit(sys.version_info<(3,9))" >nul 2>nul
if not errorlevel 1 goto dungpython
echo.
echo  May nay chua co Python. Tool can no de chay.
echo  Tai ban gon khoang 11 MB tu python.org, chi de trong thu muc nay, khong cai vao may.
echo.
set "TL="
set /p "TL= Tai ngay? Go C roi Enter de tai: "
if /i not "%TL%"=="C" goto tucai
echo  Dang tai, cho chut...
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip' -OutFile 'python.zip'; Expand-Archive -Force 'python.zip' 'python_tam'; Remove-Item 'python.zip'; $s=Get-AuthenticodeSignature 'python_tam\python.exe'; if($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch 'Python Software Foundation'){Remove-Item -Recurse 'python_tam'; throw 'File tai ve khong dung chu ky'}; Rename-Item 'python_tam' 'python'"
if not exist "python\python.exe" goto taihong
:rieng
"python\python.exe" flip_poe2.py
goto het
:dungpy
py -3 flip_poe2.py
goto het
:dungpython
python flip_poe2.py
goto het
:chuagiainen
echo  Hay giai nen het file zip ra mot thu muc truoc, roi chay lai file nay o do.
goto het
:taihong
echo  Tai khong duoc. Xem lai mang roi chay lai, hoac tu cai theo cach duoi.
:tucai
echo  Tu cai: vao https://www.python.org/downloads/ tai Python,
echo  luc cai nho danh dau "Add python.exe to PATH", roi chay lai file nay.
:het
echo.
pause
