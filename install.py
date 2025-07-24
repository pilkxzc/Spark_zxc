#!/usr/bin/env python3
"""
Скрипт для встановлення та налаштування Twitter Farm Manager
"""

import subprocess
import sys
import os
import json

def run_command(command, description):
    """Виконати команду з виведенням статусу"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} завершено успішно")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Помилка при {description}: {e}")
        print(f"Вивід: {e.stderr}")
        return False

def check_python_version():
    """Перевірити версію Python"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Потрібен Python 3.8 або новіше")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True

def install_dependencies():
    """Встановити залежності"""
    if not run_command("pip install -r requirements.txt", "Встановлення Python залежностей"):
        return False
    
    if not run_command("playwright install", "Встановлення всіх Playwright браузерів"):
        return False
    
    # Додатково встановлюємо тільки Chromium для економії місця
    if not run_command("playwright install chromium", "Встановлення Chromium браузера"):
        return False
    
    return True

def create_directories():
    """Створити необхідні директорії"""
    directories = ["profiles", "tasks", "logs"]
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"📁 Створено директорію: {directory}")
        else:
            print(f"📁 Директорію вже існує: {directory}")

def check_config():
    """Перевірити конфігурацію"""
    if not os.path.exists("config.json"):
        print("❌ Файл config.json не знайдено")
        print("📝 Створіть config.json з наступним вмістом:")
        print("""
{
  "telegram_token": "YOUR_BOT_TOKEN",
  "owner_id": YOUR_TELEGRAM_ID,
  "max_threads": 5,
  "headless": true
}
        """)
        return False
    
    try:
        with open("config.json", "r") as f:
            config = json.load(f)
        
        required_fields = ["telegram_token", "owner_id"]
        for field in required_fields:
            if field not in config:
                print(f"❌ Відсутнє поле в config.json: {field}")
                return False
        
        print("✅ Конфігурація перевірена")
        return True
        
    except json.JSONDecodeError:
        print("❌ Помилка в форматі config.json")
        return False

def test_playwright():
    """Тестувати Playwright"""
    print("🧪 Тестування Playwright...")
    try:
        import asyncio
        from playwright.async_api import async_playwright
        
        async def test_browser():
            playwright = await async_playwright().start()
            browser = await playwright.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto("https://example.com")
            title = await page.title()
            await browser.close()
            await playwright.stop()
            return title == "Example Domain"
        
        result = asyncio.run(test_browser())
        if result:
            print("✅ Playwright працює правильно")
            return True
        else:
            print("❌ Помилка тестування Playwright")
            return False
            
    except Exception as e:
        print(f"❌ Помилка тестування Playwright: {e}")
        return False

def main():
    """Головна функція встановлення"""
    print("🚀 Встановлення Twitter Farm Manager")
    print("=" * 50)
    
    # Перевірка Python
    if not check_python_version():
        sys.exit(1)
    
    # Створення директорій
    create_directories()
    
    # Встановлення залежностей
    if not install_dependencies():
        print("❌ Помилка встановлення залежностей")
        sys.exit(1)
    
    # Тестування Playwright
    if not test_playwright():
        print("❌ Проблеми з Playwright")
        sys.exit(1)
    
    # Перевірка конфігурації
    if not check_config():
        print("❌ Проблеми з конфігурацією")
        sys.exit(1)
    
    print("\n🎉 Встановлення завершено успішно!")
    print("\n📋 Наступні кроки:")
    print("1. Налаштуйте config.json з вашим Telegram токеном")
    print("2. Додайте профілі через Telegram бота або вручну")
    print("3. Запустіть систему: python main.py")
    print("\n📖 Детальні інструкції дивіться в README.md")

if __name__ == "__main__":
    main() 