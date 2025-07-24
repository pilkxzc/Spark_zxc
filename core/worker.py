import asyncio
import json
import os
import logging
from datetime import datetime
from core.twitter_api import TwitterAPI
from telegram_bot.utils import update_task_status
import psutil

class TwitterWorker:
    def __init__(self):
        self.running = False
        self.active_task = None
        self._load_config()
        self._setup_logging()
        
    def _load_config(self):
        with open("config.json", "r") as f:
            self.config = json.load(f)
    
    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('TwitterWorker')
            
    def get_active_profiles(self):
        profiles = []
        profiles_dir = "profiles"
        
        # Create profiles directory if it doesn't exist
        if not os.path.exists(profiles_dir):
            os.makedirs(profiles_dir)
            self.logger.info(f"Created profiles directory: {profiles_dir}")
            return profiles
        
        for prof_dir in os.listdir(profiles_dir):
            if not prof_dir.startswith("prof_"):
                continue
                
            config_path = os.path.join(profiles_dir, prof_dir, "config.json")
            if os.path.exists(config_path):
                try:
                    with open(config_path, "r") as f:
                        config = json.load(f)
                        if config.get("active", False):
                            profiles.append(prof_dir)
                            self.logger.info(f"Found active profile: {prof_dir}")
                except Exception as e:
                    self.logger.error(f"Error loading profile {prof_dir}: {e}")
        
        return profiles
        
    async def execute_task(self, task, telegram_callback=None):
        self.logger.info(f"Executing task {task['task_id']}")
        profiles = self.get_active_profiles()
        if not profiles:
            self.logger.warning("No active profiles found")
            if telegram_callback:
                await telegram_callback("❌ Немає активних профілів")
            return False
            
        import random
        random.shuffle(profiles)
        
        # Set concurrency level (3 for view tasks, 1 for others)
        concurrency = 3 if task.get('type') == 'visit' else 1
        semaphore = asyncio.Semaphore(concurrency)
        
        # Get the requested count or use all profiles if not specified
        requested_count = task.get('count', len(profiles))
        
        # If view task, we'll process in chunks of 3 concurrently
        if task.get('type') == 'visit' and len(profiles) < requested_count:
            # Calculate how many full rotations we need
            rotations = (requested_count + len(profiles) - 1) // len(profiles)
            # Create a list that repeats profiles as needed
            profiles = (profiles * rotations)[:requested_count]
        elif len(profiles) > requested_count:
            # If we have more profiles than needed, take only the requested count
            profiles = profiles[:requested_count]
            
        results = []
        CHUNK_SIZE = 10  # Скільки профілів у одному повідомленні

        async def process_with_semaphore(profile_name, *args, **kwargs):
            async with semaphore:
                return await self._process_profile(profile_name, *args, **kwargs)

        async def send_progress_chunk(progress_chunk):
            if not progress_chunk:
                return
            msg = "\n".join(progress_chunk)
            if telegram_callback:
                await telegram_callback(msg)

        # Common processing for all task types
        task_type = task["type"]
        task_name = {
            "like": "лайк",
            "follow": "підписка",
            "retweet": "ретвіт",
            "visit": "перегляд",
            "comment": "коментар"
        }.get(task_type, task_type)
        
        total = len(profiles)
        successful = 0
        
        self.logger.info(f"{task_type.capitalize()} task: {total} profiles will perform the action")
        if telegram_callback:
            if task_type == 'comment' and 'comment_text' in task:
                await telegram_callback(f"💬 {total} акаунтів залишать коментар: {task['comment_text']}")
            else:
                action_text = f"{total} акаунтів "
                if task_type == 'like':
                    action_text += "поставить лайк"
                elif task_type == 'follow':
                    action_text += "підпишеться"
                elif task_type == 'retweet':
                    action_text += "здійснить ретвіт"
                elif task_type == 'visit':
                    action_text = f"🔄 {total} переглядів буде виконано (по 3 одночасно)"
                else:
                    action_text += f"виконає дію {task_type}"
                await telegram_callback(action_text)
        
        # Process profiles with concurrency
        async def process_single_profile(i, profile_name):
            nonlocal successful
            if not self.running:
                return
                
            self.logger.info(f"Processing profile {i+1}/{total}: {profile_name}")
            if telegram_callback and i % CHUNK_SIZE == 0:
                await telegram_callback(f"📋 Обробка профілів {i+1}-{min(i+CHUNK_SIZE, total)} з {total}")
            
            try:
                comment_text = None
                if task_type == 'comment':
                    if 'comment_text' in task:
                        comment_text = task['comment_text']
                    elif 'comments' in task and task['comments']:
                        comment_idx = i % len(task['comments'])
                        comment_text = task['comments'][comment_idx]
                
                result = await process_with_semaphore(profile_name, task, telegram_callback, comment_text=comment_text)
                if result:
                    successful += 1
                    self.logger.info(f"Profile {profile_name} completed task successfully")
                else:
                    self.logger.warning(f"Profile {profile_name} failed to complete task")
                
                return result
                
            except Exception as e:
                error_msg = str(e)
                self.logger.error(f"Error processing profile {profile_name}: {error_msg}")
                self._log_result(profile_name, task, False, error_msg)
                if telegram_callback and i % 5 == 0:  # Don't spam too many error messages
                    await telegram_callback(f"❌ Помилка обробки {profile_name}: {error_msg[:100]}...")
                return False
        
        # Process profiles in chunks with concurrency
        tasks = []
        for i, profile_name in enumerate(profiles):
            if not self.running:
                self.logger.info("Task execution stopped by user")
                if telegram_callback:
                    await telegram_callback("⏹ Виконання завдання зупинено")
                break
                
            # Add task to the queue
            tasks.append(process_single_profile(i, profile_name))
            
            # If we have enough tasks for a batch, process them
            if len(tasks) >= concurrency * 3:  # Process in larger batches for efficiency
                await asyncio.gather(*tasks, return_exceptions=True)
                tasks = []
        
        # Process any remaining tasks
        if tasks and self.running:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        # Final status update
        final_message = f"🎉 Завдання {task['task_id']} завершено: {successful}/{total} успішно"
        if task_type == 'visit':
            final_message = f"🎉 Виконано {successful} переглядів з {total} запланованих"
            
        self.logger.info(f"Task {task['task_id']} completed: {successful}/{total} successful")
        if telegram_callback:
            await telegram_callback(final_message)
            
        kill_extra_chromium_processes()
        return successful > 0

    async def _process_profile(self, profile_name, task, telegram_callback=None, comment_text=None):
        self.logger.info(f"=== PROCESSING PROFILE {profile_name} ===")
        self.logger.info(f"Task ID: {task['task_id']}")
        self.logger.info(f"Task type: {task['type']}")
        self.logger.info(f"Target URL: {task.get('target_url', 'N/A')}")
        
        profile_path = os.path.join("profiles", profile_name)
        self.logger.info(f"Profile path: {profile_path}")
        self.logger.info(f"Profile path exists: {os.path.exists(profile_path)}")
        
        api = TwitterAPI(profile_path)
        try:
            self.logger.info(f"Initializing browser for profile {profile_name}...")
            await api.init_browser()
            self.logger.info(f"✅ Browser initialized for profile {profile_name}")
            
            if telegram_callback:
                await telegram_callback(f"🖥 Відкриваю браузер для {profile_name}...")
            
            result = False
            self.logger.info(f"Executing task type: {task['type']}")
            
            if task["type"] == "like":
                result = await api.like_tweet(task["target_url"])
            elif task["type"] == "follow":
                result = await api.follow_user(task["target_url"])
            elif task["type"] == "retweet":
                result = await api.retweet(task["target_url"])
            elif task["type"] == "visit":
                result = await api.visit_profile(task["target_url"])
            elif task["type"] == "comment" and comment_text:
                result = await api.comment_tweet(task["target_url"], comment_text)
            elif task["type"] == "subscribe_topic":
                result = await api.subscribe_to_topic(task["target_url"])
            elif task["type"] == "subscribe_space":
                result = await api.subscribe_to_space(task["target_url"])
            else:
                self.logger.error(f"Unknown task type: {task['type']}")
                return False
            if result:
                await api.save_session()
            self._log_result(profile_name, task, result)
            if telegram_callback:
                emoji = "✅" if result else "❌"
                status = "успішно" if result else "не вдалося"
                await telegram_callback(f"{emoji} {profile_name}: {task['type']} {status}")
            return result
        except Exception as e:
            self.logger.error(f"Error processing {profile_name}: {str(e)}")
            self._log_result(profile_name, task, False, str(e))
            if telegram_callback:
                await telegram_callback(f"❌ {profile_name}: помилка - {str(e)}")
            return False
        finally:
            try:
                await api.close()
                self.logger.info(f"Browser closed for profile {profile_name}")
                if telegram_callback:
                    await telegram_callback(f"🔒 Закриваю браузер для {profile_name}")
            except Exception as e:
                self.logger.error(f"Error closing browser for {profile_name}: {e}")
            # --- Додаю: після кожного профілю закриваємо всі зайві Chromium ---
            try:
                kill_extra_chromium_processes()
            except Exception as e:
                self.logger.warning(f"Could not kill extra Chromium processes: {e}")
            
    def _log_result(self, profile_name, task, success, error=None):
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "task_id": task["task_id"],
            "type": task["type"],
            "target_url": task["target_url"],
            "success": success
        }
        
        if error:
            log_entry["error"] = error
            
        profile_dir = os.path.join("profiles", profile_name)
        if not os.path.exists(profile_dir):
            os.makedirs(profile_dir)
            
        log_path = os.path.join(profile_dir, "log.json")
        
        try:
            with open(log_path, "r") as f:
                logs = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            logs = {"logs": [], "stats": {"total_tasks": 0, "successful": 0, "failed": 0}}
            
        logs["logs"].append(log_entry)
        
        # Update statistics
        logs["stats"]["total_tasks"] += 1
        if success:
            logs["stats"]["successful"] += 1
        else:
            logs["stats"]["failed"] += 1
        
        with open(log_path, "w") as f:
            json.dump(logs, f, indent=2)
            
        self.logger.info(f"Logged result for profile {profile_name}: {success}")
            
    async def start_task(self, task_id, telegram_callback=None):
        if self.running:
            self.logger.warning("Task already running")
            return False
            
        try:
            with open("tasks/tasks.json", "r") as f:
                tasks = json.load(f)
        except FileNotFoundError:
            self.logger.error("Tasks file not found")
            return False
            
        task = next((t for t in tasks["tasks"] if t["task_id"] == task_id), None)
        if not task:
            self.logger.error(f"Task {task_id} not found")
            return False
            
        if task["status"] != "pending":
            self.logger.warning(f"Task {task_id} is not pending (status: {task['status']})")
            return False
            
        self.running = True
        self.active_task = task
        self.logger.info(f"Starting task {task_id}")
        
        try:
            # Update task status to running
            update_task_status(task_id, "running")
            
            # Створюємо callback для Telegram повідомлень
            async def telegram_message(message):
                if telegram_callback:
                    await telegram_callback(message)
            
            success = await self.execute_task(task, telegram_message)
            status = "completed" if success else "failed"
            update_task_status(task_id, status)
            self.logger.info(f"Task {task_id} {status}")
            return success
            
        except Exception as e:
            self.logger.error(f"Task {task_id} failed: {str(e)}")
            update_task_status(task_id, "failed")
            return False
        finally:
            self.running = False
            self.active_task = None
            
    def stop_task(self):
        if not self.running:
            self.logger.warning("No task running")
            return False
            
        self.running = False
        self.logger.info("Task stopped")
        if self.active_task:
            update_task_status(self.active_task["task_id"], "stopped")
        return True
        
    def get_status(self):
        return {
            "running": self.running,
            "active_task": self.active_task,
            "active_profiles": len(self.get_active_profiles())
        }

    async def open_browsers_for_profiles(self, url="https://twitter.com/login"):
        """
        Відкрити браузери для всіх активних профілів для ручної авторизації.
        """
        self.logger.info("=== OPENING BROWSERS FOR PROFILES ===")
        self.logger.info(f"Target URL: {url}")
        
        profiles = self.get_active_profiles()
        self.logger.info(f"Found {len(profiles)} active profiles: {profiles}")
        
        if not profiles:
            self.logger.warning("No active profiles found")
            return False
        
        browser_instances = []
        
        async def open_browser(profile_name):
            self.logger.info(f"=== OPENING BROWSER FOR {profile_name} ===")
            profile_path = os.path.join("profiles", profile_name)
            self.logger.info(f"Profile path: {profile_path}")
            self.logger.info(f"Profile path exists: {os.path.exists(profile_path)}")
            
            api = TwitterAPI(profile_path)
            try:
                self.logger.info(f"Initializing browser for {profile_name}...")
                await api.init_browser()
                self.logger.info(f"✅ Browser initialized for profile {profile_name}")
                
                self.logger.info(f"Navigating to {url} for {profile_name}...")
                await api.page.goto(url)
                self.logger.info(f"✅ Browser ready for profile {profile_name}. Close window manually when done.")
                browser_instances.append((profile_name, api))
                
            except Exception as e:
                self.logger.error(f"❌ Error opening browser for {profile_name}: {e}")
                self.logger.error(f"Error type: {type(e)}")
                import traceback
                self.logger.error(f"Traceback: {traceback.format_exc()}")
        
        # Відкриваємо браузери паралельно
        tasks = [open_browser(profile) for profile in profiles]
        await asyncio.gather(*tasks)
        
        if not browser_instances:
            self.logger.warning("No browsers were opened successfully")
            return False
        
        # Чекаємо, поки користувач закриє всі вікна
        self.logger.info(f"Opened {len(browser_instances)} browsers. Close them manually when done with login.")
        
        try:
            # Чекаємо, поки всі браузери будуть закриті
            while browser_instances:
                # Перевіряємо, які браузери ще відкриті
                still_open = []
                for profile_name, api in browser_instances:
                    try:
                        # Перевіряємо, чи браузер ще працює
                        if api.browser.is_connected():
                            still_open.append((profile_name, api))
                        else:
                            # Браузер закрито, зберігаємо сесію
                            await api.save_session()
                            self.logger.info(f"Browser closed for {profile_name}, session saved")
                    except Exception:
                        # Браузер закрито, зберігаємо сесію
                        try:
                            await api.save_session()
                            self.logger.info(f"Browser closed for {profile_name}, session saved")
                        except Exception as e:
                            self.logger.error(f"Error saving session for {profile_name}: {e}")
                
                browser_instances = still_open
                
                if browser_instances:
                    # Чекаємо 2 секунди перед наступною перевіркою
                    await asyncio.sleep(0.1)
                else:
                    break
                    
        except KeyboardInterrupt:
            self.logger.info("Interrupted by user")
        finally:
            # Закриваємо всі браузери, які ще відкриті
            for profile_name, api in browser_instances:
                try:
                    await api.save_session()
                    await api.close()
                    self.logger.info(f"Browser closed for {profile_name}, session saved")
                except Exception as e:
                    self.logger.error(f"Error closing browser for {profile_name}: {e}")
        
        self.logger.info("All browsers closed.")
        return True

def kill_extra_chromium_processes():
    """Залишає тільки 1 процес chromium/chrome, всі інші завершує."""
    # Збираємо всі процеси chromium/chrome
    chrome_names = ["chrome.exe", "chromium.exe", "msedge.exe"]
    chrome_procs = [p for p in psutil.process_iter(['pid', 'name']) if p.info['name'] and p.info['name'].lower() in chrome_names]
    # Якщо більше 1 — залишаємо найстаріший, решту kill
    if len(chrome_procs) > 1:
        chrome_procs.sort(key=lambda p: p.create_time())
        for proc in chrome_procs[1:]:
            try:
                proc.kill()
            except Exception:
                pass

async def check_profiles_auth():
    """
    Відкриває всі профілі по черзі, перевіряє чи вони авторизовані у Twitter.
    Якщо профіль не авторизований — виводить його назву у консоль.
    """
    import os
    import logging
    
    # Налаштовуємо логування
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('auth_check.log', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    logger = logging.getLogger('AuthCheck')
    
    logger.info("=== AUTH CHECK START ===")
    
    profiles_dir = "profiles"
    logger.info(f"Profiles directory: {profiles_dir}")
    logger.info(f"Profiles directory exists: {os.path.exists(profiles_dir)}")
    
    if not os.path.exists(profiles_dir):
        logger.error("profiles/ directory not found!")
        return
    
    profiles = [d for d in os.listdir(profiles_dir) if d.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, d))]
    logger.info(f"Found {len(profiles)} profiles: {profiles}")
    
    if not profiles:
        logger.error("No profiles found!")
        return
    
    total = len(profiles)
    authorized_count = 0
    unauthorized_count = 0
    error_count = 0
    
    for i, profile_name in enumerate(sorted(profiles)):
        left = total - (i + 1)
        logger.info(f"=== CHECKING PROFILE {i+1}/{total}: {profile_name} ===")
        logger.info(f"Profile path: {os.path.join(profiles_dir, profile_name)}")
        
        profile_path = os.path.join(profiles_dir, profile_name)
        api = TwitterAPI(profile_path)
        
        try:
            logger.info(f"Initializing browser for {profile_name}...")
            await api.init_browser()
            logger.info(f"Browser initialized for {profile_name}")
            
            logger.info(f"Checking auth status for {profile_name}...")
            is_auth = await api.check_auth_status()
            
            if is_auth:
                logger.info(f"✅ AUTHORIZED: {profile_name}")
                authorized_count += 1
            else:
                logger.warning(f"❌ NOT AUTHORIZED: {profile_name}")
                unauthorized_count += 1
                
        except Exception as e:
            logger.error(f"❌ ERROR with {profile_name}: {e}")
            logger.error(f"Error type: {type(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            error_count += 1
            
        finally:
            try:
                await api.close()
                logger.info(f"Browser closed for {profile_name}")
            except Exception as e:
                logger.error(f"Error closing browser for {profile_name}: {e}")
    
    logger.info("=== AUTH CHECK SUMMARY ===")
    logger.info(f"Total profiles: {total}")
    logger.info(f"Authorized: {authorized_count}")
    logger.info(f"Unauthorized: {unauthorized_count}")
    logger.info(f"Errors: {error_count}")
    logger.info("=== AUTH CHECK END ===")
    
    print(f"Auth check completed. Check auth_check.log for details.")
    print(f"Authorized: {authorized_count}/{total}")
    print(f"Unauthorized: {unauthorized_count}/{total}")
    print(f"Errors: {error_count}/{total}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "check_auth":
        asyncio.run(check_profiles_auth())
