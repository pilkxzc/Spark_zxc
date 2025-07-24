import asyncio
import subprocess
from telegram_bot.bot import start_bot
from core.worker import TwitterWorker

# --- Додаємо автозапуск для Windows ---
import os
import sys

def add_to_startup():
    if sys.platform != "win32":
        return
    try:
        import pythoncom
        from win32com.client import Dispatch
        startup_dir = os.path.join(os.environ["APPDATA"], r"Microsoft\Windows\Start Menu\Programs\Startup")
        shortcut_path = os.path.join(startup_dir, "bot_kripto_legens.lnk")
        if os.path.exists(shortcut_path):
            return  # Вже є
        shell = Dispatch('WScript.Shell')
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.Targetpath = sys.executable
        # Запускати саме main.py
        script_path = os.path.abspath(__file__)
        shortcut.Arguments = f'"{script_path}"'
        shortcut.WorkingDirectory = os.path.dirname(script_path)
        shortcut.IconLocation = script_path
        shortcut.save()
    except Exception as e:
        print(f"[!] Не вдалося додати в автозапуск: {e}")

add_to_startup()
# --- Кінець автозапуску ---

async def main():
    # Запускаємо randomizer_bot як окремий процес
    randomizer_proc = subprocess.Popen([
        sys.executable, "telegram_bot/randomizer_bot.py"
    ])

    # Запускаємо основний бот
    worker = TwitterWorker()
    try:
        await start_bot(worker)
    except KeyboardInterrupt:
        print("Bot stopped")
    finally:
        # При завершенні основного бота — завершуємо randomizer
        randomizer_proc.terminate()
        randomizer_proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
