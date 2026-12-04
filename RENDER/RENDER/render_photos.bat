
@echo off
setlocal

set "BLENDER=C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
set "BLEND_FILE=%~dp0render.blend"
set "RENDER_PY=%~dp0render_photos.py"
set "SELECTION_FILE=%TEMP%\blender_fbx_selection.txt"

echo FBX dosyalarini sec...

powershell -NoProfile -STA -Command ^
 "Add-Type -AssemblyName System.Windows.Forms; $d=New-Object System.Windows.Forms.OpenFileDialog; $d.Filter='FBX Files (*.fbx)|*.fbx'; $d.Multiselect=$true; $d.Title='FBX modellerini sec'; if($d.ShowDialog() -eq 'OK'){[System.IO.File]::WriteAllLines('%SELECTION_FILE%', $d.FileNames, [System.Text.UTF8Encoding]::new($false))}"

if not exist "%SELECTION_FILE%" (
    echo Dosya secilmedi.
    pause
    exit /b 1
)

echo.
echo Blender baslatiliyor...

"%BLENDER%" -b "%BLEND_FILE%" --debug-cycles --python "%RENDER_PY%" -- "%SELECTION_FILE%"

del "%SELECTION_FILE%" 2>nul

echo.
echo Tum islemler tamamlandi.
pause
