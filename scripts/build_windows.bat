@echo off
setlocal
cd /d "%~dp0\.."

echo === EngFisica Brasil - Build Windows (.exe) ===
python --version || goto :error

echo [1/4] Atualizando pip e instalando PyInstaller...
python -m pip install --upgrade pip pyinstaller || goto :error

echo [2/4] Executando testes automatizados...
python -m unittest discover -s tests -v || goto :error

echo [3/4] Gerando icone e compilando EngFisicaBrasil.exe...
python scripts\make_icon.py || goto :error
python -m PyInstaller --clean --noconfirm engfisica.spec || goto :error

echo [4/4] Validando executavel gerado...
dist\EngFisicaBrasil.exe --check || goto :error

echo.
echo SUCESSO! Executavel disponivel em: dist\EngFisicaBrasil.exe
pause
exit /b 0

:error
echo.
echo ERRO durante o build. Verifique as mensagens acima.
pause
exit /b 1
