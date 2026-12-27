@echo off
rem Paczka portable PLIKI (PyInstaller --onedir, bez admina)
cd /d %~dp0
python -m pip install pyinstaller -r requirements.txt
python -m PyInstaller --noconfirm --onedir --windowed --name PLIKI ^
  --add-data "ui;ui" ^
  --exclude-module numpy --exclude-module onnxruntime ^
  --exclude-module networkx --exclude-module pymupdf4llm ^
  --exclude-module pymupdf_layout --exclude-module tabulate ^
  run.py
echo Gotowe: dist\PLIKI\PLIKI.exe
echo Dane programu powstana w dist\PLIKI\PLIKI-dane\ (obok exe)
