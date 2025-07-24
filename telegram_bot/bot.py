from aiogram import Bot, Dispatcher, types, F
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import Command
import logging
from playwright.async_api import async_playwright
import json
import os
import asyncio
from .utils import save_task, get_next_task_id, add_profile, get_profiles, get_admins, add_admin, remove_admin, get_randomizer_enabled_profiles, toggle_profile_randomizer, get_randomizer_stats, enable_all_profiles_randomizer, disable_all_profiles_randomizer, quick_add_accounts, parse_accounts_text, get_unused_proxies, test_auth_tokens, update_profile_status
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
import re
from telegram_bot.utils import parse_mass_api_accounts
from core.twitter_api import TwitterAPI

with open("config.json", "r") as f:
    config = json.load(f)

bot = Bot(token=config["telegram_token"])
dp = Dispatcher()

# Store worker instance
twitter_worker = None

OWNER_ID = config["owner_id"]

# State for auto login
class AutoLoginState(StatesGroup):
    waiting_for_confirm = State()
    processing = State()

def is_admin(user_id):
    return user_id == OWNER_ID or user_id in get_admins()

@dp.message(Command("auto_login"))
async def cmd_auto_login(message: types.Message, state: FSMContext):
    """Handle auto login command"""
    if not is_admin(message.from_user.id):
        return await message.answer("Access denied.")
    
    # Check if message contains JSON data
    if message.text and message.text.strip().startswith('{'):
        try:
            # Try to parse JSON from message
            credentials = json.loads(message.text.split(' ', 1)[1])
            if not isinstance(credentials, dict):
                return await message.answer("❌ Невірний формат JSON. Очікується об'єкт з парами логін:пароль.")
        except json.JSONDecodeError:
            return await message.answer("❌ Помилка розбору JSON. Перевірте правильність формату.")
    else:
        # Load from file if no JSON in message
        try:
            with open('updated_credentials.json', 'r', encoding='utf-8') as f:
                credentials = json.load(f)
        except FileNotFoundError:
            return await message.answer("❌ Файл з обліковими даними не знайдено. Введіть JSON з обліковими данами або створіть файл.")
        except json.JSONDecodeError:
            return await message.answer("❌ Помилка читання файлу з обліковими даними. Перевірте правильність формату JSON.")
    
    if not credentials:
        return await message.answer("❌ Немає облікових даних для авторизації.")
    
    # Show confirmation
    await state.set_state(AutoLoginState.waiting_for_confirm)
    await state.update_data(credentials=credentials)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Так, розпочати", callback_data="auto_login_confirm")],
        [InlineKeyboardButton(text="❌ Скасувати", callback_data="auto_login_cancel")]
    ])
    
    await message.answer(
        f"🔐 <b>Автоматична авторизація</b>\n\n"
        f"Знайдено {len(credentials)} акаунтів для авторизації.\n"
        "Продовжити?\n\n"
        "<i>Увага: Це може зайняти деякий час. Під час роботи бота не виконуйте інші дії.</i>",
        reply_markup=keyboard,
        parse_mode='HTML'
    )
    
    # Save credentials to file for future use
    try:
        with open('updated_credentials.json', 'w', encoding='utf-8') as f:
            json.dump(credentials, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logging.error(f"Failed to save credentials to file: {str(e)}")

@dp.callback_query(lambda c: c.data == 'auto_login_confirm')
async def auto_login_confirm_callback(callback: types.CallbackQuery, state: FSMContext):
    """Handle confirm button for auto login"""
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.", show_alert=True)
    
    data = await state.get_data()
    credentials = data.get('credentials', {})
    
    if not credentials:
        await callback.message.edit_text("❌ Помилка: Немає даних для авторизації.")
        await state.clear()
        return
    
    # Ensure credentials is a dictionary
    if not isinstance(credentials, dict):
        await callback.message.edit_text("❌ Помилка: Невірний формат даних для авторизації.")
        await state.clear()
        return
    
    await callback.message.edit_text("🔄 <b>Початок процесу авторизації...</b>\n\nБудь ласка, зачекайте.", parse_mode='HTML')
    await state.set_state(AutoLoginState.processing)
    
    # Process logins
    success_count = 0
    failed_count = 0
    processed = 0
    total = len(credentials)
    
    # Initialize Playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        
        for username, password in credentials.items():
            if not username or not password:
                logging.warning(f"Skipping invalid credentials entry: {username}")
                failed_count += 1
                continue
                
            processed += 1
            context = None
            
            try:
                # Update status message
                status_msg = (
                    f"🔄 <b>Авторизація {processed}/{total}</b>\n"
                    f"👤 Аккаунт: <code>{username}</code>\n"
                    f"✅ Успішно: {success_count} | ❌ Помилок: {failed_count}\n"
                    "\n<i>Триває процес авторизації...</i>"
                )
                await callback.message.edit_text(status_msg, parse_mode='HTML')
                
                # Create a new context for each login
                context = await browser.new_context(
                    viewport={'width': 1366, 'height': 768},
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
                )
                await context.grant_permissions(['notifications'])
                
                page = await context.new_page()
                await page.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                """)
                
                # Navigate to Twitter login
                await page.goto('https://x.com/i/flow/login', timeout=60000)
                
                # Accept cookies if the banner appears
                try:
                    accept_button = await page.wait_for_selector(
                        'div[role="button"]:has-text("Accept")', 
                        timeout=5000
                    )
                    if accept_button:
                        await accept_button.click()
                        await asyncio.sleep(1)  # Wait for the banner to disappear
                except:
                    pass  # No cookie banner found, continue
                
                # Fill username
                username_field = await page.wait_for_selector('input[autocomplete="username"]', timeout=10000)
                await username_field.fill(username)
                
                # Click Next or press Enter
                try:
                    next_button = await page.wait_for_selector('div[role="button"]:has-text("Next")', timeout=5000)
                    await next_button.click()
                except:
                    await page.keyboard.press('Enter')
                
                # Handle unusual login activity
                try:
                    unusual_activity = await page.wait_for_selector(
                        'text=Check your phone',
                        timeout=5000,
                        state='attached'
                    )
                    if unusual_activity:
                        raise Exception("Unusual login activity detected")
                except:
                    pass
                
                # Fill password
                password_field = await page.wait_for_selector('input[autocomplete="current-password"]', timeout=10000)
                await password_field.fill(password)
                
                # Click login - try multiple ways to find and click the button
                login_success = False
                login_attempts = [
                    ('div[role="button"]:has-text("Log in")', 'click'),
                    ('button[type="submit"]', 'click'),
                    ('div[role="button"]', 'click'),
                    ('input[autocomplete="current-password"]', 'Enter')
                ]
                
                for selector, action in login_attempts:
                    try:
                        element = await page.wait_for_selector(selector, timeout=2000, state='visible')
                        if action == 'click':
                            await element.click()
                        else:  # Enter key
                            await element.press('Enter')
                        login_success = True
                        break
                    except:
                        continue
                
                if not login_success:
                    raise Exception("Could not find or click login button")
                
                # Wait for login to complete
                try:
                    # Check for successful login by looking for home timeline or error messages
                    await asyncio.sleep(3)  # Wait for any redirects
                    
                    # Check for error messages
                    error_elements = await page.query_selector_all('div[role="alert"]')
                    if error_elements:
                        error_text = await page.evaluate('(elements) => elements.map(el => el.innerText).join("\n")', error_elements)
                        raise Exception(f"Login error: {error_text[:200]}")
                    
                    # Check for successful login indicators
                    home_indicator = await page.query_selector('a[href="/home"]')
                    if not home_indicator:
                        # Take screenshot for debugging
                        os.makedirs('debug_screenshots', exist_ok=True)
                        await page.screenshot(path=f'debug_screenshots/login_failed_{username}.png')
                        raise Exception("Login verification failed - could not find home timeline")
                    
                    success_count += 1
                    
                    # Save cookies for future use
                    cookies = await context.cookies()
                    os.makedirs('cookies', exist_ok=True)
                    with open(f'cookies/{username}.json', 'w', encoding='utf-8') as f:
                        json.dump(cookies, f, indent=2, ensure_ascii=False)
                    
                    # Update profile status to enabled
                    update_profile_status(username, True)
                    
                except Exception as e:
                    raise Exception(f"Login verification failed: {str(e)}")
                    
            except Exception as e:
                failed_count += 1
                error_msg = str(e)
                logging.error(f"Error processing {username}: {error_msg}")
                
                # Save error screenshot
                try:
                    os.makedirs('error_screenshots', exist_ok=True)
                    await page.screenshot(path=f'error_screenshots/error_{username}.png')
                except:
                    pass
                
                # Update profile status to disabled on failure
                update_profile_status(username, False)
                
                # Update status message with error
                status_msg = (
                    f"❌ <b>Помилка при авторизації</b>\n"
                    f"👤 Аккаунт: <code>{username}</code>\n"
                    f"📛 Помилка: {error_msg[:100]}...\n\n"
                    f"✅ Успішно: {success_count} | ❌ Помилок: {failed_count}\n"
                    "\n<i>Продовжуємо з наступним акаунтом...</i>"
                )
                await callback.message.edit_text(status_msg, parse_mode='HTML')
                
            finally:
                # Close the context
                if context:
                    await context.close()
            
            # Small delay between accounts
            await asyncio.sleep(2)
        
        # Close the browser
        await browser.close()
    
    # Final status message
    success_rate = (success_count / total * 100) if total > 0 else 0
    
    # Prepare detailed status message
    status_msg = (
        f"✅ <b>Авторизацію завершено</b>\n\n"
        f"📊 <b>Підсумок:</b>\n"
        f"• Усього акаунтів: <b>{total}</b>\n"
        f"• Успішно: <b>{success_count}</b>\n"
        f"• Не вдалося: <b>{failed_count}</b>\n"
        f"• Успішність: <b>{success_rate:.1f}%</b>\n\n"
    )
    
    if failed_count > 0:
        status_msg += (
            "❌ <b>Увага!</b> Деякі акаунти не вдалося авторизувати. "
            "Перевірте логи або спробуйте авторизувати їх окремо.\n"
            "<i>Для перегляду помилок перевірте папку error_screenshots</i>"
        )
    
    # Add menu buttons
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Меню", callback_data="main_menu")],
        [InlineKeyboardButton(text="🔄 Спробувати ще раз", callback_data="auto_login_confirm")]
    ])
    
    await callback.message.answer(
        status_msg,
        reply_markup=keyboard,
        parse_mode='HTML'
    )
    
    # Clear the state
    await state.clear()
    result_msg = (
        f"✅ <b>Авторизацію завершено!</b>\n\n"
        f"📊 <b>Підсумок:</b>\n"
        f"• Успішно: {success_count}\n"
        f"• Помилок: {failed_count}\n"
        f"• Всього: {total}\n\n"
        f"<i>Детальніше у файлі логів.</i>"
    )
    
    await callback.message.edit_text(result_msg, parse_mode='HTML')
    await state.clear()

@dp.callback_query(lambda c: c.data == 'auto_login_cancel')
async def auto_login_cancel_callback(callback: types.CallbackQuery, state: FSMContext):
    """Handle cancel button for auto login"""
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.", show_alert=True)
    
    await callback.message.edit_text("❌ Авторизацію скасовано.")
    await state.clear()

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    help_text = """📋 **Список команд та кнопок бота:**

**Основні команди:**
• `/start` — Головне меню
• `/help` — Цей список команд
• `/addadmin <user_id>` — Додати адміністратора
• `/removeadmin <user_id>` — Видалити адміністратора
• `/admins` — Список адміністраторів
• `/auto_login` — Автоматична авторизація акаунтів

**Кнопки головного меню:**

📋 **Управління завданнями:**
• Tasks — Переглянути завдання
• Add Task — Додати завдання
• Run — Запустити виконання
• Stop — Зупинити виконання

👥 **Управління профілями:**
• Profiles — Переглянути профілі
• Add Profile — Додати профіль
• Увімкнути/Вимкнути всі — Масове управління
• Відкрити браузери — Для авторизації

🌐 **Проксі та авторизація:**
• Призначити проксі — Автоматично з proxies.txt
• Перевірити авторизацію — Статус всіх профілів
• Тест проксі — Перевірка працездатності
• Статистика проксі — Детальна статистика

🎲 **Рандомізатор:**
• Управління рандомізатором — Налаштування профілів
• Статистика рандомізатора — Статистика

📊 **Системні дії:**
• Stats — Загальна статистика
• Створити профілі — Масове створення

🌐 **GitHub репозиторій:**
https://github.com/gerberaa/X/blob/main/README.md"""
    
    await message.reply(help_text, parse_mode="Markdown")

@dp.message(lambda m: m.text and m.text.strip() == "🤖 Автовхід")
async def menu_auto_login(message: types.Message, state: FSMContext):
    """Handle auto login from menu button"""
    await cmd_auto_login(message, state)

@dp.message(lambda m: m.text and ("допомога" in m.text.lower() or "help" in m.text.lower()))
async def menu_help(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    # Використовуємо той самий текст, що і для команди /help
    help_text = """📋 **Список команд та кнопок бота:**

**Основні команди:**
• `/start` — Головне меню
• `/help` — Цей список команд
• `/addadmin <user_id>` — Додати адміністратора
• `/removeadmin <user_id>` — Видалити адміністратора
• `/admins` — Список адміністраторів

**Кнопки головного меню:**

📋 **Управління завданнями:**
• Tasks — Переглянути завдання
• Add Task — Додати завдання
• Run — Запустити виконання
• Stop — Зупинити виконання

👥 **Управління профілями:**
• Profiles — Переглянути профілі
• Add Profile — Додати профіль
• Увімкнути/Вимкнути всі — Масове управління
• Відкрити браузери — Для авторизації

🌐 **Проксі та авторизація:**
• Призначити проксі — Автоматично з proxies.txt
• Перевірити авторизацію — Статус всіх профілів
• Тест проксі — Перевірка працездатності
• Статистика проксі — Детальна статистика

🎲 **Рандомізатор:**
• Управління рандомізатором — Налаштування профілів
• Статистика рандомізатора — Статистика

📊 **Системні дії:**
• Stats — Загальна статистика
• Створити профілі — Масове створення

🌐 **GitHub репозиторій:**
https://github.com/gerberaa/X/blob/main/README.md"""
    await message.reply(help_text, parse_mode="Markdown")

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    # Читаємо поточний стан headless
    with open("config.json", "r") as f:
        config = json.load(f)
    headless = config.get("headless", True)
    headless_text = "🟢 Видимість браузера: ON" if not headless else "🔴 Видимість браузера: OFF"

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            # === УПРАВЛІННЯ ТАСКАМИ ===
            [KeyboardButton(text="📋 Tasks"), KeyboardButton(text="➕ Add Task")],
            [KeyboardButton(text="🚀 Run"), KeyboardButton(text="⏹ Stop")],
            
            # === УПРАВЛІННЯ ПРОФІЛЯМИ ===
            [KeyboardButton(text="👥 Profiles"), KeyboardButton(text="➕ Add Profile")],
            [KeyboardButton(text="⚡ Швидке додавання"), KeyboardButton(text="🧪 Тест токенів")],
            [KeyboardButton(text="✅ Увімкнути всі"), KeyboardButton(text="❌ Вимкнути всі")],
            [KeyboardButton(text="🖥 Відкрити всі браузери"), KeyboardButton(text="🖥 Відкрити конкретні")],
            
            # === СИСТЕМНІ ДІЇ ===
            [KeyboardButton(text="📊 Stats"), KeyboardButton(text="🔄 Створити профілі")],
            [KeyboardButton(text=headless_text)],
            
            # === ПРОКСІ ТА АВТОРИЗАЦІЯ ===
            [KeyboardButton(text="🌐 Призначити проксі"), KeyboardButton(text="🔐 Перевірити авторизацію")],
            [KeyboardButton(text="🧪 Тест проксі"), KeyboardButton(text="📊 Статистика проксі")],
            
            # === РАНДОМІЗАТОР ===
            [KeyboardButton(text="🎲 Управління рандомізатором"), KeyboardButton(text="📊 Статистика рандомізатора")],
            
            # === РОЗШИРЕННЯ ===
            [KeyboardButton(text="🔧 Додати X Token Login"), KeyboardButton(text="📦 Управління розширеннями")],
            
            # === ДОПОМОГА ===
            [KeyboardButton(text="ℹ️ Допомога")],
            [KeyboardButton(text="🔑 Авторизація X (логін/пароль)")],
            [KeyboardButton(text="⚡ Масовий логін (логін/пароль)")],
            [KeyboardButton(text="🔐 Авторизація X (API токени)")],
            [KeyboardButton(text="🤖 Автовхід")],
        ],
        resize_keyboard=True
    )
    
    await message.reply("Welcome to Twitter Farm Manager!", reply_markup=keyboard)

# Обробник для перемикання видимості браузера
@dp.message(lambda m: m.text and ("Видимість браузера" in m.text))
async def toggle_headless(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    with open("config.json", "r") as f:
        config = json.load(f)
    config["headless"] = not config.get("headless", True)
    with open("config.json", "w") as f:
        json.dump(config, f, indent=2)
    state = "OFF" if config["headless"] else "ON"
    await message.reply(f"Видимість браузера тепер: {state}\n(Зміна застосовується до нових запусків браузера)")
    # Оновити меню
    await cmd_start(message)

@dp.message(F.text.contains("Tasks"))
async def cmd_tasks(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    with open("tasks/tasks.json", "r", encoding="utf-8") as f:
        tasks = json.load(f)
    
    if not tasks["tasks"]:
        return await message.reply("No tasks found.")
    
    response = "📋 Current tasks:\n\n"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    # --- Кнопки для кожного таска ---
    for task in tasks["tasks"]:
        status_emoji = {
            "pending": "⏳",
            "completed": "✅",
            "failed": "❌",
            "stopped": "⏹"
        }.get(task["status"], "❓")
        
        response += f"{status_emoji} ID: {task['task_id']}\n"
        response += f"Type: {task['type']}\n"
        response += f"Target: {task['target_url']}\n"
        response += f"Status: {task['status']}\n\n"
        # Кнопки для таска: деталі + видалити
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(text=f"ℹ️ Деталі", callback_data=f"task_info_{task['task_id']}"),
            InlineKeyboardButton(text=f"🗑 Видалити", callback_data=f"delete_task_{task['task_id']}")
        ])
    # --- Роздільник ---
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="────────────", callback_data="noop")
    ])
    # --- Масові дії ---
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🧹 Очистити всі таски", callback_data="clear_all_tasks"),
        InlineKeyboardButton(text="🔄 Оновити", callback_data="refresh_tasks")
    ])
    await message.reply(response, reply_markup=keyboard)

@dp.callback_query(F.data == "noop")
async def noop_callback(callback: types.CallbackQuery):
    await callback.answer("", show_alert=False)

@dp.callback_query(F.data == "refresh_tasks")
async def refresh_tasks_callback(callback: types.CallbackQuery):
    # Просто повторно викликаємо cmd_tasks
    await cmd_tasks(callback.message)

PROFILE_PAGE_SIZE = 10

def get_profile_page(profiles, page):
    start = page * PROFILE_PAGE_SIZE
    end = start + PROFILE_PAGE_SIZE
    return profiles[start:end]

def build_profiles_keyboard(profiles, page, total_pages, action_prefix):
    keyboard_rows = []
    for profile in profiles:
        keyboard_rows.append([
            InlineKeyboardButton(text=profile['name'], callback_data=f"{action_prefix}{profile['name']}"),
            InlineKeyboardButton(text="⚙️ Керувати", callback_data=f"profile_manage_{profile['name']}")
        ])
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"profiles_page_{page-1}_{action_prefix}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"profiles_page_{page+1}_{action_prefix}"))
    if nav_row:
        keyboard_rows.append(nav_row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard_rows)

# --- Меню Profiles з пагінацією ---
@dp.message(F.text.contains("Profiles"))
async def cmd_profiles(message: types.Message, page: int = 0):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    profiles = get_profiles()
    if not profiles:
        return await message.reply("No profiles found.")
    total_pages = (len(profiles) + PROFILE_PAGE_SIZE - 1) // PROFILE_PAGE_SIZE
    page_profiles = get_profile_page(profiles, page)
    keyboard = build_profiles_keyboard(page_profiles, page, total_pages, "profile_info_")
    await message.reply(f"👥 Profiles (сторінка {page+1}/{total_pages}):", reply_markup=keyboard)

@dp.callback_query(lambda c: c.data.startswith("profiles_page_"))
async def profiles_page_nav(callback: types.CallbackQuery):
    m = re.match(r"profiles_page_(\d+)_(\w+_)", callback.data)
    if not m:
        return await callback.answer("Invalid page.")
    page = int(m.group(1))
    action_prefix = m.group(2)
    profiles = get_profiles()
    total_pages = (len(profiles) + PROFILE_PAGE_SIZE - 1) // PROFILE_PAGE_SIZE
    page_profiles = get_profile_page(profiles, page)
    keyboard = build_profiles_keyboard(page_profiles, page, total_pages, action_prefix)
    await callback.message.edit_text(f"👥 Profiles (сторінка {page+1}/{total_pages}):", reply_markup=keyboard)
    await callback.answer()

# --- Відкрити конкретний браузер з пагінацією ---
@dp.message(F.text.contains("Відкрити конкретні"))
async def menu_open_specific_browsers(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    profiles = get_profiles()
    if not profiles:
        return await message.reply("No profiles found.")
    total_pages = (len(profiles) + PROFILE_PAGE_SIZE - 1) // PROFILE_PAGE_SIZE
    page = 0
    page_profiles = get_profile_page(profiles, page)
    keyboard = build_profiles_keyboard(page_profiles, page, total_pages, "open_profile_")
    await message.reply(f"Оберіть профіль для відкриття браузера (сторінка {page+1}/{total_pages}):", reply_markup=keyboard)

# --- Обробник відкриття профілю через inline-кнопку ---
@dp.callback_query(lambda c: c.data.startswith("open_profile_"))
async def open_specific_profile(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    profile_name = callback.data.replace("open_profile_", "")
    await callback.answer(f"Відкриваю браузер для профілю {profile_name}...")
    try:
        from core.twitter_api import TwitterAPI
        api = TwitterAPI(f"profiles/{profile_name}")
        await api.open_browser_for_login()
        await callback.message.reply(f"✅ Браузер для профілю {profile_name} відкрито!")
    except Exception as e:
        await callback.message.reply(f"❌ Помилка відкриття браузера для {profile_name}: {str(e)}")
    # Повертаємо користувача на ту ж сторінку вибору профілю
    profiles = get_profiles()
    idx = [i for i, p in enumerate(profiles) if p['name'] == profile_name]
    page = idx[0] // PROFILE_PAGE_SIZE if idx else 0
    total_pages = (len(profiles) + PROFILE_PAGE_SIZE - 1) // PROFILE_PAGE_SIZE
    page_profiles = get_profile_page(profiles, page)
    keyboard = build_profiles_keyboard(page_profiles, page, total_pages, "open_profile_")
    await callback.message.reply(f"Оберіть профіль для відкриття браузера (сторінка {page+1}/{total_pages}):", reply_markup=keyboard)

@dp.message(F.text.contains("Add Task"))
async def cmd_add_task(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❤️ Like", callback_data="add_like")],
        [InlineKeyboardButton(text="👥 Follow", callback_data="add_follow")],
        [InlineKeyboardButton(text="👁️ Visit", callback_data="add_visit")],
        [InlineKeyboardButton(text="💬 Comment", callback_data="add_comment")],
        [InlineKeyboardButton(text="🔄 Retweet", callback_data="add_retweet")]
    ])
    
    await message.reply("Select task type:", reply_markup=keyboard)

@dp.message(F.text.contains("Add Profile"))
async def cmd_add_profile(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await message.reply("To add a profile, send the following information in this format:\n\n"
                       "Username: @username\n"
                       "Proxy: http://user:pass@ip:port\n"
                       "User-Agent: Mozilla/5.0...\n\n"
                       "Or just send 'skip' to use defaults.")

@dp.message(F.text.startswith("Username:"))
async def process_profile_info(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    
    # Store profile info for processing
    dp.profile_info = message.text
    await message.reply("Profile info received. Creating profile...")
    
    # Parse profile info and create profile
    lines = message.text.split('\n')
    profile_data = {}
    
    for line in lines:
        if ':' in line:
            key, value = line.split(':', 1)
            profile_data[key.strip().lower()] = value.strip()
    
    username = profile_data.get('username', '@default_user')
    proxy = profile_data.get('proxy', 'http://user:pass@ip:port')
    user_agent = profile_data.get('user-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    if add_profile(username, proxy, user_agent):
        await message.reply(f"✅ Profile created successfully!\nUsername: {username}")
    else:
        await message.reply("❌ Failed to create profile!")

@dp.callback_query(F.data.startswith("add_"))
async def process_task_type(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    task_type = callback.data.replace("add_", "")
    dp.task_type = task_type
    await callback.message.reply("Введіть посилання (URL) для завдання:")

@dp.callback_query(F.data.startswith("profile_info_"))
async def profile_info_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    profile_name = callback.data.replace("profile_info_", "")
    profiles = get_profiles()
    profile = next((p for p in profiles if p["name"] == profile_name), None)
    if not profile:
        return await callback.answer("Профіль не знайдено!", show_alert=True)
    
    status = "✅ Active" if profile["active"] else "❌ Inactive"
    from .utils import get_profile_browser_data_size
    browser_data_size = get_profile_browser_data_size(profile["name"])
    if browser_data_size > 0:
        size_mb = browser_data_size / (1024 * 1024)
        browser_status = f"🖥 Browser data: {size_mb:.1f}MB"
    else:
        browser_status = "🖥 No browser data"
    randomizer_status = "🎲 Увімкнено" if profile.get("randomizer_enabled", True) else "🎲 Вимкнено"
    
    info = f"📁 {profile['name']}\n"
    info += f"Username: {profile['username']}\n"
    info += f"Status: {status}\n"
    info += f"{browser_status}\n"
    info += f"{randomizer_status}\n\n"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🖥 Відкрити браузер", callback_data=f"open_profile_{profile['name']}")],
        [InlineKeyboardButton(text="❌ Вимкнути", callback_data=f"toggle_profile_{profile['name']}")],
        [InlineKeyboardButton(text="🗑 Видалити", callback_data=f"delete_profile_{profile['name']}")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=f"profiles_page_0_profile_info_")]
    ])
    await callback.answer(info, show_alert=True)
    await callback.message.edit_reply_markup(reply_markup=keyboard)

@dp.callback_query(F.data.startswith("toggle_profile_"))
async def toggle_profile_status_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    profile_name = callback.data.replace("toggle_profile_", "")
    
    try:
        from .utils import toggle_profile_status
        success = toggle_profile_status(profile_name)
        
        if success:
            # Отримуємо оновлений статус профілю
            profiles = get_profiles()
            profile = next((p for p in profiles if p["name"] == profile_name), None)
            
            if profile:
                new_status = "✅ активний" if profile["active"] else "❌ неактивний"
                await callback.answer(f"Профіль {profile_name} тепер {new_status}")
                
                # Оновлюємо повідомлення з новим статусом
                await callback.message.edit_reply_markup(
                    reply_markup=await get_profiles_keyboard()
                )
            else:
                await callback.answer("✅ Статус профілю змінено")
        else:
            await callback.answer("❌ Помилка зміни статусу профілю")
            
    except Exception as e:
        await callback.answer(f"❌ Помилка: {str(e)}")

async def get_profiles_keyboard():
    """Створює оновлену клавіатуру для профілів"""
    profiles = get_profiles()
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    for profile in profiles:
        row = []
        
        # Кнопка для відкриття браузера
        row.append(InlineKeyboardButton(
            text=f"🖥 {profile['name']}", 
            callback_data=f"open_profile_{profile['name']}"
        ))
        
        # Кнопка для зміни статусу
        if profile["active"]:
            row.append(InlineKeyboardButton(
                text="❌ Вимкнути", 
                callback_data=f"toggle_profile_{profile['name']}"
            ))
        else:
            row.append(InlineKeyboardButton(
                text="✅ Увімкнути", 
                callback_data=f"toggle_profile_{profile['name']}"
            ))
        
        keyboard.inline_keyboard.append(row)
        
        # Додаємо кнопку видалення на окремому рядку
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"🗑 Видалити {profile['name']}", 
                callback_data=f"delete_profile_{profile['name']}"
            )
        ])
    
    return keyboard

@dp.callback_query(F.data.startswith("delete_profile_"))
async def delete_profile_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    profile_name = callback.data.replace("delete_profile_", "")
    
    try:
        from .utils import delete_profile
        success = delete_profile(profile_name)
        
        if success:
            await callback.answer(f"✅ Профіль {profile_name} видалено")
            
            # Оновлюємо повідомлення з новим списком профілів
            profiles = get_profiles()
            if not profiles:
                await callback.message.edit_text("👥 Немає профілів")
                return
            
            response = "👥 Profiles:\n\n"
            for profile in profiles:
                status = "✅ Active" if profile["active"] else "❌ Inactive"
                
                from .utils import get_profile_browser_data_size
                browser_data_size = get_profile_browser_data_size(profile["name"])
                
                if browser_data_size > 0:
                    size_mb = browser_data_size / (1024 * 1024)
                    browser_status = f"🖥 Browser data: {size_mb:.1f}MB"
                else:
                    browser_status = "🖥 No browser data"
                
                response += f"📁 {profile['name']}\n"
                response += f"Username: {profile['username']}\n"
                response += f"Status: {status}\n"
                response += f"{browser_status}\n\n"
            
            await callback.message.edit_text(response, reply_markup=await get_profiles_keyboard())
        else:
            await callback.answer("❌ Помилка видалення профілю")
            
    except Exception as e:
        await callback.answer(f"❌ Помилка: {str(e)}")

@dp.message(F.text.startswith("http"))
async def process_task_url(message: types.Message):
    if not hasattr(dp, 'task_type'):
        return
        
    # Create the task with basic info
    task = {
        "task_id": get_next_task_id(),
        "type": dp.task_type,
        "target_url": message.text,
        "status": "pending"
    }
    
    # For comment tasks, ask for comment text first
    if dp.task_type == "comment":
        await message.reply("✅ URL отримано! Тепер відправте текст коментаря (або кілька коментарів, розділених новим рядком):")
        dp.pending_task = task
        return
        
    # For other task types, ask for count
    dp.pending_task = task
    action_word = {
        "like": "лайків",
        "follow": "фоловів",
        "retweet": "ретвітів",
        "visit": "переглядів",
        "comment": "коментарів"
    }.get(dp.task_type, "дій")
    
    # Get all profiles and filter active ones
    all_profiles = get_profiles()
    active_profiles = [p for p in all_profiles if p.get('active', True)]
    
    if active_profiles:
        await message.reply(
            f"🔢 Вкажіть кількість {action_word} (доступно {len(active_profiles)} активних акаунтів).\n"
            f"Наприклад: 5\n\n"
            f"ℹ️ Якщо вкажете більше, ніж є акаунтів, вони будуть використані по колу."
        )
    else:
        await message.reply("❌ Немає активних профілів для виконання завдання")
        delattr(dp, 'pending_task')
        return
        
    delattr(dp, 'task_type')

@dp.message(lambda message: hasattr(dp, 'pending_task') and dp.pending_task and dp.pending_task.get('type') != 'comment' and 'count' not in dp.pending_task)
async def process_task_count(message: types.Message):
    if not message.text.isdigit() or int(message.text) < 1:
        await message.reply("❌ Будь ласка, введіть коректне число (1 або більше)")
        return
        
    count = int(message.text)
    task_type = dp.pending_task["type"]
    dp.pending_task["count"] = count
    
    # Get all profiles and filter active ones
    all_profiles = get_profiles()
    active_profiles = [p for p in all_profiles if p.get('active', True)]
    profiles_count = len(active_profiles) if active_profiles else 0
    
    # For view tasks, we can have more actions than profiles (accounts will be reused)
    if task_type != 'visit' and profiles_count < count:
        await message.reply(
            f"⚠️ У вас тільки {profiles_count} активних акаунтів, але запитано {count}. "
            f"Буде використано тільки {profiles_count} акаунтів.\n\n"
            f"Якщо потрібно більше дій, додайте більше акаунтів або активуйте існуючі."
        )
        count = min(count, profiles_count)
    
    dp.pending_task["count"] = count
    
    if save_task(dp.pending_task):
        action_word = {
            "like": "лайків",
            "follow": "підписок",
            "retweet": "ретвітів",
            "visit": "переглядів",
            "comment": "коментарів"
        }.get(task_type, "дій")
        
        await message.reply(
            f"✅ Завдання успішно додано!\n"
            f"📝 ID: {dp.pending_task['task_id']}\n"
            f"🔧 Тип: {task_type}\n"
            f"🔢 Кількість {action_word}: {count}"
        )
    else:
        await message.reply("❌ Помилка при збереженні завдання!")
    
    delattr(dp, 'pending_task')

@dp.message(lambda message: hasattr(dp, 'pending_task') and dp.pending_task and dp.pending_task.get('type') == 'comment' and not hasattr(dp, 'pending_comment_text'))
async def process_comment_text(message: types.Message):
    if not hasattr(dp, 'pending_task'):
        return
    # Зберігаємо текст коментаря
    dp.pending_comment_text = message.text.strip()
    if not dp.pending_comment_text:
        await message.reply("❌ No valid comment provided!")
        delattr(dp, 'pending_task')
        return
    await message.reply("Вкажіть скільки акаунтів має залишити цей коментар (наприклад: 3)")

@dp.message(lambda message: hasattr(dp, 'pending_task') and dp.pending_task and dp.pending_task.get('type') == 'comment' and hasattr(dp, 'pending_comment_text'))
async def process_comment_count(message: types.Message):
    if not message.text.isdigit() or int(message.text) < 1:
        await message.reply("❌ Будь ласка, введіть коректне число (1 або більше)")
        return
        
    count = int(message.text)
    dp.pending_task["comment_text"] = dp.pending_comment_text
    dp.pending_task["comment_count"] = count
    
    # Get all profiles and filter active ones
    all_profiles = get_profiles()
    active_profiles = [p for p in all_profiles if p.get('active', True)]
    profiles_count = len(active_profiles) if active_profiles else 0
    
    # For comments, we can have more comments than profiles (accounts will be reused)
    if profiles_count < count:
        await message.reply(
            f"ℹ️ У вас тільки {profiles_count} активних акаунтів, але запитано {count} коментарів. "
            f"Акаунти будуть використані по колу."
        )
    
    if save_task(dp.pending_task):
        await message.reply(
            f"✅ Завдання на коментування успішно додано!\n\n"
            f"📝 ID: {dp.pending_task['task_id']}\n"
            f"💬 Текст: {dp.pending_comment_text[:100]}{'...' if len(dp.pending_comment_text) > 100 else ''}\n"
            f"👥 Кількість коментарів: {count}"
        )
    else:
        await message.reply("❌ Помилка при збереженні завдання на коментування!")
    
    delattr(dp, 'pending_task')
    delattr(dp, 'pending_comment_text')

@dp.message(F.text.contains("Run"))
async def cmd_run(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    with open("tasks/tasks.json", "r") as f:
        tasks = json.load(f)
    
    if not tasks["tasks"]:
        return await message.reply("No tasks to run!")
    
    pending_tasks = [t for t in tasks["tasks"] if t["status"] == "pending"]
    if not pending_tasks:
        return await message.reply("No pending tasks to run!")
    
    await message.reply(f"🚀 Starting execution of {len(pending_tasks)} tasks...")
    
    try:
        for task in pending_tasks:
            status_msg = await message.reply(f"⏳ Executing task {task['task_id']}...")
            
            # Створюємо callback для оновлення повідомлення
            async def update_status(progress_message):
                try:
                    await status_msg.edit_text(f"⏳ Executing task {task['task_id']}...\n\n{progress_message}")
                except Exception as e:
                    # Якщо не можемо оновити, відправляємо нове повідомлення
                    await message.reply(progress_message)
            
            success = await twitter_worker.start_task(task["task_id"], update_status)
            
            # Логування результату для кожного профілю
            log_text = f"Task {task['task_id']} ({task['type']}) for {task['target_url']}\n"
            profiles = twitter_worker.get_active_profiles()
            for profile in profiles:
                log_path = f"profiles/{profile}/log.json"
                try:
                    with open(log_path, "r") as f:
                        logs = json.load(f)
                    if logs["logs"]:
                        last_log = logs["logs"][-1]
                        emoji = "✅" if last_log.get("success") else "❌"
                        log_text += f"{emoji} {profile}: {last_log.get('error', 'Success')}\n"
                except Exception as e:
                    log_text += f"❓ {profile}: log error: {e}\n"
            
            if success:
                await status_msg.edit_text(f"✅ Task {task['task_id']} completed!\n" + log_text)
            else:
                await status_msg.edit_text(f"❌ Task {task['task_id']} failed!\n" + log_text)
            
            await asyncio.sleep(2)  # Small delay between tasks
        
        await message.reply("🎉 All tasks completed!")
        
    except Exception as e:
        await message.reply(f"❌ Error executing tasks: {str(e)}")

@dp.message(F.text.contains("Stop"))
async def cmd_stop(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    if twitter_worker and twitter_worker.stop_task():
        await message.reply("⏹ Tasks stopped!")
    else:
        await message.reply("No active tasks to stop!")

@dp.message(F.text.contains("Stats"))
async def cmd_stats(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    from .utils import get_task_stats
    stats = get_task_stats()
    profiles = get_profiles()
    
    response = "📊 Statistics:\n\n"
    response += f"📋 Tasks:\n"
    response += f"  Total: {stats['total']}\n"
    response += f"  Pending: {stats['pending']}\n"
    response += f"  Completed: {stats['completed']}\n"
    response += f"  Failed: {stats['failed']}\n\n"
    response += f"👥 Profiles:\n"
    response += f"  Total: {len(profiles)}\n"
    response += f"  Active: {len([p for p in profiles if p['active']])}\n"
    
    await message.reply(response)

@dp.message(Command("open_browsers"))
async def cmd_open_browsers(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    await message.reply("🖥 Відкриваю браузери для всіх профілів...\n\nАвторизуйтесь у кожному вікні, потім закрийте вікна вручну.\nСесії збережуться автоматично після закриття.")
    try:
        await twitter_worker.open_browsers_for_profiles()
        await message.reply("✅ Всі браузери закриті. Сесії збережено.")
    except Exception as e:
        await message.reply(f"❌ Помилка при відкритті браузерів: {e}")

@dp.message(Command("open_profile"))
async def cmd_open_specific_profile(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    # Отримуємо назву профілю з повідомлення
    args = message.text.split()
    if len(args) < 2:
        return await message.reply("Usage: /open_profile <profile_name>\nExample: /open_profile prof_1")
    
    profile_name = args[1]
    
    # Перевіряємо чи існує профіль
    profiles = get_profiles()
    profile_exists = any(p["name"] == profile_name for p in profiles)
    
    if not profile_exists:
        return await message.reply(f"❌ Profile '{profile_name}' not found!")
    
    await message.reply(f"🖥 Opening browser for profile {profile_name}...")
    
    try:
        from core.twitter_api import TwitterAPI
        api = TwitterAPI(f"profiles/{profile_name}")
        await api.open_browser_for_login()
        await message.reply(f"✅ Browser for profile {profile_name} opened!")
        
    except Exception as e:
        await message.reply(f"❌ Error opening browser for {profile_name}: {str(e)}")

@dp.message(Command("open_profiles"))
async def cmd_open_multiple_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    # Отримуємо назви профілів з повідомлення
    args = message.text.split()
    if len(args) < 2:
        return await message.reply("Usage: /open_profiles <profile1> <profile2> ...\nExample: /open_profiles prof_1 prof_2 prof_3")
    
    profile_names = args[1:]
    
    # Перевіряємо чи існують профілі
    profiles = get_profiles()
    existing_profiles = [p["name"] for p in profiles]
    
    invalid_profiles = [name for name in profile_names if name not in existing_profiles]
    if invalid_profiles:
        return await message.reply(f"❌ Profiles not found: {', '.join(invalid_profiles)}")
    
    await message.reply(f"🖥 Opening browsers for profiles: {', '.join(profile_names)}...")
    
    try:
        from core.twitter_api import TwitterAPI
        
        for profile_name in profile_names:
            try:
                api = TwitterAPI(f"profiles/{profile_name}")
                await api.open_browser_for_login()
                await asyncio.sleep(2)  # Delay between opening browsers
            except Exception as e:
                await message.reply(f"❌ Error opening browser for {profile_name}: {str(e)}")
        
        await message.reply(f"✅ Browsers for profiles {', '.join(profile_names)} opened!")
        
    except Exception as e:
        await message.reply(f"❌ Error: {str(e)}")

@dp.message(Command("toggle_profile"))
async def cmd_toggle_profile(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    # Отримуємо назву профілю з повідомлення
    args = message.text.split()
    if len(args) < 2:
        return await message.reply("Usage: /toggle_profile <profile_name>\nExample: /toggle_profile prof_1")
    
    profile_name = args[1]
    
    # Перевіряємо чи існує профіль
    profiles = get_profiles()
    profile_exists = any(p["name"] == profile_name for p in profiles)
    
    if not profile_exists:
        return await message.reply(f"❌ Profile '{profile_name}' not found!")
    
    try:
        from .utils import toggle_profile_status
        success = toggle_profile_status(profile_name)
        
        if success:
            # Отримуємо оновлений статус профілю
            profiles = get_profiles()
            profile = next((p for p in profiles if p["name"] == profile_name), None)
            
            if profile:
                new_status = "✅ активний" if profile["active"] else "❌ неактивний"
                await message.reply(f"Профіль {profile_name} тепер {new_status}")
            else:
                await message.reply("✅ Статус профілю змінено")
        else:
            await message.reply("❌ Помилка зміни статусу профілю")
            
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.message(Command("disable_all_profiles"))
async def cmd_disable_all_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    try:
        from .utils import get_profiles, toggle_profile_status
        profiles = get_profiles()
        active_profiles = [p for p in profiles if p["active"]]
        
        if not active_profiles:
            return await message.reply("❌ Немає активних профілів для вимкнення")
        
        disabled_count = 0
        for profile in active_profiles:
            if toggle_profile_status(profile["name"]):
                disabled_count += 1
        
        await message.reply(f"✅ Вимкнено {disabled_count} профілів")
        
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.message(Command("enable_all_profiles"))
async def cmd_enable_all_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    try:
        from .utils import get_profiles, toggle_profile_status
        profiles = get_profiles()
        inactive_profiles = [p for p in profiles if not p["active"]]
        
        if not inactive_profiles:
            return await message.reply("❌ Немає неактивних профілів для увімкнення")
        
        enabled_count = 0
        for profile in inactive_profiles:
            if toggle_profile_status(profile["name"]):
                enabled_count += 1
        
        await message.reply(f"✅ Увімкнено {enabled_count} профілів")
        
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

# Додаємо кнопку в меню
@dp.message(F.text.contains("Відкрити всі браузери"))
async def menu_open_browsers(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    await cmd_open_browsers(message)

@dp.message(F.text.contains("✅ Увімкнути всі"))
async def menu_enable_all_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await cmd_enable_all_profiles(message)

@dp.message(F.text.contains("❌ Вимкнути всі"))
async def menu_disable_all_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await cmd_disable_all_profiles(message)

@dp.message(F.text.contains("🌐 Призначити проксі"))
async def menu_assign_proxies(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await message.reply("🌐 Призначаю проксі до всіх профілів...")
    
    from .utils import assign_proxies_to_profiles
    success, result = assign_proxies_to_profiles()
    
    if success:
        await message.reply(f"✅ {result}")
    else:
        await message.reply(f"❌ {result}")

@dp.message(F.text.contains("🔐 Перевірити авторизацію"))
async def menu_check_auth(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    await message.reply("🔐 Перевіряю статус авторизації всіх профілів... (це може зайняти час)")
    from core.twitter_api import TwitterAPI
    profiles = get_profiles()
    if not profiles:
        return await message.reply("❌ Профілі не знайдено")
    results = []
    for profile in profiles:
        profile_path = os.path.join("profiles", profile["name"])
        api = TwitterAPI(profile_path)
        try:
            await api.init_browser()
            is_auth = await api.check_auth_status()
            await api.close()
            status = "✅ авторизований" if is_auth else "❌ не авторизований"
            results.append(f"{status} — {profile['name']} ({profile.get('username', '-')})")
        except Exception as e:
            results.append(f"❌ {profile['name']} ({profile.get('username', '-')}) — помилка: {e}")
    # Виводимо результат частинами, якщо довго
    MAX_LEN = 4000
    text = "\n".join(results)
    for i in range(0, len(text), MAX_LEN):
        await message.reply(text[i:i+MAX_LEN])

@dp.message(F.text.contains("🧪 Тест проксі"))
async def menu_test_proxies(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await message.reply("🧪 Тестую проксі всіх профілів...")
    
    profiles = get_profiles()
    if not profiles:
        return await message.reply("❌ Профілі не знайдено")
    
    from .utils import get_proxy_info, test_proxy_connection
    results = []
    
    for profile in profiles:
        proxy_info = get_proxy_info(profile["name"])
        if proxy_info:
            success, message_text = test_proxy_connection(proxy_info["full_url"])
            status_emoji = "✅" if success else "❌"
            results.append(f"{status_emoji} {profile['name']}: {message_text}")
        else:
            results.append(f"⚠️ {profile['name']}: Проксі не налаштований")
    
    response = "🧪 Результати тесту проксі:\n\n" + "\n".join(results)
    await message.reply(response)

@dp.message(F.text.contains("📊 Статистика проксі"))
async def menu_proxy_stats(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    profiles = get_profiles()
    if not profiles:
        return await message.reply("❌ Профілі не знайдено")
    
    from .utils import get_proxy_info
    stats = {"with_proxy": 0, "without_proxy": 0, "total": len(profiles)}
    
    response = "📊 Статистика проксі:\n\n"
    
    for profile in profiles:
        proxy_info = get_proxy_info(profile["name"])
        if proxy_info:
            stats["with_proxy"] += 1
            response += f"🌐 {profile['name']}: {proxy_info.get('host', 'Unknown')}\n"
        else:
            stats["without_proxy"] += 1
            response += f"⚠️ {profile['name']}: Без проксі\n"
    
    response += f"\n📈 Загалом: {stats['total']}\n"
    response += f"✅ З проксі: {stats['with_proxy']}\n"
    response += f"❌ Без проксі: {stats['without_proxy']}"
    
    await message.reply(response)

class CreateProfilesState(StatesGroup):
    waiting_for_count = State()

class QuickAddAccountsState(StatesGroup):
    waiting_for_accounts = State()

class TestTokensState(StatesGroup):
    waiting_for_ct0 = State()
    waiting_for_auth_token = State()

@dp.message(F.text.contains("⚡ Швидке додавання"))
async def cmd_quick_add_accounts(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    # Перевіряємо наявність проксі
    unused_proxies = get_unused_proxies()
    if not unused_proxies:
        return await message.reply("❌ Немає доступних проксі в файлі proxies.txt")
    
    await state.set_state(QuickAddAccountsState.waiting_for_accounts)
    
    help_text = f"""📝 **Швидке додавання акаунтів**

Відправте дані акаунтів у такому форматі:

```
login: username1
password: pass1
mail: email1@gmail.com
ct0: token1
auth_token: token1

login: username2
password: pass2
mail: email2@gmail.com
ct0: token2
auth_token: token2
```

**Особливості:**
• Автоматично призначаються унікальні проксі
• Автоматично запускається браузер для кожного акаунта
• Перевіряється авторизація через токени
• Якщо авторизація не вдалася - браузер залишається відкритим для ручної авторизації
• Зберігаються login, password, mail
• Доступно проксі: {len(unused_proxies)}

**Приклад:**
```
login: 101525Mishima
password: 6bg0Do07w9
mail: 101525Mishima@gmail.com
ct0: c4d8301b8c47b7331cbda38e2c07c5a8c4d7496b8f57ba7348d8b6b2474b564b80b9ea7bbc125cf4afb363cdf47301b1295cd335ba8206a236cc887786b1358bb70e2b1e4f5105a29c42200ef8acda4f
auth_token: 1aaca6e689daef14026b3ee8dfdce3b042ca0d85
```

Відправте дані акаунтів:"""
    
    await message.reply(help_text, parse_mode="Markdown")

@dp.message(QuickAddAccountsState.waiting_for_accounts)
async def process_quick_add_accounts(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    
    status_msg = await message.reply("🔄 Обробляю дані акаунтів...")
    
    try:
        # Парсимо дані акаунтів
        accounts_data = parse_accounts_text(message.text)
        
        if not accounts_data:
            await status_msg.edit_text("❌ Не вдалося розібрати дані акаунтів. Перевірте формат.")
            await state.clear()
            return
        
        await status_msg.edit_text(f"🔄 Створюю {len(accounts_data)} акаунтів...")
        
        # Створюємо акаунти
        result = await quick_add_accounts(accounts_data)
        
        # Формуємо відповідь
        response = f"**{result['message']}**\n\n"
        
        if result['created'] > 0:
            response += "✅ **Створені акаунти:**\n"
            for detail in result['details']:
                if detail['status'] == 'created':
                    auth_status = detail.get('auth', 'unknown')
                    if auth_status == 'success':
                        response += f"• {detail['username']} → {detail['profile']} ✅ Авторизований\n"
                    elif auth_status == 'manual_required':
                        response += f"• {detail['username']} → {detail['profile']} ⚠️ Браузер відкритий для ручної авторизації\n"
                    else:
                        response += f"• {detail['username']} → {detail['profile']}\n"
        
        if result['failed'] > 0:
            response += f"\n❌ **Помилки ({result['failed']}):**\n"
            for detail in result['details']:
                if detail['status'] == 'failed':
                    response += f"• {detail['username']}: {detail['error']}\n"
        
        # Якщо відповідь занадто довга — надсилаємо як файл
        if len(response) > 4000:
            with open("quick_add_result.txt", "w", encoding="utf-8") as f:
                f.write(response)
            await status_msg.reply_document(types.FSInputFile("quick_add_result.txt"), caption="Результат у файлі")
            os.remove("quick_add_result.txt")
            await status_msg.delete()
        else:
            await status_msg.edit_text(response, parse_mode="Markdown")
        
    except Exception as e:
        await status_msg.edit_text(f"❌ Помилка: {str(e)}")
    
    await state.clear()

@dp.message(F.text.contains("🧪 Тест токенів"))
async def cmd_test_tokens(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await state.set_state(TestTokensState.waiting_for_ct0)
    await message.reply("🧪 **Тестування токенів авторизації**\n\nВідправте ct0 токен:")
    
@dp.message(TestTokensState.waiting_for_ct0)
async def process_ct0_for_test(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    
    ct0 = message.text.strip()
    await state.update_data(ct0=ct0)
    await state.set_state(TestTokensState.waiting_for_auth_token)
    await message.reply("Тепер відправте auth_token:")

@dp.message(TestTokensState.waiting_for_auth_token)
async def process_auth_token_for_test(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    
    auth_token = message.text.strip()
    data = await state.get_data()
    ct0 = data.get("ct0", "")
    
    status_msg = await message.reply("🧪 Тестую токени...")
    
    try:
        result = await test_auth_tokens(ct0, auth_token)
        await status_msg.edit_text(f"**Результат тестування:**\n\n{result[1]}")
    except Exception as e:
        await status_msg.edit_text(f"❌ Помилка тестування: {str(e)}")
    
    await state.clear()

@dp.message(F.text.contains("Створити профілі"))
async def cmd_create_multiple_profiles(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    await message.reply("🔄 Введіть кількість профілів для створення (наприклад: 5)\n\n"
                       "Профілі будуть створені з:\n"
                       "• Рандомними user-agent'ами\n"
                       "• Username: @user1, @user2, @user3...\n"
                       "• Proxy: http://user:pass@ip:port (можна змінити пізніше)")
    await state.set_state(CreateProfilesState.waiting_for_count)

@dp.message(CreateProfilesState.waiting_for_count)
async def process_profile_count(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if not message.text.isdigit() or int(message.text) < 1 or int(message.text) > 50:
        await message.reply("Введіть коректне число (від 1 до 50)")
        return
    count = int(message.text)
    status_msg = await message.reply(f"🔄 Створюю {count} профілів...")
    try:
        from .utils import create_multiple_profiles
        created_profiles = create_multiple_profiles(count)
        if created_profiles:
            response = f"✅ Створено {len(created_profiles)} профілів:\n\n"
            for profile in created_profiles:
                response += f"📁 {profile}\n"
            response += f"\n🖥 Натисніть 'Відкрити браузери' для авторизації!"
            await status_msg.edit_text(response)
        else:
            await status_msg.edit_text("❌ Помилка створення профілів")
    except Exception as e:
        await status_msg.edit_text(f"❌ Помилка: {str(e)}")
    await state.clear()

@dp.callback_query(F.data.startswith("delete_task_"))
async def delete_task_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    task_id = int(callback.data.replace("delete_task_", ""))
    with open("tasks/tasks.json", "r", encoding="utf-8") as f:
        tasks = json.load(f)
    new_tasks = [t for t in tasks["tasks"] if t["task_id"] != task_id]
    tasks["tasks"] = new_tasks
    with open("tasks/tasks.json", "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)
    await callback.answer(f"🗑 Таск {task_id} видалено!", show_alert=True)
    await callback.message.edit_text("Таск видалено. Оновіть Tasks для перегляду.")

@dp.callback_query(F.data == "clear_all_tasks")
async def clear_all_tasks_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    # Підтвердження
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Так, очистити все", callback_data="confirm_clear_all_tasks")],
        [InlineKeyboardButton(text="❌ Скасувати", callback_data="cancel_clear_all_tasks")]
    ])
    await callback.message.edit_text("Ви впевнені, що хочете видалити всі таски?", reply_markup=keyboard)

@dp.callback_query(F.data == "confirm_clear_all_tasks")
async def confirm_clear_all_tasks_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    with open("tasks/tasks.json", "w", encoding="utf-8") as f:
        json.dump({"tasks": []}, f, indent=2, ensure_ascii=False)
    await callback.answer("🧹 Всі таски очищено!", show_alert=True)
    await callback.message.edit_text("Всі таски очищено.")

@dp.callback_query(F.data == "cancel_clear_all_tasks")
async def cancel_clear_all_tasks_callback(callback: types.CallbackQuery):
    await callback.message.edit_text("Очищення скасовано.")

@dp.callback_query(F.data.startswith("task_info_"))
async def task_info_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    task_id = int(callback.data.replace("task_info_", ""))
    with open("tasks/tasks.json", "r", encoding="utf-8") as f:
        tasks = json.load(f)
    task = next((t for t in tasks["tasks"] if t["task_id"] == task_id), None)
    if not task:
        return await callback.answer("Таск не знайдено!", show_alert=True)
    info = f"ℹ️ Task ID: {task['task_id']}\nType: {task['type']}\nTarget: {task['target_url']}\nStatus: {task['status']}"
    if "comments" in task:
        info += f"\nComments: {task['comments']}"
    if "priority" in task:
        info += f"\nPriority: {task['priority']}"
    await callback.answer(info, show_alert=True)

async def start_bot(worker):
    print("Starting bot...")
    global twitter_worker
    twitter_worker = worker
    dp.bot = bot
    
    try:
        print(f"Bot username: {(await bot.me()).username}")
        print("Starting polling...")
        await dp.start_polling(bot)
    except Exception as e:
        print(f"Error starting bot: {e}")
    finally:
        print("Bot stopped")

@dp.message(Command("addadmin"))
async def cmd_addadmin(message: types.Message):
    if message.from_user.id != OWNER_ID:
        return await message.reply("Access denied.")
    args = message.text.split()
    if len(args) != 2 or not args[1].isdigit():
        return await message.reply("Usage: /addadmin <user_id>")
    uid = int(args[1])
    if add_admin(uid):
        await message.reply(f"✅ User {uid} added to admins!")
    else:
        await message.reply(f"User {uid} is already admin.")

@dp.message(Command("removeadmin"))
async def cmd_removeadmin(message: types.Message):
    if message.from_user.id != OWNER_ID:
        return await message.reply("Access denied.")
    args = message.text.split()
    if len(args) != 2 or not args[1].isdigit():
        return await message.reply("Usage: /removeadmin <user_id>")
    uid = int(args[1])
    if remove_admin(uid):
        await message.reply(f"✅ User {uid} removed from admins!")
    else:
        await message.reply(f"User {uid} is not admin.")

@dp.message(Command("admins"))
async def cmd_admins(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    admins = get_admins()
    admins_list = '\n'.join(str(a) for a in admins)
    await message.reply(f"👑 Owner: {OWNER_ID}\n👥 Admins:\n{admins_list if admins_list else 'No other admins.'}")

@dp.message(F.text.contains("🎲 Управління рандомізатором"))
async def menu_randomizer_management(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    profiles = get_profiles()
    if not profiles:
        return await message.reply("❌ Профілі не знайдено")
    
    # Створюємо inline кнопки для кожного профілю
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    response = "🎲 Управління рандомізатором:\n\n"
    response += "Виберіть профіль для зміни налаштувань:\n\n"
    
    for profile in profiles:
        # Перевіряємо поточний статус рандомізатора
        config_path = os.path.join("profiles", profile["name"], "config.json")
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
            randomizer_enabled = config.get("randomizer_enabled", True)
            status_emoji = "✅" if randomizer_enabled else "❌"
            status_text = "Увімкнено" if randomizer_enabled else "Вимкнено"
        except:
            status_emoji = "❓"
            status_text = "Помилка"
        
        response += f"{status_emoji} {profile['name']}: {status_text}\n"
        
        # Додаємо кнопки для кожного профілю
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"{status_emoji} {profile['name']}", 
                callback_data=f"toggle_randomizer_{profile['name']}"
            )
        ])
    
    # Додаємо масові дії
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="────────────", callback_data="noop")
    ])
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="✅ Увімкнути всі", callback_data="enable_all_randomizer"),
        InlineKeyboardButton(text="❌ Вимкнути всі", callback_data="disable_all_randomizer")
    ])
    # Кнопка для зміни відсотка
    from .utils import get_randomizer_percent
    percent = get_randomizer_percent()
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text=f"⚙️ Змінити % профілів (зараз: {percent}%)", callback_data="change_randomizer_percent")
    ])
    
    await message.reply(response, reply_markup=keyboard)

class RandomizerPercentState(StatesGroup):
    waiting_for_percent = State()

@dp.callback_query(F.data == "change_randomizer_percent")
async def change_randomizer_percent_callback(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    await callback.message.reply("Введіть новий відсоток профілів, які братимуть участь у рандомайзері (1-100):")
    await state.set_state(RandomizerPercentState.waiting_for_percent)

@dp.message(RandomizerPercentState.waiting_for_percent)
async def set_randomizer_percent_handler(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    try:
        percent = int(message.text.strip())
        if not (1 <= percent <= 100):
            raise ValueError
    except Exception:
        return await message.reply("❌ Введіть ціле число від 1 до 100!")
    from .utils import set_randomizer_percent
    set_randomizer_percent(percent)
    await message.reply(f"✅ Відсоток профілів для рандомайзера змінено на {percent}%!")
    await state.clear()
    # Оновлюємо меню
    await menu_randomizer_management(message)

@dp.callback_query(F.data.startswith("toggle_randomizer_"))
async def toggle_randomizer_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    profile_name = callback.data.replace("toggle_randomizer_", "")
    
    if toggle_profile_randomizer(profile_name):
        # Отримуємо новий статус
        config_path = os.path.join("profiles", profile_name, "config.json")
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
            randomizer_enabled = config.get("randomizer_enabled", True)
            status_emoji = "✅" if randomizer_enabled else "❌"
            status_text = "увімкнено" if randomizer_enabled else "вимкнено"
        except:
            status_emoji = "❓"
            status_text = "помилка"
        
        await callback.answer(f"{status_emoji} Рандомізатор для {profile_name} {status_text}!", show_alert=True)
        
        # Оновлюємо повідомлення
        await menu_randomizer_management(callback.message)
    else:
        await callback.answer("❌ Помилка зміни налаштувань!", show_alert=True)

@dp.callback_query(F.data == "enable_all_randomizer")
async def enable_all_randomizer_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    enabled_count = enable_all_profiles_randomizer()
    await callback.answer(f"✅ Рандомізатор увімкнено для {enabled_count} профілів!", show_alert=True)
    
    # Оновлюємо повідомлення
    await menu_randomizer_management(callback.message)

@dp.callback_query(F.data == "disable_all_randomizer")
async def disable_all_randomizer_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    count = disable_all_profiles_randomizer()
    await callback.answer(f"Вимкнено рандомізатор для {count} профілів")
    await callback.message.edit_text(f"✅ Рандомізатор вимкнено для {count} профілів")

@dp.message(F.text.contains("📊 Статистика рандомізатора"))
async def menu_randomizer_stats(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    stats = get_randomizer_stats()
    percent = get_randomizer_percent()
    
    response = f"📊 **Статистика рандомізатора:**\n\n"
    response += f"🎯 **Відсоток активності:** {percent}%\n"
    response += f"✅ **Активних профілів:** {stats['enabled']}\n"
    response += f"❌ **Неактивних профілів:** {stats['disabled']}\n"
    response += f"📈 **Загальна кількість:** {stats['total']}\n\n"
    
    if stats['enabled'] > 0:
        response += f"📊 **Активні профілі:**\n"
        enabled_profiles = get_randomizer_enabled_profiles()
        for profile in enabled_profiles[:10]:  # Показуємо перші 10
            response += f"• {profile}\n"
        if len(enabled_profiles) > 10:
            response += f"... та ще {len(enabled_profiles) - 10} профілів"
    
    await message.reply(response, parse_mode="Markdown")

@dp.message(F.text.contains("🔧 Додати X Token Login"))
async def menu_add_x_token_extension(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    response = "🔧 **Додавання X Token Login розширення**\n\n"
    response += "Це розширення дозволяє входити в X акаунти за допомогою ct0 токенів.\n\n"
    response += "**Кроки для додавання:**\n"
    response += "1️⃣ Встановіть розширення в Chrome:\n"
    response += "   https://chromewebstore.google.com/detail/x-token-login/lebmjgeajaflbnbggmpeibnpeonjlmgb\n\n"
    response += "2️⃣ Запустіть команду в терміналі:\n"
    response += "   `python add_x_token_extension.py`\n\n"
    response += "3️⃣ Відкрийте браузер через бота\n"
    response += "4️⃣ Клікніть на іконку розширення\n"
    response += "5️⃣ Введіть ct0 токен і натисніть 'Login'\n\n"
    response += "**Переваги:**\n"
    response += "✅ Швидка авторизація без паролів\n"
    response += "✅ Безпечне зберігання токенів\n"
    response += "✅ Автоматичне оновлення сесії"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔗 Відкрити Chrome Web Store", url="https://chromewebstore.google.com/detail/x-token-login/lebmjgeajaflbnbggmpeibnpeonjlmgb")],
        [InlineKeyboardButton(text="📋 Перевірити розширення", callback_data="verify_x_token_extension")],
        [InlineKeyboardButton(text="➕ Додати до всіх профілів", callback_data="add_x_token_to_all")]
    ])
    
    await message.reply(response, parse_mode="Markdown", reply_markup=keyboard)

@dp.message(F.text.contains("📦 Управління розширеннями"))
async def menu_manage_extensions(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    response = "📦 **Управління розширеннями браузера**\n\n"
    response += "Тут ви можете керувати розширеннями для всіх профілів.\n\n"
    response += "**Доступні дії:**\n"
    response += "🔍 Переглянути встановлені розширення\n"
    response += "➕ Додати нове розширення\n"
    response += "🗑️ Видалити розширення\n"
    response += "🔄 Оновити розширення"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Переглянути всі розширення", callback_data="list_all_extensions")],
        [InlineKeyboardButton(text="➕ Додати розширення", callback_data="add_extension")],
        [InlineKeyboardButton(text="🔧 X Token Login", callback_data="x_token_extension")],
        [InlineKeyboardButton(text="📋 Статистика", callback_data="extensions_stats")]
    ])
    
    await message.reply(response, parse_mode="Markdown", reply_markup=keyboard)

@dp.message(Command("ct0"))
async def cmd_set_ct0(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    args = message.text.split()
    if len(args) != 3:
        return await message.reply("Usage: /ct0 <profile_name> <ct0_cookie_value>")
    profile_name, ct0_value = args[1], args[2]
    profile_path = os.path.join("profiles", profile_name)
    if not os.path.exists(profile_path):
        return await message.reply(f"Profile '{profile_name}' not found!")
    session_path = os.path.join(profile_path, "session.json")
    # Створюємо або оновлюємо session.json з кукою ct0
    session_data = {"cookies": [{"name": "ct0", "value": ct0_value, "domain": ".twitter.com", "path": "/"}], "origins": [], "timestamp": "manual"}
    try:
        with open(session_path, "w", encoding="utf-8") as f:
            json.dump(session_data, f, indent=2)
        await message.reply(f"✅ ct0 для профілю {profile_name} збережено! Перезапусти профіль для застосування.")
    except Exception as e:
        await message.reply(f"❌ Error saving ct0: {e}")

class Ct0AuthState(StatesGroup):
    waiting_for_page = State()
    waiting_for_profile = State()
    waiting_for_ct0 = State()

CT0_PAGE_SIZE = 10

def get_profile_page(profiles, page):
    start = page * CT0_PAGE_SIZE
    end = start + CT0_PAGE_SIZE
    return profiles[start:end]

def build_ct0_profiles_keyboard(profiles, page, total_pages):
    keyboard_rows = []
    for profile in profiles:
        keyboard_rows.append([InlineKeyboardButton(text=profile['name'], callback_data=f"ct0_profile_{profile['name']}")])
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"ct0_page_{page-1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"ct0_page_{page+1}"))
    if nav_row:
        keyboard_rows.append(nav_row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard_rows)

@dp.callback_query(F.data == "ct0_auth")
async def ct0_auth_choose_profile(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.", show_alert=True)
    profiles = get_profiles()
    if not profiles:
        return await callback.answer("No profiles found.", show_alert=True)
    page = 0
    total_pages = (len(profiles) + CT0_PAGE_SIZE - 1) // CT0_PAGE_SIZE
    page_profiles = get_profile_page(profiles, page)
    keyboard = build_ct0_profiles_keyboard(page_profiles, page, total_pages)
    await callback.message.reply(f"Оберіть профіль для авторизації через токен (сторінка {page+1}/{total_pages}):", reply_markup=keyboard)
    await state.update_data(ct0_profiles=profiles, ct0_page=page)
    await state.set_state(Ct0AuthState.waiting_for_page)
    await callback.answer()

@dp.callback_query(lambda c: c.data.startswith("ct0_page_"), Ct0AuthState.waiting_for_page)
async def ct0_auth_page_nav(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    profiles = data.get("ct0_profiles", [])
    page = int(callback.data.replace("ct0_page_", ""))
    total_pages = (len(profiles) + CT0_PAGE_SIZE - 1) // CT0_PAGE_SIZE
    page_profiles = get_profile_page(profiles, page)
    keyboard = build_ct0_profiles_keyboard(page_profiles, page, total_pages)
    await callback.message.edit_text(f"Оберіть профіль для авторизації через токен (сторінка {page+1}/{total_pages}):", reply_markup=keyboard)
    await state.update_data(ct0_page=page)
    await callback.answer()

@dp.callback_query(lambda c: c.data.startswith("ct0_profile_"), Ct0AuthState.waiting_for_page)
async def ct0_auth_ask_ct0(callback: types.CallbackQuery, state: FSMContext):
    profile_name = callback.data.replace("ct0_profile_", "")
    data = await state.get_data()
    page = data.get("ct0_page", 0)
    await state.update_data(profile_name=profile_name, ct0_page=page)
    await callback.message.reply(f"Введіть токен (ct0) для профілю {profile_name} (відправте одним повідомленням):")
    await state.set_state(Ct0AuthState.waiting_for_ct0)
    await callback.answer()

@dp.message(Ct0AuthState.waiting_for_ct0)
async def ct0_auth_save(message: types.Message, state: FSMContext):
    data = await state.get_data()
    profile_name = data.get("profile_name")
    ct0_value = message.text.strip()
    profile_path = os.path.join("profiles", profile_name)
    if not os.path.exists(profile_path):
        await message.reply(f"Profile '{profile_name}' not found!")
        await state.clear()
        return
    session_path = os.path.join(profile_path, "session.json")
    session_data = {"cookies": [{"name": "ct0", "value": ct0_value, "domain": ".twitter.com", "path": "/"}], "origins": [], "timestamp": "manual"}
    try:
        with open(session_path, "w", encoding="utf-8") as f:
            json.dump(session_data, f, indent=2)
        await message.reply(f"✅ ct0 для профілю {profile_name} збережено! Перезапусти профіль для застосування.")
    except Exception as e:
        await message.reply(f"❌ Error saving ct0: {e}")
    # Повертаємо користувача на ту ж сторінку вибору профілю
    profiles = data.get("ct0_profiles", [])
    page = data.get("ct0_page", 0)
    total_pages = (len(profiles) + CT0_PAGE_SIZE - 1) // CT0_PAGE_SIZE
    page_profiles = get_profile_page(profiles, page)
    keyboard = build_ct0_profiles_keyboard(page_profiles, page, total_pages)
    await message.reply(f"Оберіть профіль для авторизації через токен (сторінка {page+1}/{total_pages}):", reply_markup=keyboard)
    await state.set_state(Ct0AuthState.waiting_for_page)

class ProfileManageState(StatesGroup):
    waiting_for_token = State()
    waiting_for_proxy = State()
    waiting_for_clean_confirm = State()
    selected_profile = State()

# --- Оновлене меню керування профілем ---
@dp.callback_query(lambda c: c.data.startswith("profile_manage_"))
async def profile_manage_menu(callback: types.CallbackQuery, state: FSMContext):
    profile_name = callback.data.replace("profile_manage_", "")
    await state.update_data(profile_name=profile_name)
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="Авторизувати через cookie", callback_data=f"profile_token_{profile_name}")],
        [types.InlineKeyboardButton(text="Очистити профіль", callback_data=f"profile_clean_{profile_name}")],
        [types.InlineKeyboardButton(text="Змінити проксі", callback_data=f"profile_proxy_{profile_name}")],
        [types.InlineKeyboardButton(text="❌ Видалити акаунт", callback_data=f"profile_delete_{profile_name}")],
        [types.InlineKeyboardButton(text="⬅️ Назад", callback_data="profiles_page_0_profile_manage_")]
    ])
    await callback.message.edit_text(f"Меню профілю: {profile_name}", reply_markup=keyboard)
    await state.set_state(ProfileManageState.selected_profile)
    await callback.answer()

# --- Видалення акаунта ---
@dp.callback_query(lambda c: c.data.startswith("profile_delete_"), ProfileManageState.selected_profile)
async def profile_delete_confirm(callback: types.CallbackQuery, state: FSMContext):
    profile_name = callback.data.replace("profile_delete_", "")
    await state.update_data(profile_name=profile_name)
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="✅ Так, видалити", callback_data=f"profile_delete_do_{profile_name}")],
        [types.InlineKeyboardButton(text="❌ Скасувати", callback_data=f"profile_manage_{profile_name}")]
    ])
    await callback.message.reply(f"Ви впевнені, що хочете повністю видалити акаунт {profile_name}? Це видалить усі дані профілю!", reply_markup=keyboard)
    await state.set_state(ProfileManageState.waiting_for_clean_confirm)
    await callback.answer()

@dp.callback_query(lambda c: c.data.startswith("profile_delete_do_"), ProfileManageState.waiting_for_clean_confirm)
async def profile_delete_do(callback: types.CallbackQuery, state: FSMContext):
    profile_name = callback.data.replace("profile_delete_do_", "")
    profile_path = os.path.join("profiles", profile_name)
    import shutil
    try:
        if os.path.exists(profile_path):
            shutil.rmtree(profile_path)
        await callback.message.reply(f"✅ Акаунт {profile_name} повністю видалено!")
    except Exception as e:
        await callback.message.reply(f"❌ Error deleting profile: {e}")
    await callback.answer()
    # Повернення у список профілів
    from aiogram.utils.markdown import hbold
    await callback.message.reply(hbold("Оберіть профіль для керування або створіть новий."))

# --- Оновлена авторизація через cookie ---
@dp.callback_query(lambda c: c.data.startswith("profile_token_"), ProfileManageState.selected_profile)
async def profile_token_start(callback: types.CallbackQuery, state: FSMContext):
    profile_name = callback.data.replace("profile_token_", "")
    await state.update_data(profile_name=profile_name)
    await callback.message.reply(
        f"Введіть cookie для профілю {profile_name} у форматі:\nct0=...; auth_token=...; guest_id=...\nМожна ввести лише ct0, але для стабільної авторизації бажано всі куки.")
    await state.set_state(ProfileManageState.waiting_for_token)
    await callback.answer()

@dp.message(ProfileManageState.waiting_for_token)
async def profile_token_save(message: types.Message, state: FSMContext):
    import re
    data = await state.get_data()
    profile_name = data.get("profile_name")
    cookie_str = message.text.strip()
    # Розбираємо cookie-рядок типу ct0=...; auth_token=...; guest_id=...
    cookies = []
    for part in re.split(r";|,", cookie_str):
        part = part.strip()
        if not part or '=' not in part:
            continue
        name, value = part.split('=', 1)
        cookies.append({"name": name.strip(), "value": value.strip(), "domain": ".twitter.com", "path": "/"})
    if not cookies:
        await message.reply("❌ Не знайдено жодного cookie у вашому повідомленні!")
        return await profile_manage_menu_for_name(message, profile_name, state)
    profile_path = os.path.join("profiles", profile_name)
    session_path = os.path.join(profile_path, "session.json")
    session_data = {"cookies": cookies, "origins": [], "timestamp": "manual"}
    try:
        with open(session_path, "w", encoding="utf-8") as f:
            json.dump(session_data, f, indent=2)
        await message.reply(f"✅ Cookie для профілю {profile_name} збережено!\nПробую автоматичну авторизацію...")
        # --- Автоматична авторизація через Chromium ---
        from core.twitter_api import TwitterAPI
        api = TwitterAPI(profile_path)
        await api.init_browser()
        is_auth = await api.check_auth_status()
        if is_auth:
            await api.save_session()
            await message.reply(f"✅ Профіль {profile_name} автоматично авторизовано! Сесію збережено.")
        else:
            await message.reply(f"❌ Не вдалося автоматично авторизувати профіль {profile_name}. Перевір cookie або спробуй вручну.")
        await api.close()
    except Exception as e:
        await message.reply(f"❌ Error saving cookie або авторизації: {e}")
    await profile_manage_menu_for_name(message, profile_name, state)

async def profile_manage_menu_for_name(message, profile_name, state):
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="Авторизувати через cookie", callback_data=f"profile_token_{profile_name}")],
        [types.InlineKeyboardButton(text="Очистити профіль", callback_data=f"profile_clean_{profile_name}")],
        [types.InlineKeyboardButton(text="Змінити проксі", callback_data=f"profile_proxy_{profile_name}")],
        [types.InlineKeyboardButton(text="❌ Видалити акаунт", callback_data=f"profile_delete_{profile_name}")],
        [types.InlineKeyboardButton(text="⬅️ Назад", callback_data="profiles_page_0_profile_manage_")]
    ])
    await message.reply(f"Меню профілю: {profile_name}", reply_markup=keyboard)
    await state.set_state(ProfileManageState.selected_profile)

# --- Очищення профілю ---
@dp.callback_query(lambda c: c.data.startswith("profile_clean_"), ProfileManageState.selected_profile)
async def profile_clean_confirm(callback: types.CallbackQuery, state: FSMContext):
    profile_name = callback.data.replace("profile_clean_", "")
    await state.update_data(profile_name=profile_name)
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="✅ Так, очистити", callback_data=f"profile_clean_do_{profile_name}")],
        [types.InlineKeyboardButton(text="❌ Скасувати", callback_data=f"profile_manage_{profile_name}")]
    ])
    await callback.message.reply(f"Ви впевнені, що хочете повністю очистити профіль {profile_name}? Це видалить всі дані браузера і сесію!", reply_markup=keyboard)
    await state.set_state(ProfileManageState.waiting_for_clean_confirm)
    await callback.answer()

@dp.callback_query(lambda c: c.data.startswith("profile_clean_do_"), ProfileManageState.waiting_for_clean_confirm)
async def profile_clean_do(callback: types.CallbackQuery, state: FSMContext):
    profile_name = callback.data.replace("profile_clean_do_", "")
    profile_path = os.path.join("profiles", profile_name)
    # Видаляємо browser_data і session.json
    import shutil
    try:
        browser_data_dir = os.path.join(profile_path, "browser_data")
        if os.path.exists(browser_data_dir):
            shutil.rmtree(browser_data_dir)
        session_path = os.path.join(profile_path, "session.json")
        if os.path.exists(session_path):
            os.remove(session_path)
        await callback.message.reply(f"✅ Профіль {profile_name} очищено!")
    except Exception as e:
        await callback.message.reply(f"❌ Error cleaning profile: {e}")
    await profile_manage_menu_for_name(callback.message, profile_name, state)
    await callback.answer()

# --- Заміна проксі ---
@dp.callback_query(lambda c: c.data.startswith("profile_proxy_"), ProfileManageState.selected_profile)
async def profile_proxy_start(callback: types.CallbackQuery, state: FSMContext):
    profile_name = callback.data.replace("profile_proxy_", "")
    await state.update_data(profile_name=profile_name)
    await callback.message.reply(f"Введіть новий проксі для профілю {profile_name} (формат: http://user:pass@ip:port):")
    await state.set_state(ProfileManageState.waiting_for_proxy)
    await callback.answer()

@dp.message(ProfileManageState.waiting_for_proxy)
async def profile_proxy_save(message: types.Message, state: FSMContext):
    data = await state.get_data()
    profile_name = data.get("profile_name")
    proxy_value = message.text.strip()
    profile_path = os.path.join("profiles", profile_name)
    config_path = os.path.join(profile_path, "config.json")
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        config["proxy"] = proxy_value
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        await message.reply(f"✅ Проксі для профілю {profile_name} змінено!")
    except Exception as e:
        await message.reply(f"❌ Error saving proxy: {e}")
    await profile_manage_menu_for_name(message, profile_name, state)

@dp.callback_query(F.data == "verify_x_token_extension")
async def verify_x_token_extension_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    await callback.answer("Перевіряю розширення...")
    
    try:
        import subprocess
        result = subprocess.run(["python", "add_x_token_extension.py", "--verify"], 
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            await callback.message.edit_text(f"✅ **Розширення знайдено!**\n\n{result.stdout}")
        else:
            await callback.message.edit_text(f"❌ **Розширення не знайдено**\n\n{result.stderr}\n\nВстановіть розширення з Chrome Web Store")
    except Exception as e:
        await callback.message.edit_text(f"❌ **Помилка перевірки:** {str(e)}")

@dp.callback_query(F.data == "add_x_token_to_all")
async def add_x_token_to_all_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    await callback.answer("Додаю розширення до всіх профілів...")
    
    try:
        import subprocess
        result = subprocess.run(["python", "add_x_token_extension.py"], 
                              capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            await callback.message.edit_text(f"✅ **Розширення додано!**\n\n{result.stdout}")
        else:
            await callback.message.edit_text(f"❌ **Помилка додавання:**\n\n{result.stderr}")
    except Exception as e:
        await callback.message.edit_text(f"❌ **Помилка:** {str(e)}")

@dp.callback_query(F.data == "list_all_extensions")
async def list_all_extensions_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    await callback.answer("Отримую список розширень...")
    
    try:
        import subprocess
        result = subprocess.run(["python", "add_extension.py", "--list-all"], 
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            # Обрізаємо довгий вивід
            output = result.stdout
            if len(output) > 4000:
                output = output[:4000] + "\n... (обрізано)"
            
            await callback.message.edit_text(f"📦 **Список розширень:**\n\n```\n{output}\n```", parse_mode="Markdown")
        else:
            await callback.message.edit_text(f"❌ **Помилка:**\n\n{result.stderr}")
    except Exception as e:
        await callback.message.edit_text(f"❌ **Помилка:** {str(e)}")

@dp.callback_query(F.data == "x_token_extension")
async def x_token_extension_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    response = "🔧 **X Token Login розширення**\n\n"
    response += "Це розширення дозволяє входити в X акаунти за допомогою ct0 токенів.\n\n"
    response += "**Як використовувати:**\n"
    response += "1. Відкрийте браузер через бота\n"
    response += "2. Клікніть на іконку розширення\n"
    response += "3. Введіть ваш ct0 токен\n"
    response += "4. Натисніть 'Login'\n\n"
    response += "**Переваги:**\n"
    response += "✅ Швидка авторизація\n"
    response += "✅ Без паролів\n"
    response += "✅ Автоматичне оновлення"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔗 Chrome Web Store", url="https://chromewebstore.google.com/detail/x-token-login/lebmjgeajaflbnbggmpeibnpeonjlmgb")],
        [InlineKeyboardButton(text="📋 Перевірити", callback_data="verify_x_token_extension")],
        [InlineKeyboardButton(text="➕ Додати", callback_data="add_x_token_to_all")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_extensions")]
    ])
    
    await callback.message.edit_text(response, parse_mode="Markdown", reply_markup=keyboard)

@dp.callback_query(F.data == "back_to_extensions")
async def back_to_extensions_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    response = "📦 **Управління розширеннями браузера**\n\n"
    response += "Тут ви можете керувати розширеннями для всіх профілів.\n\n"
    response += "**Доступні дії:**\n"
    response += "🔍 Переглянути встановлені розширення\n"
    response += "➕ Додати нове розширення\n"
    response += "🗑️ Видалити розширення\n"
    response += "🔄 Оновити розширення"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Переглянути всі розширення", callback_data="list_all_extensions")],
        [InlineKeyboardButton(text="➕ Додати розширення", callback_data="add_extension")],
        [InlineKeyboardButton(text="🔧 X Token Login", callback_data="x_token_extension")],
        [InlineKeyboardButton(text="📋 Статистика", callback_data="extensions_stats")]
    ])
    
    await callback.message.edit_text(response, parse_mode="Markdown", reply_markup=keyboard)

# --- Додаємо стейт для авторизації через логін/пароль ---
class LoginWithPasswordState(StatesGroup):
    waiting_for_username = State()
    waiting_for_password = State()

@dp.message(F.text.contains("🔑 Авторизація X (логін/пароль)"))
async def start_login_with_password(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    await message.reply("Введіть логін (нікнейм або email) для входу в X:")
    await state.set_state(LoginWithPasswordState.waiting_for_username)

@dp.message(LoginWithPasswordState.waiting_for_username)
async def login_with_password_username(message: types.Message, state: FSMContext):
    username = message.text.strip()
    await state.update_data(username=username)
    await message.reply("Введіть пароль для входу в X:")
    await state.set_state(LoginWithPasswordState.waiting_for_password)

@dp.message(LoginWithPasswordState.waiting_for_password)
async def login_with_password_password(message: types.Message, state: FSMContext):
    password = message.text.strip()
    data = await state.get_data()
    username = data.get("username")
    await message.reply(f"🔄 Проводжу автоматичний вхід для {username}...")
    # Створюємо новий профіль
    from .utils import get_next_profile_id, generate_random_user_agent
    import os, json, shutil
    profile_id = get_next_profile_id()
    profile_name = f"prof_{profile_id}"
    profile_dir = os.path.join("profiles", profile_name)
    os.makedirs(profile_dir, exist_ok=True)
    config = {
        "username": username,
        "password": password,
        "proxy": "http://user:pass@ip:port",
        "user_agent": generate_random_user_agent(),
        "active": True,
        "randomizer_enabled": True
    }
    with open(os.path.join(profile_dir, "config.json"), "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    # Логін через браузер
    from core.twitter_api import TwitterAPI
    api = TwitterAPI(profile_dir)
    result = await api.login_with_credentials(username, password)
    await api.close()
    if result == "captcha":
        shutil.rmtree(profile_dir, ignore_errors=True)
        await message.reply(f"❌ Виявлено капчу! Профіль {profile_name} видалено.")
    elif result is True:
        await message.reply(f"✅ Успішно авторизовано! Профіль: {profile_name}")
    else:
        await message.reply(f"❌ Не вдалося авторизувати {username}. Перевірте логін/пароль або спробуйте вручну.")
    await state.clear()

class BulkLoginWithPasswordState(StatesGroup):
    waiting_for_bulk_accounts = State()

@dp.message(F.text.contains("⚡ Масовий логін (логін/пароль)"))
async def start_bulk_login_with_password(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    await message.reply(
        "📝 Відправте JSON з обліковими даними у форматі:\n"
        "{\n"
        "  \"username1\": \"password1\",\n"
        "  \"username2\": \"password2\",\n"
        "  ...\n"
        "}\n\n"
        "Або у форматі:\n"
        "login: username1\n"
        "password: password1\n"
        "mail: email1@example.com\n"
        "ct0: ...\n"
        "auth_token: ..."
    )
    await state.set_state(BulkLoginWithPasswordState.waiting_for_bulk_accounts)

@dp.message(BulkLoginWithPasswordState.waiting_for_bulk_accounts)
async def process_bulk_login_with_password(message: types.Message, state: FSMContext):
    from .utils import parse_accounts_text, get_next_profile_id, generate_random_user_agent, update_profile_status
    import os, json, shutil, asyncio
    from core.twitter_api import TwitterAPI
    
    # Try to parse as JSON first
    credentials = {}
    try:
        credentials = json.loads(message.text)
        if not isinstance(credentials, dict):
            raise ValueError("Expected a JSON object")
        # Convert to list of account dicts
        accounts_data = [{"login": user, "password": pwd} for user, pwd in credentials.items()]
    except json.JSONDecodeError:
        # If not valid JSON, try the old format
        accounts_data = parse_accounts_text(message.text)
    
    if not accounts_data:
        await message.reply("❌ Не вдалося розібрати дані акаунтів. Перевірте формат.")
        await state.clear()
        return
    
    processing_msg = await message.reply("🔄 Початок обробки акаунтів...")
    status_lines = []
    success_count = 0
    failed_count = 0
    
    for idx, account in enumerate(accounts_data, 1):
        username = account.get("login")
        password = account.get("password")
        
        if not username or not password:
            status_lines.append(f"❌ {username or '[no login]'} — відсутній логін або пароль")
            failed_count += 1
            continue
            
        # Update progress
        await processing_msg.edit_text(
            f"🔄 Обробка акаунта {idx}/{len(accounts_data)}\n"
            f"👤 {username}\n"
            f"✅ Успішно: {success_count} | ❌ Помилок: {failed_count}"
        )
        
        profile_id = get_next_profile_id()
        profile_name = f"prof_{profile_id}"
        profile_dir = os.path.join("profiles", profile_name)
        os.makedirs(profile_dir, exist_ok=True)
        
        # Prepare config
        config = {
            "username": username,
            "password": password,
            "mail": account.get("mail", ""),
            "proxy": "http://user:pass@ip:port",
            "user_agent": generate_random_user_agent(),
            "active": True,
            "randomizer_enabled": True,
            "ct0": account.get("ct0", ""),
            "auth_token": account.get("auth_token", "")
        }
        
        # Save config
        config_path = os.path.join(profile_dir, "config.json")
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        # Try to login
        try:
            api = TwitterAPI(profile_dir)
            result = await api.login_with_credentials(username, password)
            await api.close()
            
            if result == "captcha":
                shutil.rmtree(profile_dir, ignore_errors=True)
                status_lines.append(f"❌ {username} — виявлено капчу, профіль видалено")
                failed_count += 1
            elif result is True:
                update_profile_status(profile_name, True)
                status_lines.append(f"✅ {username} — успішно авторизовано (профіль: {profile_name})")
                success_count += 1
                
                # Save cookies for future use
                cookies_path = os.path.join(profile_dir, "cookies.json")
                if os.path.exists(cookies_path):
                    with open(cookies_path, "r", encoding="utf-8") as f:
                        cookies = json.load(f)
                    # Update config with auth tokens if available
                    for cookie in cookies:
                        if cookie.get("name") == "ct0":
                            config["ct0"] = cookie.get("value", "")
                        elif cookie.get("name") == "auth_token":
                            config["auth_token"] = cookie.get("value", "")
                    # Save updated config
                    with open(config_path, "w", encoding="utf-8") as f:
                        json.dump(config, f, indent=2, ensure_ascii=False)
            else:
                update_profile_status(profile_name, False)
                status_lines.append(f"❌ {username} — не вдалося авторизувати")
                failed_count += 1
                
        except Exception as e:
            logging.error(f"Error processing {username}: {str(e)}")
            update_profile_status(profile_name, False)
            status_lines.append(f"❌ {username} — помилка: {str(e)[:100]}...")
            failed_count += 1
        
        # Small delay between accounts
        await asyncio.sleep(2)
    
    # Prepare final report
    total = len(accounts_data)
    success_rate = (success_count / total * 100) if total > 0 else 0
    
    summary = (
        f"📊 <b>Підсумок авторизації</b>\n"
        f"• Усього акаунтів: <b>{total}</b>\n"
        f"• Успішно: <b>{success_count}</b>\n"
        f"• Не вдалося: <b>{failed_count}</b>\n"
        f"• Успішність: <b>{success_rate:.1f}%</b>\n\n"
        f"<i>Детальний звіт нижче:</i>\n\n"
    )
    
    # Split status lines into chunks to avoid message length limit
    chunk_size = 20
    chunks = [status_lines[i:i + chunk_size] for i in range(0, len(status_lines), chunk_size)]
    
    # Send summary first
    await message.reply(summary, parse_mode='HTML')
    
    # Send status in chunks
    for chunk in chunks:
        await message.reply("\n".join(chunk))
    
    # If there are too many accounts, send as file
    if len(status_lines) > 30:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"login_results_{timestamp}.txt"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(summary + "\n\n" + "\n".join(status_lines))
        await message.reply_document(open(filename, "rb"))
        os.remove(filename)
    
    await state.clear()

class MassApiAuthState(StatesGroup):
    waiting_for_accounts = State()

class ApiAuthState(StatesGroup):
    waiting_for_login = State()
    waiting_for_password = State()
    waiting_for_mail = State()
    waiting_for_ct0 = State()
    waiting_for_auth_token = State()
    waiting_for_all_data = State()  # Додано стан для очікування всіх даних

def parse_auth_data(text: str) -> dict:
    """Парсить дані авторизації з текстового рядка"""
    data = {}
    # Прибираємо всі зайві пробіли, але зберігаємо перехід на новий рядок
    lines = [line.strip() for line in text.split('\n')]
    
    for line in lines:
        if ':' in line:
            key, value = line.split(':', 1)
            key = key.strip().lower()
            value = value.strip()
            
            if key in ['login', 'username', 'логін']:
                data['login'] = value
            elif key in ['password', 'пароль']:
                data['password'] = value
            elif key in ['mail', 'email', 'пошта']:
                data['mail'] = value
            elif key == 'ct0':
                data['ct0'] = value
            elif 'auth' in key and 'token' in key:  # Обробляємо як auth_token, так і auth token
                data['auth_token'] = value
    
    return data

@dp.message(lambda m: m.text and "API токени" in m.text)
async def start_api_auth(message: types.Message, state: FSMContext):
    """Початок процесу авторизації через API токени"""
    if not is_admin(message.from_user.id):
        return await message.answer("Доступ заборонено.")
    
    await message.answer(
        "🔑 Відправте дані для авторизації у наступному форматі (можна копіювати цей текст і заповнити):\n\n"
        "login: ваш_логін\n"
        "password: ваш_пароль\n"
        "mail: ваша_пошта\n"
        "ct0: ваш_ct0_токен\n"
        "auth_token: ваш_auth_token\n\n"
        "✏️ Приклад:\n"
        "login: 101525Mishima\n"
        "password: 6bg0Do07w9\n"
        "mail: 101525Mishima@gmail.com\n"
        "ct0: c4d8301b8c47b7331...\n"
        "auth_token: 1aaca6e689daef14026b3ee8dfdce3b042ca0d85"
    )
    await state.set_state(ApiAuthState.waiting_for_all_data)

@dp.message(ApiAuthState.waiting_for_login)
async def process_api_login(message: types.Message, state: FSMContext):
    """Обробка логіну"""
    if message.text == "/cancel":
        await state.clear()
        return await message.answer("❌ Скасовано")
    
    await state.update_data(login=message.text)
    await state.set_state(ApiAuthState.waiting_for_password)
    await message.answer(
        "🔑 Введіть пароль для акаунта:\n"
        "ℹ️ Відправте /cancel для скасування"
    )

@dp.message(ApiAuthState.waiting_for_password)
async def process_api_password(message: types.Message, state: FSMContext):
    """Обробка пароля"""
    if message.text == "/cancel":
        await state.clear()
        return await message.answer("❌ Скасовано")
    
    await state.update_data(password=message.text)
    await state.set_state(ApiAuthState.waiting_for_mail)
    await message.answer(
        "📧 Введіть електронну пошту акаунта:\n"
        "ℹ️ Відправте /cancel для скасування"
    )

@dp.message(ApiAuthState.waiting_for_mail)
async def process_api_mail(message: types.Message, state: FSMContext):
    """Обробка електронної пошти"""
    if message.text == "/cancel":
        await state.clear()
        return await message.answer("❌ Скасовано")
    
    await state.update_data(mail=message.text)
    await state.set_state(ApiAuthState.waiting_for_ct0)
    await message.answer(
        "🔑 Введіть ct0 токен (CSRF токен):\n"
        "ℹ️ Відправте /cancel для скасування"
    )

@dp.message(ApiAuthState.waiting_for_ct0)
async def process_api_ct0(message: types.Message, state: FSMContext):
    """Обробка ct0 токена"""
    if message.text == "/cancel":
        await state.clear()
        return await message.answer("❌ Скасовано")
    
    await state.update_data(ct0=message.text)
    await state.set_state(ApiAuthState.waiting_for_auth_token)
    await message.answer(
        "🔑 Введіть auth_token:\n"
        "ℹ️ Відправте /cancel для скасування"
    )

@dp.message(ApiAuthState.waiting_for_auth_token)
async def process_api_auth_token(message: types.Message, state: FSMContext):
    """Фінальний крок - обробка auth_token та спроба авторизації"""
    if message.text == "/cancel":
        await state.clear()
        return await message.answer("❌ Скасовано")
    
    # Отримуємо всі збережені дані
    data = await state.get_data()
    login = data.get('login')
    password = data.get('password')
    mail = data.get('mail')
    ct0 = data.get('ct0')
    auth_token = message.text
    
    # Очищуємо стан
    await state.clear()
    
    # Створюємо папку профілю, якщо її немає
    profile_name = f"prof_{login}"
    profile_dir = os.path.join("profiles", profile_name)
    os.makedirs(profile_dir, exist_ok=True)
    
    # Створюємо конфіг профілю
    config_path = os.path.join(profile_dir, "config.json")
    if not os.path.exists(config_path):
        with open("config_default.json", "r") as f:
            default_config = json.load(f)
        
        # Оновлюємо конфіг з даними користувача
        default_config.update({
            "username": login,
            "mail": mail,
            "ct0": ct0,
            "auth_token": auth_token,
            "enabled": True
        })
        
        with open(config_path, "w") as f:
            json.dump(default_config, f, indent=2)
    
    # Створюємо екземпляр TwitterAPI та намагаємося авторизуватися
    await message.answer("🔄 Спроба авторизації через API...")
    
    try:
        twitter_api = TwitterAPI(profile_name)
        success = await twitter_api.login_with_api_credentials(
            login=login,
            password=password,
            mail=mail,
            ct0=ct0,
            auth_token=auth_token
        )
        
        if success:
            await message.answer("✅ Успішна авторизація! Профіль створено та авторизовано.")
        else:
            await message.answer("❌ Помилка авторизації. Перевірте введені дані та спробуйте ще раз.")
    except Exception as e:
        await message.answer(f"❌ Помилка під час авторизації: {str(e)}")
    finally:
        if 'twitter_api' in locals():
            await twitter_api.close()

@dp.message(ApiAuthState.waiting_for_all_data)
async def process_all_auth_data(message: types.Message, state: FSMContext):
    """Обробляє всі дані авторизації з одного повідомлення"""
    if message.text == "/cancel":
        await state.clear()
        return await message.answer("❌ Скасовано")
    
    # Парсимо дані з повідомлення
    auth_data = parse_auth_data(message.text)
    
    # Перевіряємо наявність всіх обов'язкових полів
    required_fields = ['login', 'password', 'mail', 'ct0', 'auth_token']
    missing_fields = [field for field in required_fields if field not in auth_data]
    
    if missing_fields:
        return await message.answer(
            f"❌ Відсутні обов'язкові поля: {', '.join(missing_fields)}"
            "\n\nБудь ласка, перевірте формат даних та спробуйте ще раз."
        )
    
    # Очищуємо стан
    await state.clear()
    
    # Створюємо папку профілю, якщо її немає
    profile_name = f"prof_{auth_data['login']}"
    base_dir = os.path.abspath(os.path.dirname(__file__))
    profiles_dir = os.path.join(base_dir, "..", "profiles")
    profile_dir = os.path.join(profiles_dir, profile_name)
    
    try:
        # Логуємо шляхи для налагодження
        print(f"Base directory: {base_dir}")
        print(f"Profiles directory: {profiles_dir}")
        print(f"Profile directory: {profile_dir}")
        
        # Переконуємося, що папки існують
        os.makedirs(profiles_dir, exist_ok=True)
        os.makedirs(profile_dir, exist_ok=True)
        
        print(f"Directory created: {os.path.exists(profile_dir)}")
        
        # Шлях до конфіг файлу
        config_path = os.path.join(profile_dir, "config.json")
        print(f"Config path: {config_path}")
        
        # Створюємо базовий конфіг
        default_config = {
            "username": auth_data['login'],
            "mail": auth_data['mail'],
            "ct0": auth_data['ct0'],
            "auth_token": auth_data['auth_token'],
            "enabled": True,
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        
        # Додаємо налаштування з конфігу за замовчуванням, якщо він існує
        default_config_path = os.path.join(profiles_dir, "config_default.json")
        print(f"Default config path: {default_config_path}")
        
        if os.path.exists(default_config_path):
            print("Found default config, loading...")
            with open(default_config_path, "r", encoding='utf-8') as f:
                default_config.update(json.load(f))
        else:
            print("No default config found, using basic config")
        
        # Зберігаємо конфіг з правильним форматуванням
        print("Saving config file...")
        try:
            with open(config_path, "w", encoding='utf-8') as f:
                json.dump(default_config, f, indent=2, ensure_ascii=False)
            print("Config file saved successfully")
            
            # Перевіряємо, чи файл створено успішно
            if not os.path.exists(config_path):
                raise Exception(f"Не вдалося створити конфігураційний файл: {config_path}")
                
            print(f"Config file exists: {os.path.exists(config_path)}")
            print(f"Config file size: {os.path.getsize(config_path)} bytes")
            
        except Exception as e:
            print(f"Error saving config file: {str(e)}")
            print(f"Current working directory: {os.getcwd()}")
            print(f"Directory exists: {os.path.exists(profile_dir)}")
            print(f"Directory is writable: {os.access(profile_dir, os.W_OK)}")
            raise
        
        # Намагаємося авторизуватися
        await message.answer("🔄 Спроба авторизації через API...")
        
        try:
            # Створюємо екземпляр TwitterAPI з правильним шляхом до профілю
            twitter_api = TwitterAPI(profile_dir)  # Використовуємо повний шлях до профілю
            
            # Викликаємо метод авторизації
            success = await twitter_api.login_with_api_credentials(
                login=auth_data['login'],
                password=auth_data['password'],
                mail=auth_data['mail'],
                ct0=auth_data['ct0'],
                auth_token=auth_data['auth_token']
            )
            
            if success:
                # Оновлюємо список профілів у боті
                profiles = get_profiles()
                if profile_name not in profiles:
                    add_profile(profile_name)
                
                await message.answer(
                    "✅ Успішна авторизація!\n\n"
                    f"👤 Профіль: {auth_data['login']}\n"
                    f"📧 Пошта: {auth_data['mail']}\n"
                    "\nПрофіль успішно створено та авторизовано. Тепер ви можете використовувати його для роботи з ботом."
                )
            else:
                await message.answer(
                    "❌ Помилка автентифікації.\n\n"
                    "Можливі причини:\n"
                    "- Невірний auth_token або ct0\n"
                    "- Термін дії токенів закінчився\n"
                    "- Проблеми з підключенням до Twitter\n\n"
                    "Будь ласка, переконайтеся, що ви ввели коректні дані та спробуйте ще раз."
                )
                
        except Exception as e:
            error_msg = f"❌ Помилка під час спроби авторизації: {str(e)}"
            self.logger.error(error_msg)
            await message.answer(
                f"{error_msg}\n\n"
                "Будь ласка, спробуйте ще раз або зверніться до адміністратора."
            )
        finally:
            # Завжди закриваємо з'єднання з TwitterAPI
            if 'twitter_api' in locals():
                await twitter_api.close()
    except Exception as e:
        await message.answer(f"❌ Помилка під час обробки даних: {str(e)}")
    finally:
        if 'twitter_api' in locals():
            await twitter_api.close()
@dp.message(Command("mass_api_login"))
async def cmd_mass_api_login(message: types.Message, state: FSMContext):
    await message.answer("Відправте список акаунтів у форматі:\nlogin: ...\npassword: ...\nmail: ...\nct0: ...\nauth_token: ...\n(кожен акаунт з нового рядка або через порожній рядок)")
    await state.set_state(MassApiAuthState.waiting_for_accounts)

@dp.message(MassApiAuthState.waiting_for_accounts)
async def process_mass_api_accounts(message: types.Message, state: FSMContext):
    accounts = parse_mass_api_accounts(message.text)
    if not accounts:
        await message.answer("Не знайдено жодного валідного акаунта (має бути login + auth_token)")
        return
    await message.answer(f"Знайдено {len(accounts)} акаунтів. Починаю авторизацію...")
    for idx, acc in enumerate(accounts, 1):
        profile_name = f"prof_{acc['login']}"
        profile_path = os.path.join("profiles", profile_name)
        if not os.path.exists(profile_path):
            os.makedirs(profile_path, exist_ok=True)
        # Зберігаємо config.json
        config = {
            "username": acc.get("login"),
            "mail": acc.get("mail", ""),
            "active": True,
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        config_path = os.path.join(profile_path, "config.json")
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        api = TwitterAPI(profile_path)
        try:
            await api.login_with_auth_token(acc["auth_token"])
            # Додаємо ct0 якщо є
            if "ct0" in acc:
                cookie = {
                    'name': 'ct0',
                    'value': acc["ct0"],
                    'domain': '.twitter.com',
                    'path': '/',
                    'httpOnly': False,
                    'secure': True,
                    'sameSite': 'Lax',
                }
                await api.context.add_cookies([cookie])
                await api.page.reload()
                await api.page.wait_for_timeout(2000)
            await api.save_session()
            await api.close()
            await message.answer(f"✅ [{idx}/{len(accounts)}] {acc['login']} — авторизовано")
        except Exception as e:
            await message.answer(f"❌ [{idx}/{len(accounts)}] {acc['login']} — помилка: {e}")
    await message.answer("Масова авторизація завершена!")
    await state.clear()
