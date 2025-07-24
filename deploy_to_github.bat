@echo off
REM 1. Клонуємо репозиторій, якщо ще не клонували
if not exist "X" (
    git clone https://github.com/gerberaa/X.git
)

REM 2. Копіюємо всі потрібні файли та папки у репозиторій
xcopy /E /I /Y "core" "X\core"
xcopy /E /I /Y "telegram_bot" "X\telegram_bot"
copy /Y "proxies.txt" "X\proxies.txt"
copy /Y "config.example.json" "X\config.example.json"

REM 3. Додаємо .gitignore (щоб не залити секрети)
echo profiles/*/session.json> X\.gitignore
echo profiles/*/browser_data/>> X\.gitignore
echo config.json>> X\.gitignore
echo proxies.txt>> X\.gitignore
echo *.pyc>> X\.gitignore
echo __pycache__/>> X\.gitignore

REM 4. Переходимо у репозиторій
cd X

REM 5. Додаємо, комітимо і пушимо всі зміни
git add .
git commit -m "Автоматично додано весь код Telegram-бота, core, профілі, таски, приклади конфігів"
git push

echo Всі файли додано у репозиторій!
pause