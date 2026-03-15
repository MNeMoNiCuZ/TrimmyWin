@echo off
cd /d "%~dp0"

echo ============================================
echo  TrimmyWin - Compile to EXE
echo ============================================
echo.

if not exist "venv\Scripts\activate.bat" (
    echo ERROR: Virtual environment not found.
    echo Run venv_create.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

echo Installing/updating PyInstaller...
pip install pyinstaller>=6.0.0 >nul 2>&1

echo Generating application icon...
python -c "import sys, os; sys.path.insert(0, os.getcwd()); from src.tray_icon import generate_ico; generate_ico('src/TrimmyWin.ico'); print('Icon generated: src/TrimmyWin.ico')"
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Icon generation failed.
    pause
    exit /b 1
)

echo.
echo Compiling TrimmyWin...
echo.

python -m PyInstaller ^
    --onefile ^
    --windowed ^
    --name TrimmyWin ^
    --icon src/TrimmyWin.ico ^
    --clean ^
    --noconfirm ^
    app.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Compilation failed.
    pause
    exit /b 1
)

echo.
echo ============================================
echo  Build complete!
echo  EXE location: dist\TrimmyWin.exe
echo ============================================
echo.
pause
