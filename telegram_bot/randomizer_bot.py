import json
import os
import random
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
import importlib.util
import datetime
import time

# Динамічно імпортуємо TwitterAPI
spec = importlib.util.spec_from_file_location("twitter_api", os.path.join(os.path.dirname(__file__), "..", "core", "twitter_api.py"))
twitter_api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(twitter_api)
TwitterAPI = twitter_api.TwitterAPI

# Додаємо імпорт функції для відсотка
import importlib.util
spec_utils = importlib.util.spec_from_file_location("utils", os.path.join(os.path.dirname(__file__), "utils.py"))
utils = importlib.util.module_from_spec(spec_utils)
spec_utils.loader.exec_module(utils)

with open("config.json", "r") as f:
    config = json.load(f)

bot = Bot(token=config["randomizer_telegram_token"])
dp = Dispatcher()

COOLDOWN_FILE = "randomizer_cooldown.json"
COOLDOWN_SECONDS = 3600  # 1 година

def load_cooldown():
    if not os.path.exists(COOLDOWN_FILE):
        return {}
    with open(COOLDOWN_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except Exception:
            return {}

def save_cooldown(data):
    with open(COOLDOWN_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def get_active_profiles():
    profiles = []
    profiles_dir = "profiles"
    if not os.path.exists(profiles_dir):
        return profiles
    for prof_dir in os.listdir(profiles_dir):
        if not prof_dir.startswith("prof_"):
            continue
        config_path = os.path.join(profiles_dir, prof_dir, "config.json")
        if os.path.exists(config_path):
            try:
                with open(config_path, "r") as f:
                    prof_conf = json.load(f)
                    # Перевіряємо чи профіль активний І увімкнений для рандомізатора
                    if prof_conf.get("active", False) and prof_conf.get("randomizer_enabled", True):
                        profiles.append(prof_dir)
            except Exception:
                continue
    return profiles

def log_action(profile, action, result, url, error=None):
    with open("randomizer_log.txt", "a", encoding="utf-8") as f:
        time = datetime.datetime.now().isoformat()
        line = f"[{time}] {profile}: {action.upper()} -> {result} | {url}"
        if error:
            line += f" | ERROR: {error}"
        f.write(line + "\n")

# === Task Queue System ===
class Task:
    def __init__(self, user_id, username, link, message_id):
        self.user_id = user_id
        self.username = username
        self.link = link
        self.message_id = message_id
        self.created_at = time.time()
        self.started_at = None
        self.finished_at = None
        self.result = None

    def duration(self):
        if self.started_at and self.finished_at:
            return self.finished_at - self.started_at
        return None

class TaskQueue:
    def __init__(self):
        self.queue = []
        self.running = False
        self.stats = []  # durations
        self.lock = asyncio.Lock()

    def avg_time(self):
        if not self.stats:
            return 0
        return sum(self.stats) / len(self.stats)

    def size(self):
        return len(self.queue)

    def position(self, user_id, message_id):
        for i, t in enumerate(self.queue):
            if t.user_id == user_id and t.message_id == message_id:
                return i + 1
        return None

    async def add_task(self, task):
        async with self.lock:
            self.queue.append(task)

    async def get_next_task(self):
        async with self.lock:
            if self.queue:
                return self.queue[0]
            return None

    async def pop_task(self):
        async with self.lock:
            if self.queue:
                return self.queue.pop(0)
            return None

    async def run_worker(self, bot):
        self.running = True
        while True:
            task = await self.get_next_task()
            if not task:
                await asyncio.sleep(1)
                continue
            task.started_at = time.time()
            try:
                await bot.send_message(task.user_id, f"🔄 Ваша задача почалась! {task.link}")
                profiles = get_active_profiles()
                if not profiles:
                    await bot.send_message(task.user_id, "❌ No active profiles available!")
                    task.result = "No active profiles"
                else:
                    percent = utils.get_randomizer_percent()
                    if percent < 100:
                        k = max(1, int(len(profiles) * percent / 100))
                        profiles = random.sample(profiles, k)
                    actions = []
                    if "/status/" in task.link:
                        likes = int(len(profiles) * 0.25) if len(profiles) > 3 else 1
                        like_profiles = random.sample(profiles, min(likes, len(profiles)))
                        for profile_name in like_profiles:
                            actions.append((profile_name, "like"))
                        for profile_name in profiles:
                            for _ in range(3):
                                actions.append((profile_name, "visit"))
                    else:
                        for profile_name in profiles:
                            for _ in range(3):
                                actions.append((profile_name, "visit"))
                    results = []
                    for profile_name, action in actions:
                        profile_path = os.path.join("profiles", profile_name)
                        api = TwitterAPI(profile_path)
                        try:
                            await api.init_browser()
                            if action == "like":
                                result = await api.like_tweet(task.link)
                            elif action == "visit":
                                result = await api.visit_profile(task.link)
                                await asyncio.sleep(random.uniform(2, 5))  # пауза між переглядами
                            elif action == "follow":
                                result = await api.follow_user(task.link)
                            else:
                                result = False
                            await api.save_session()
                            await api.close()
                            if result:
                                results.append(f"✅ {action.upper()} from {profile_name}")
                                log_action(profile_name, action, "SUCCESS", task.link)
                            else:
                                results.append(f"❌ {action.upper()} failed from {profile_name}")
                                log_action(profile_name, action, "FAIL", task.link)
                        except Exception as e:
                            results.append(f"❌ Error from {profile_name}: {e}")
                            log_action(profile_name, action, "ERROR", task.link, error=str(e))
                            try:
                                await api.close()
                            except:
                                pass
                    task.result = "\n".join(results)
                    await bot.send_message(task.user_id, f"✅ Ваша задача виконана! Результат:\n{task.result}")
            except Exception as e:
                task.result = f"❌ Error: {e}"
                await bot.send_message(task.user_id, f"❌ Ваша задача завершилась з помилкою: {e}")
            task.finished_at = time.time()
            if task.duration():
                self.stats.append(task.duration())
            await self.pop_task()
            await asyncio.sleep(1)

# === End Task Queue System ===

# Ініціалізуємо чергу та запускаємо worker
queue = TaskQueue()

# Додаємо клавіатуру з кнопкою 'Черга'
queue_keyboard = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📋 Черга")]],
    resize_keyboard=True
)

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.reply(
        "Send me a tweet or profile link, and I'll maybe like or follow it from a random account!\n\nВсі задачі виконуються по черзі. Дізнатись статус: /queue",
        reply_markup=queue_keyboard
    )

@dp.message(Command("queue"))
async def cmd_queue(message: Message):
    pos = queue.position(message.from_user.id, message.message_id)
    avg = queue.avg_time()
    size = queue.size()
    text = f"Зараз у черзі задач: {size}\nСередній час виконання: {avg:.1f} сек\n"
    if pos:
        text += f"Ваша задача у черзі під номером: {pos}\n"
        if avg:
            text += f"Орієнтовний час до виконання: {int(avg * (pos-1))} сек\n"
    else:
        text += "У вас немає задач у черзі. Надішліть посилання, щоб додати задачу!"
    await message.reply(text, reply_markup=queue_keyboard)

@dp.message()
async def handle_link(message: Message):
    text = message.text.strip()
    # Remove leading @ and spaces
    while text.startswith('@') or text.startswith(' '):
        text = text[1:]
    if not (text.startswith("http://") or text.startswith("https://")):
        await message.reply("Please send a valid Twitter/X link.", reply_markup=queue_keyboard)
        return
    # Порахувати скільки буде лайків і переглядів
    profiles = get_active_profiles()
    percent = utils.get_randomizer_percent() if 'utils' in globals() else 100
    if percent < 100:
        k = max(1, int(len(profiles) * percent / 100))
        profiles = random.sample(profiles, k)
    total = len(profiles)
    if "/status/" in text:
        likes = int(total * 0.25) if total > 3 else 1
        views = likes * 3
        if likes == 0:
            likes = 1
            views = 3
        reply = f"Буде виконано:\n❤️ Лайків: {likes}\n👁️ Переглядів: {views}"
    else:
        likes = 0
        views = total * 3
        reply = f"Буде виконано:\n👁️ Переглядів профілю: {views}"
    await message.reply(reply, reply_markup=queue_keyboard)
    # Додаємо задачу у чергу як і раніше
    task = Task(message.from_user.id, message.from_user.username, text, message.message_id)
    await queue.add_task(task)
    pos = queue.position(message.from_user.id, message.message_id)
    avg = queue.avg_time()
    size = queue.size()
    reply2 = f"✅ Задача додана у чергу!\nВаша позиція: {pos} із {size}\nСередній час виконання: {avg:.1f} сек\n"
    if avg:
        reply2 += f"Орієнтовний час до виконання: {int(avg * (pos-1))} сек\n"
    await message.reply(reply2, reply_markup=queue_keyboard)

async def main():
    print("Starting randomizer bot with queue...")
    asyncio.create_task(queue.run_worker(bot))
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main()) 