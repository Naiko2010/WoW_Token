@echo off
echo ===================================================
echo           WOW TOKEN BOT - INSTALADOR RAPIDO
echo ===================================================

echo.
echo 1️⃣ Creando virtual environment...
python -m venv .venv

echo.
echo 2️⃣ Activando virtual environment...
call .venv\Scripts\activate

echo.
echo 3️⃣ Instalando dependencias...
pip install discord.py aiohttp python-dotenv aiofiles

echo.
echo 4️⃣ Copiando archivo de configuración...
if not exist .env (
    copy .env.template .env
    echo ✅ Archivo .env creado desde plantilla
) else (
    echo ℹ️  Archivo .env ya existe
)

echo.
echo 5️⃣ Probando instalación...
python setup_test.py

echo.
echo ===================================================
echo                    ¡INSTALACIÓN COMPLETA!
echo ===================================================
echo.
echo 📝 PRÓXIMOS PASOS:
echo   1. Edita el archivo .env y configura tu DISCORD_TOKEN
echo   2. Ejecuta: python bot.py
echo   3. Invita el bot a tu servidor Discord
echo   4. Usa: /agregar_bot umbral:300000
echo.
echo 🔗 Guía completa en README.md
echo.
pause