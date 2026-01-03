@echo off
title Iniciando NutriAI 🚀
color 0A

echo ==========================================
echo          INICIANDO NUTRIAI
echo ==========================================
echo.

echo ✅ Iniciando Backend (Flask)...
cd backend
start cmd /k "python app.py"

timeout /t 5 > nul

echo ✅ Iniciando Frontend (React)...
cd ..
start cmd /k "npm start"

echo.
echo ==========================================
echo ✅ Sistema iniciado com sucesso!
echo Frontend: http://localhost:3000
echo Backend : http://localhost:5000
echo ==========================================
pause
