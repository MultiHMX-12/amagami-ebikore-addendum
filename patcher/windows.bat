@echo off
cd /d "%~dp0"
for %%f in (SCENARIO.CPK AMAGAMI.IMG) do (
  if not exist "input\%%f" (
    echo Missing input\%%f: copy the v1.2.1 English patch files SCENARIO.CPK and AMAGAMI.IMG into the input folder.
    pause
    exit /b 1
  )
)
if not exist "repatch\PCSG00291" mkdir "repatch\PCSG00291"
for %%f in (SCENARIO.CPK AMAGAMI.IMG) do (
  bin\xdelta3_x86_64_win.exe -d -f -s "input\%%f" "bin\%%f.xdelta" "repatch\PCSG00291\%%f"
  if errorlevel 1 (
    echo FAILED: input\%%f is not the v1.2.1 English patch file.
    pause
    exit /b 1
  )
)
echo Complete. Copy the repatch folder to ux0: ^(Vita^) or the contents of repatch\PCSG00291 into the game folder ^(Vita3K^).
pause
