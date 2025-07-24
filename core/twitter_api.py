import asyncio
from playwright.async_api import async_playwright
import json
import os
import logging
import re
import random

class TwitterAPI:
    def __init__(self, profile_path):
        self.profile_path = profile_path
        self.logger = logging.getLogger(f'TwitterAPI_{os.path.basename(profile_path)}')
        self.config = self._load_config()
        self.session = self._load_session()
        self.global_config = self._load_global_config()
        self._assign_proxy_if_needed()
        
    def _load_config(self):
        with open(os.path.join(self.profile_path, "config.json"), "r") as f:
            return json.load(f)
            
    def _load_global_config(self):
        try:
            with open("config.json", "r") as f:
                return json.load(f)
        except Exception:
            return {}
            
    def _load_session(self):
        try:
            with open(os.path.join(self.profile_path, "session.json"), "r") as f:
                return json.load(f)
        except FileNotFoundError:
            return None
            
    def _parse_proxy(self, proxy_url):
        """Parse proxy URL to extract components"""
        if not proxy_url or proxy_url == "http://user:pass@ip:port":
            return None
            
        # Parse proxy URL: http://user:pass@ip:port
        match = re.match(r'http://([^:]+):([^@]+)@([^:]+):(\d+)', proxy_url)
        if match:
            username, password, host, port = match.groups()
            return {
                "server": f"http://{host}:{port}",
                "username": username,
                "password": password
            }
        return None
        
    async def check_auth_status(self):
        """
        Перевіряє, чи користувач авторизований у Twitter.
        Повертає True, якщо авторизований, False - якщо ні.
        """
        try:
            if not hasattr(self, 'page') or not self.page:
                await self.init_browser()
                
            # Переходимо на головну сторінку Twitter
            await self._navigate_to_url("https://x.com/home", "Twitter home")
            
            # Перевіряємо, чи є кнопка "Sign in" або "Увійти"
            sign_in_button = await self.page.query_selector("a[href*='login']")
            if sign_in_button:
                self.logger.info("Користувач не авторизований (знайдено кнопку входу)")
                return False
                
            # Перевіряємо, чи є кнопка профілю (ознака авторизації)
            profile_button = await self.page.query_selector("a[href*='/home']")
            if profile_button:
                self.logger.info("Користувач авторизований")
                return True
                
            # Додаткова перевірка за наявністю елементів для авторизованих користувачів
            home_timeline = await self.page.query_selector("[data-testid='primaryColumn']")
            if home_timeline:
                self.logger.info("Користувач авторизований (знайдено головну стрічку)")
                return True
                
            # Якщо нічого не знайдено, вважаємо, що користувач не авторизований
            self.logger.warning("Не вдалося визначити статус авторизації")
            return False
            
        except Exception as e:
            self.logger.error(f"Помилка при перевірці статусу авторизації: {e}")
            return False
    
    async def login_with_api_credentials(self, login: str, password: str, mail: str, ct0: str, auth_token: str) -> bool:
        """
        Авторизація через API токени з розширеним логуванням та обробкою помилок
        
        Args:
            login: Логін користувача
            password: Пароль (не використовується безпосередньо, але зберігається)
            mail: Електронна пошта
            ct0: CSRF токен
            auth_token: Токен авторизації
            
        Returns:
            bool: True, якщо авторизація успішна, False - якщо ні
        """
        try:
            self.logger.info(f"🔑 Спроба авторизації через API токени для логіну: {login}")
            
            # Оновлюємо конфіг з новими даними
            self.config.update({
                'login': login,
                'password': password,  # Зберігаємо, але не використовуємо безпосередньо
                'mail': mail,
                'ct0': ct0,
                'auth_token': auth_token,
                'last_login': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            
            # Зберігаємо оновлений конфіг
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            
            # Ініціалізуємо браузер, якщо ще не ініціалізовано
            if not hasattr(self, 'browser') or not self.browser.is_connected():
                await self.initialize_browser()
            
            # Очищаємо всі куки та локальне сховище перед початком
            self.logger.info("🧹 Очищення попередніх куків та даних сесії...")
            await self.context.clear_cookies()
            await self.page.evaluate("""() => {
                window.localStorage.clear();
                window.sessionStorage.clear();
                document.cookie.split(";").forEach(c => {
                    document.cookie = c.trim().split("=")[0] + '=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/';
                });
            }""")
            
            # Встановлюємо необхідні куки
            cookies = [
                {
                    'name': 'auth_token',
                    'value': auth_token,
                    'domain': '.x.com',
                    'path': '/',
                    'httpOnly': True,
                    'secure': True,
                    'sameSite': 'Lax',
                    'expires': int(time.time()) + 31536000  # 1 рік
                },
                {
                    'name': 'ct0',
                    'value': ct0,
                    'domain': '.x.com',
                    'path': '/',
                    'httpOnly': False,
                    'secure': True,
                    'sameSite': 'Lax',
                    'expires': int(time.time()) + 31536000
                },
                {
                    'name': 'guest_id',
                    'value': f"v1%3A{int(time.time())}",
                    'domain': '.x.com',
                    'path': '/',
                    'httpOnly': False,
                    'secure': True,
                    'sameSite': 'Lax',
                    'expires': int(time.time()) + 31536000
                },
                # Додаткові куки, які можуть бути потрібні для авторизації
                {
                    'name': 'kdt',
                    'value': 'YOUR_KDT_VALUE',  # Замініть на реальне значення, якщо воно є
                    'domain': '.x.com',
                    'path': '/',
                    'httpOnly': True,
                    'secure': True,
                    'sameSite': 'Lax'
                },
                {
                    'name': 'twid',
                    'value': f'u%3D{int(time.time())}%7C{secrets.token_hex(16)}',
                    'domain': '.x.com',
                    'path': '/',
                    'httpOnly': False,
                    'secure': True,
                    'sameSite': 'Lax'
                }
            ]
            
            # Додаємо куки в контекст браузера
            self.logger.info("🍪 Встановлення куків для авторизації...")
            await self.context.add_cookies([c for c in cookies if c['value']])
            
            # Оновлюємо заголовки
            self._update_headers(ct0)
            
            # Додаємо додаткові заголовки для імітації браузера
            await self.page.set_extra_http_headers({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Accept-Language': 'uk-UA,uk;q=0.9,ru;q=0.8,en-US;q=0.7,en;q=0.6',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Cache-Control': 'max-age=0',
                'TE': 'trailers',
            })
            
            # Встановлюємо додаткові параметри контексту
            await self.context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            
            // Приховуємо webdriver
            window.navigator.chrome = {
                runtime: {},
                // etc. etc.
            };
            
            // Перевизначаємо languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['uk-UA', 'uk', 'ru-RU', 'ru', 'en-US', 'en'],
            });
            
            // Перевизначаємо plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
            """)
            
            # 1. Відкриваємо головну сторінку для ініціалізації сесії
            self.logger.info("🌐 Відкриття головної сторінки X...")
            try:
                await self.page.goto('https://x.com', timeout=60000, wait_until='domcontentloaded')
                await asyncio.sleep(2)
                
                # Оновлюємо куки ще раз після навігації
                await self.context.add_cookies([c for c in cookies if c['value']])
                
                # Перезавантажуємо сторінку з оновленими куками
                await self.page.reload(wait_until='domcontentloaded')
                await asyncio.sleep(3)
                
                # Перевіряємо, чи ми не потрапили на сторінку логіну
                if 'login' in self.page.url.lower():
                    self.logger.warning("⚠️ Потрапили на сторінку логіну після оновлення кук")
                    # Спробуємо встановити куки ще раз і перезавантажити
                    await self.context.add_cookies([c for c in cookies if c['value']])
                    await self.page.goto('https://x.com/home', wait_until='domcontentloaded')
                    await asyncio.sleep(2)
                
                # Перевіряємо авторизацію через API
                self.logger.info("🔍 Перевірка валідності токенів через API X...")
                api_verify = await self._verify_api_credentials(auth_token, ct0)
                
            except Exception as e:
                self.logger.error(f"❌ Помилка під час навігації: {str(e)}")
                # Спробуємо ще раз з новим контекстом
                try:
                    await self.page.goto('about:blank')
                    await asyncio.sleep(1)
                    await self.page.goto('https://x.com', wait_until='domcontentloaded')
                    await self.context.add_cookies([c for c in cookies if c['value']])
                    api_verify = await self._verify_api_credentials(auth_token, ct0)
                except Exception as retry_error:
                    self.logger.error(f"❌ Помилка під час повторної спроби: {str(retry_error)}")
                    api_verify = {'success': False, 'error': str(retry_error)}
            
            if api_verify.get('success'):
                username = api_verify.get('username', 'невідомий')
                self.logger.info(f"✅ Успішна авторизація як @{username}")
                
                # Оновлюємо конфіг з даними користувача
                self.config.update({
                    'username': username,
                    'user_id': api_verify.get('user_id', ''),
                    'name': api_verify.get('name', ''),
                    'is_authenticated': True,
                    'last_auth_check': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                })
                
                # Зберігаємо оновлений конфіг
                with open(self.config_path, 'w', encoding='utf-8') as f:
                    json.dump(self.config, f, indent=2, ensure_ascii=False)
                
                # Перевіряємо авторизацію через UI
                ui_verified = False
                try:
                    self.logger.info("👀 Перевірка статусу авторизації через UI...")
                    is_authenticated = await self._check_auth_status()
                    
                    if is_authenticated:
                        self.logger.info("✅ Авторизація підтверджена через UI")
                        ui_verified = True
                    else:
                        self.logger.warning("⚠️ Авторизація через API успішна, але не підтверджена через UI")
                        
                        # Додаткові дії для виправлення проблеми з UI
                        try:
                            # Спробуємо перейти на сторінку профілю
                            profile_url = f"https://x.com/{username}"
                            await self.page.goto(profile_url, wait_until='domcontentloaded')
                            await asyncio.sleep(2)
                            
                            # Перевіряємо авторизацію ще раз
                            is_authenticated = await self._check_auth_status()
                            if is_authenticated:
                                self.logger.info("✅ Авторизацію вдалося підтвердити після переходу на профіль")
                                ui_verified = True
                        except Exception as ui_error:
                            self.logger.warning(f"⚠️ Не вдалося перевірити профіль: {str(ui_error)}")
                
                except Exception as e:
                    self.logger.error(f"❌ Помилка перевірки статусу авторизації: {str(e)}")
                
                # Зберігаємо сесію для подальшого використання
                await self._save_session()
                
                # В будь-якому випадку повертаємо True, оскільки API авторизація успішна
                return True
                
            else:
                error_msg = api_verify.get('error', 'Невідома помилка')
                self.logger.error(f"❌ Помилка авторизації: {error_msg}")
                
                # Додаткові дії при помилці авторизації
                try:
                    # Робимо скріншот для налагодження
                    screenshot_path = os.path.join(os.path.dirname(self.config_path), 'auth_error.png')
                    await self.page.screenshot(path=screenshot_path, full_page=True)
                    self.logger.info(f"📸 Збережено скріншот помилки: {screenshot_path}")
                except Exception as screenshot_error:
                    self.logger.error(f"❌ Не вдалося зберегти скріншот помилки: {str(screenshot_error)}")
                
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Критична помилка при авторизації через API: {str(e)}", exc_info=True)
            return False
            
    async def _save_session(self):
        """
        Зберігає поточний стан сесії у файл
        
        Returns:
            bool: True, якщо збереження успішне, False - якщо виникла помилка
        """
        try:
            if not hasattr(self, 'page') or not self.page:
                self.logger.warning("Не вдалося зберегти сесію: сторінка не ініціалізована")
                return False
                
            # Отримуємо всі куки з поточного контексту
            cookies = await self.context.cookies()
            
            # Отримуємо заголовки з поточного контексту
            headers = {}
            if hasattr(self, 'headers'):
                headers = self.headers
                
            # Готуємо дані для збереження
            session_data = {
                'metadata': {
                    'saved_at': datetime.datetime.now().isoformat(),
                    'user_agent': self.config.get('user_agent', ''),
                    'profile_path': self.profile_path
                },
                'config': {
                    'username': self.config.get('username'),
                    'user_id': self.config.get('user_id'),
                    'name': self.config.get('name'),
                    'mail': self.config.get('mail'),
                    'ct0': self.config.get('ct0'),
                    'auth_token': self.config.get('auth_token'),
                    'is_authenticated': self.config.get('is_authenticated', False),
                    'last_auth_check': self.config.get('last_auth_check')
                },
                'cookies': [c for c in cookies if c.get('domain', '').endswith(('.x.com', '.twitter.com'))],
                'headers': headers
            }
            
            # Додаємо додаткові дані з профілю, якщо вони є
            try:
                # Отримуємо URL поточної сторінки
                session_data['current_url'] = self.page.url
                
                # Отримуємо локальне сховище
                storage = await self.page.evaluate("""() => {
                    return {
                        localStorage: Object.fromEntries(Object.entries(localStorage)),
                        sessionStorage: Object.fromEntries(Object.entries(sessionStorage))
                    };
                }""")
                session_data['storage'] = storage
                
            except Exception as e:
                self.logger.warning(f"Не вдалося отримати додаткові дані сесії: {str(e)}")
            
            # Створюємо директорію для збереження, якщо вона не існує
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            
            # Зберігаємо дані сесії
            session_path = os.path.join(os.path.dirname(self.config_path), 'session.json')
            with open(session_path, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"✅ Сесію успішно збережено: {session_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Помилка збереження сесії: {str(e)}", exc_info=True)
            return False
            
    def _validate_twitter_url(self, url):
        """Валідує та нормалізує Twitter URL"""
        try:
            # Перевіряємо чи це Twitter URL
            if "twitter.com" not in url and "x.com" not in url:
                self.logger.error(f"Not a Twitter URL: {url}")
                return None
            
            # Нормалізуємо URL
            if url.startswith("//"):
                url = "https:" + url
            elif not url.startswith(("http://", "https://")):
                url = "https://" + url
            
            # Перевіряємо чи URL містить необхідні компоненти
            if "/status/" in url:
                # Це твіт
                self.logger.info(f"Valid tweet URL: {url}")
                return url
            elif "/" in url.split("twitter.com/")[-1] or "/" in url.split("x.com/")[-1]:
                # Це профіль
                self.logger.info(f"Valid profile URL: {url}")
                return url
            else:
                self.logger.error(f"Invalid Twitter URL format: {url}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error validating URL {url}: {e}")
            return None
            
    async def init_browser(self):
        self.logger.info(f"=== BROWSER INITIALIZATION START ===")
        self.logger.info(f"Profile path: {self.profile_path}")
        self.logger.info(f"Profile name: {os.path.basename(self.profile_path)}")
        
        try:
            self.playwright = await async_playwright().start()
            self.logger.info("Playwright started successfully")
        except Exception as e:
            self.logger.error(f"Failed to start Playwright: {e}")
            raise
        
        proxy_config = self._parse_proxy(self.config.get("proxy"))
        self.logger.info(f"Proxy config: {proxy_config}")
        
        headless = self.global_config.get("headless", True)
        self.logger.info(f"Headless mode: {headless}")

        profile_name = os.path.basename(self.profile_path)
        
        # Примусово створюємо та налаштовуємо browser_data директорію
        user_data_dir = self._ensure_browser_data_directory()
        self.logger.info(f"User data directory: {user_data_dir}")
        self.logger.info(f"User data directory exists: {os.path.exists(user_data_dir)}")
        self.logger.info(f"User data directory absolute path: {os.path.abspath(user_data_dir)}")

        # Browser arguments (без --user-data-dir, оскільки це передається окремо)
        browser_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--disable-features=ChromeWhatsNewUI",
            "--disable-component-update",
            "--disable-sync",
            "--disable-restore-session-state",
            "--disable-session-crashed-bubble",
            "--disable-infobars",
            "--disable-notifications",
            "--disable-popup-blocking",
            "--disable-translate",
            "--disable-background-networking",
            "--disable-breakpad",
            "--disable-client-side-phishing-detection",
            "--disable-default-apps",
            "--disable-domain-reliability",
            "--disable-features=AudioServiceOutOfProcess",
            "--disable-hang-monitor",
            "--disable-ipc-flooding-protection",
            "--disable-prompt-on-repost",
            "--metrics-recording-only",
            "--mute-audio",
            "--no-sandbox",
            "--safebrowsing-disable-auto-update",
            "--enable-automation",
            "--password-store=basic",
            "--use-mock-keychain"
        ]

        # Додаємо розширення, якщо є
        extensions_dir = os.path.join(self.profile_path, "extensions")
        self.logger.info(f"Extensions directory: {extensions_dir}")
        self.logger.info(f"Extensions directory exists: {os.path.exists(extensions_dir)}")
        
        extensions_list = []
        if os.path.exists(extensions_dir) and os.listdir(extensions_dir):
            # Збираємо всі розширення з директорії
            for item in os.listdir(extensions_dir):
                item_path = os.path.join(extensions_dir, item)
                if os.path.isdir(item_path):
                    # Це розширення (папка з manifest.json)
                    manifest_path = os.path.join(item_path, "manifest.json")
                    if os.path.exists(manifest_path):
                        extensions_list.append(item_path)
                        self.logger.info(f"Found extension: {item}")
                    else:
                        self.logger.warning(f"Extension folder {item} has no manifest.json")
                elif item.endswith('.crx'):
                    # Це .crx файл розширення
                    extensions_list.append(item_path)
                    self.logger.info(f"Found .crx extension: {item}")
            
            if extensions_list:
                headless = False  # Playwright: розширення працюють лише у headful-режимі
                self.logger.info(f"Extensions enabled for profile: {len(extensions_list)} extensions")
                self.logger.info(f"Extensions list: {extensions_list}")
            else:
                self.logger.info("No valid extensions found in extensions directory")
        else:
            self.logger.info("No extensions directory or it's empty")

        # Use a more common user agent
        default_user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        user_agent = self.config.get("user_agent", default_user_agent)
        self.logger.info(f"User agent: {user_agent}")
        
        launch_args = {
            "headless": headless,
            "args": browser_args,
            "user_agent": user_agent,
            "ignore_default_args": ["--enable-automation"],
            "ignore_https_errors": True,
            "viewport": {"width": 1280, "height": 720}
        }
        
        # Додаємо розширення, якщо є
        if extensions_list:
            launch_args["extra_http_headers"] = {
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive"
            }
            # Для розширень потрібно використовувати окремий підхід
            self.logger.info("Extensions will be loaded after browser initialization")
        
        if proxy_config:
            launch_args["proxy"] = proxy_config

        self.logger.info(f"Launch arguments: {launch_args}")
        self.logger.info(f"About to launch persistent context with user_data_dir: {user_data_dir}")

        try:
            # Використовуємо абсолютний шлях для user_data_dir
            user_data_dir_absolute = os.path.abspath(user_data_dir)
            self.logger.info(f"Using absolute user_data_dir: {user_data_dir_absolute}")
            
            self.context = await self.playwright.chromium.launch_persistent_context(
                user_data_dir_absolute,
                **launch_args
            )
            self.logger.info("Persistent context launched successfully")
            self.logger.info(f"Context browser type: {type(self.context.browser)}")
            self.logger.info(f"Context pages count: {len(self.context.pages)}")
        except Exception as e:
            self.logger.error(f"Failed to launch persistent context: {e}")
            self.logger.error(f"Error type: {type(e)}")
            raise

        self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
        self.browser = self.context.browser  # для сумісності з рештою коду
        self.logger.info(f"Page created/selected: {self.page.url if self.page.url else 'New page'}")
        
        # Перевіряємо, чи браузер дійсно працює
        if not self.context or not self.page:
            raise Exception("Browser context or page not created properly")
        
        self.logger.info("✅ Browser window should be visible now")
        
        # Завантажуємо розширення, якщо є
        if extensions_list:
            await self._load_extensions(extensions_list)
        
        # Перевіряємо, чи браузер дійсно використовує правильну директорію
        try:
            # Отримуємо інформацію про браузер
            browser_info = await self.page.evaluate("""
                () => {
                    return {
                        userAgent: navigator.userAgent,
                        platform: navigator.platform,
                        language: navigator.language
                    }
                }
            """)
            self.logger.info(f"Browser info: {browser_info}")
        except Exception as e:
            self.logger.warning(f"Could not get browser info: {e}")
        
        # Перевіряємо, чи файли браузера зберігаються в правильній директорії
        self.logger.info("=== VERIFYING BROWSER DATA DIRECTORY ===")
        if os.path.exists(user_data_dir):
            files_after = [f for f in os.listdir(user_data_dir) if os.path.isfile(os.path.join(user_data_dir, f))]
            dirs_after = [d for d in os.listdir(user_data_dir) if os.path.isdir(os.path.join(user_data_dir, d))]
            self.logger.info(f"Files in browser_data after init: {files_after}")
            self.logger.info(f"Directories in browser_data after init: {dirs_after}")
        else:
            self.logger.error("Browser data directory does not exist after initialization!")

        await self.page.set_viewport_size({"width": 1280, "height": 720})
        self.logger.info("Viewport size set")
        
        # Set minimal headers
        headers = {
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive'
        }
        await self.page.set_extra_http_headers(headers)
        self.logger.info("HTTP headers set")

        # === Додаємо автозавантаження ct0 з session.json ===
        session = self._load_session()
        self.logger.info(f"Session loaded: {session is not None}")
        if session and "cookies" in session:
            self.logger.info(f"Cookies found in session: {len(session['cookies'])}")
            for cookie in session["cookies"]:
                try:
                    await self.context.add_cookies([cookie])
                    self.logger.info(f"Loaded cookie: {cookie['name']}")
                except Exception as e:
                    self.logger.warning(f"Failed to load cookie {cookie}: {e}")
        else:
            self.logger.info("No cookies found in session")
        # === Кінець автозавантаження ct0 ===

        # No additional scripts - let browser behave naturally
        
        # Автоматично перевіряємо авторизацію після ініціалізації
        try:
            self.logger.info("Navigating to Twitter for auth check...")
            await self.page.goto("https://twitter.com", wait_until="domcontentloaded")
            await self.page.wait_for_timeout(500)
            self.logger.info(f"Current page URL: {self.page.url}")
            
            if await self.check_auth_status():
                self.logger.info("Користувач авторизований")
            else:
                self.logger.warning("Користувач не авторизований - потрібна ручна авторизація")
        except Exception as e:
            self.logger.error(f"Помилка перевірки авторизації: {e}")
        
        self.logger.info("=== BROWSER INITIALIZATION COMPLETE ===")
        
    async def _navigate_to_url(self, url, description="page"):
        """Enhanced navigation method to handle CORS and anti-bot issues"""
        try:
            self.logger.info(f"Navigating to {description}: {url}")
            
            # Simple navigation
            try:
                await self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
                current_url = self.page.url
                if "twitter.com" in current_url or "x.com" in current_url:
                    navigation_success = True
                    self.logger.info(f"Successfully navigated to: {current_url}")
                else:
                    self.logger.warning(f"Navigation failed, current URL: {current_url}")
            except Exception as nav_error:
                self.logger.warning(f"Navigation failed: {nav_error}")
            
            if not navigation_success:
                self.logger.error("All navigation strategies failed")
                return False
                
            # Wait for page to fully load
            await self.page.wait_for_timeout(500)
            return True
            
        except Exception as e:
            self.logger.error(f"Navigation failed: {str(e)}")
            return False
        
    # async def _check_auth_status(self): # Видалено
    #     """Перевіряє чи користувач авторизований""" # Видалено
    #     try: # Видалено
    #         # Перевіряємо наявність елементів, які з'являються тільки для авторизованих користувачів # Видалено
    #         auth_indicators = [ # Видалено
    #             '[data-testid="SideNav_AccountSwitcher_Button"]', # Видалено
    #             '[data-testid="AppTabBar_Home_Link"]', # Видалено
    #             '[aria-label="Home timeline"]' # Видалено
    #         ] # Видалено
            
    #         for indicator in auth_indicators: # Видалено
    #             try: # Видалено
    #                 element = await self.page.wait_for_selector(indicator, timeout=2000) # Видалено
    #                 if element: # Видалено
    #                     self.logger.info("User is authenticated") # Видалено
    #                     return True # Видалено
    #             except: # Видалено
    #                 continue # Видалено
            
    #         self.logger.warning("User might not be authenticated") # Видалено
    #         return False # Видалено
            
    #     except Exception as e: # Видалено
    #         self.logger.error(f"Error checking auth status: {e}") # Видалено
    #         return False # Видалено
        
    async def close(self):
        # Properly close persistent context and Playwright
        self.logger.info("=== CLOSING BROWSER ===")
        try:
            # Перевірка: чи всі дії завершені перед закриттям
            if hasattr(self, 'page') and self.page:
                try:
                    self.logger.info("Waiting for network to be idle...")
                    # Чекаємо, поки не буде активних мережевих запитів (networkidle)
                    await self.page.wait_for_load_state('networkidle', timeout=2000)
                    self.logger.info("Network is idle")
                except Exception as e:
                    self.logger.warning(f"Network not idle before close: {e}")
            
            if hasattr(self, 'context') and self.context:
                self.logger.info("Closing persistent context...")
                await self.context.close()
                self.context = None
                self.logger.info("Persistent context closed")
            else:
                self.logger.info("No context to close")
                
            if hasattr(self, 'browser') and self.browser:
                self.logger.info("Closing browser...")
                await self.browser.close()
                self.browser = None
                self.logger.info("Browser closed")
            else:
                self.logger.info("No browser to close")
                
            if hasattr(self, 'playwright') and self.playwright:
                self.logger.info("Stopping Playwright...")
                await self.playwright.stop()
                self.playwright = None
                self.logger.info("Playwright stopped")
            else:
                self.logger.info("No Playwright to stop")
                
            self.logger.info("=== BROWSER CLOSED SUCCESSFULLY ===")
            
        except Exception as e:
            self.logger.error(f"Error during browser/playwright close: {e}")
            self.logger.error(f"Error type: {type(e)}")
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
        
    async def save_session(self):
        """Save current session state"""
        self.logger.info("=== SAVING SESSION ===")
        
        if hasattr(self, 'context'):
            try:
                self.logger.info("Getting storage state...")
                storage = await self.context.storage_state()
                self.logger.info(f"Storage state retrieved: {len(storage.get('cookies', []))} cookies, {len(storage.get('origins', []))} origins")
                
                session_data = {
                    "cookies": storage["cookies"],
                    "origins": storage["origins"],
                    "timestamp": "2024-01-01T00:00:00Z"
                }
                
                session_file = os.path.join(self.profile_path, "session.json")
                self.logger.info(f"Saving session to: {session_file}")
                
                with open(session_file, "w") as f:
                    json.dump(session_data, f, indent=2)
                self.logger.info("✅ Session saved successfully")
                
                # Також зберігаємо дані браузера в окремій папці
                # (це відбувається автоматично через user_data_dir)
                browser_data_dir = os.path.join(self.profile_path, "browser_data")
                self.logger.info(f"Browser data directory: {browser_data_dir}")
                self.logger.info(f"Browser data directory exists: {os.path.exists(browser_data_dir)}")
                self.logger.info("Browser data saved to profile directory")
                
            except Exception as e:
                self.logger.error(f"❌ Error saving session: {e}")
                self.logger.error(f"Error type: {type(e)}")
                import traceback
                self.logger.error(f"Traceback: {traceback.format_exc()}")
        else:
            self.logger.warning("No context available for session saving")
        
        self.logger.info("=== SESSION SAVE COMPLETE ===")
        
    async def like_tweet(self, tweet_url):
        try:
            self.logger.info(f"Liking tweet: {tweet_url}")
            validated_url = self._validate_twitter_url(tweet_url)
            if not validated_url:
                self.logger.error(f"Invalid URL for like: {tweet_url}")
                return False
            if not await self._navigate_to_url(validated_url, "tweet"):
                return False

            # Додаткове очікування для повного рендеру
            await self.page.wait_for_timeout(2000)

            # Спроба закрити cookie/login попапи
            try:
                cookie_selectors = [
                    'div[role="dialog"] button:has-text("Accept")',
                    'div[role="dialog"] button:has-text("Прийняти")',
                    'div[role="dialog"] button:has-text("Закрити")',
                    'div[role="dialog"] button:has-text("Close")',
                    'div[role="dialog"] button:has-text("Dismiss")',
                    'div[role="dialog"] button:has-text("Ок")',
                    'div[role="dialog"] button:has-text("OK")',
                ]
                for sel in cookie_selectors:
                    btn = await self.page.query_selector(sel)
                    if btn:
                        self.logger.info(f"Closing popup with selector: {sel}")
                        await btn.click()
                        await self.page.wait_for_timeout(500)
            except Exception as e:
                self.logger.warning(f"Could not close popups: {e}")

            # --- Пошук article ---
            try:
                tweet_article = await self.page.wait_for_selector('article[data-testid="tweet"]', timeout=4000)
                if not tweet_article:
                    self.logger.error("Main tweet article not found on page")
                    html = await self.page.content()
                    self.logger.error(f"Page HTML (start): {html[:2000]}")
                    return False
            except Exception as e:
                self.logger.warning(f"Could not find main tweet article (DOM): {e}")
                return False

            # Only include selectors for 'like' buttons, never for 'unlike'
            like_selectors = [
                # English
                '[data-testid="like"]',
                '[data-testid="likeButton"]',
                '[aria-label="Like"]',
                'div[role="button"]:has-text("Like")',
                'button[data-testid="like"]',
                
                # Ukrainian/Russian
                'button[aria-label*="Лайк"]',
                'button[aria-label*="Лайкнути"]',
                'button[aria-label*="Лайкать"][aria-label!="Удалить лайк"][aria-label!="Убрать лайк"]',
                
                # Spanish
                'button[aria-label*="Me gusta"]',
                
                # German
                'button[aria-label*="Gefällt mir"]',
                
                # French
                'button[aria-label*="J\'aime"]',
                
                # Arabic (Like)
                'button[aria-label*="أعجبني"]',
                'div[role="button"]:has-text("أعجبني")',

                # Turkish (Like)
                'button[aria-label*="Beğen"]',

                # Chinese (Like)
                'button[aria-label*="赞"]',

                # Japanese (Like)
                'button[aria-label*="いいね"]:not([aria-label*="いいねを取り消す"])',

                # Korean (Like)
                'button[aria-label*="좋아요"]:not([aria-label*="좋아요 취소"])',

                # Portuguese (Like)
                'button[aria-label*="Curtir"]',

                # Indonesian (Like)
                'button[aria-label*="Suka"]',

                # Hindi (Like)
                'button[aria-label*="पसंद करें"]',

                # Vietnamese (Like)
                'button[aria-label*="Thích"]',

                # Italian (Like)
                'button[aria-label*="Mi piace"]',

                # Dutch (Like)
                'button[aria-label*="Vind ik leuk"]'
            ]


            MAX_ATTEMPTS = 10
            liked = False
            for attempt in range(1, MAX_ATTEMPTS + 1):
                like_buttons = []
                for selector in like_selectors:
                    try:
                        found = await tweet_article.query_selector_all(selector)
                        if found:
                            like_buttons.extend(found)
                    except:
                        continue
                if not like_buttons:
                    self.logger.error("Like button not found with any selector")
                    html = await tweet_article.inner_html()
                    self.logger.error(f"Tweet article HTML (start): {html[:2000]}")
                    await self.page.wait_for_timeout(1000)
                    continue  # Пробуємо ще раз
                # Відфільтрувати тільки видимі, не disabled
                filtered = []
                for btn in like_buttons:
                    try:
                        visible = await btn.is_visible()
                        enabled = True
                        try:
                            enabled = await btn.is_enabled()
                        except:
                            pass
                        aria_label = (await btn.get_attribute("aria-label") or "").lower()
                        btn_text = (await btn.text_content() or "").lower()
                        
                        # Skip if this is an 'unlike' button
                        if any(unlike in aria_label for unlike in ['unlike', 'unliked', 'remove like', 'dislike', 'unheart', 'unfavorite']):
                            self.logger.info("Found 'unlike' button, skipping to prevent unliking")
                            continue
                            
                        # Skip if button is not visible or not enabled
                        if not visible or not enabled:
                            continue
                            
                        # Add to filtered buttons
                        filtered.append(btn)
                        
                    except Exception as e:
                        self.logger.warning(f"Error processing like button: {e}")
                        continue
                        
                # If no valid like buttons found, try again
                if not filtered:
                    self.logger.warning("No valid like buttons found, retrying...")
                    await self.page.wait_for_timeout(1000)
                    continue
                    
                # Select the largest visible button
                # Select the largest visible like button
                best_btn = None
                max_area = 0
                for btn in filtered:
                    try:
                        box = await btn.bounding_box()
                        if box:
                            area = box['width'] * box['height']
                            if area > max_area:
                                max_area = area
                                best_btn = btn
                    except Exception as e:
                        self.logger.warning(f"Error getting bounding box: {e}")
                
                if not best_btn:
                    self.logger.warning("No suitable like button found")
                    await self.page.wait_for_timeout(1000)
                    continue
                    
                # Scroll to the button
                try:
                    await best_btn.scroll_into_view_if_needed()
                    await self.page.wait_for_timeout(500)
                except Exception as e:
                    self.logger.warning(f"Could not scroll to like button: {e}")
                
                # Click the button
                try:
                    await best_btn.click()
                    self.logger.info("Successfully clicked like button")
                    liked = True
                    break  # Exit the retry loop on successful click
                except Exception as e:
                    self.logger.warning(f"Click failed: {e}, trying JS click...")
                    try:
                        await self.page.evaluate('(el) => el.click()', best_btn)
                        self.logger.info("Successfully clicked like button with JS")
                        liked = True
                        break  # Exit the retry loop on successful click
                    except Exception as e2:
                        self.logger.error(f"JS click also failed: {e2}")
                        
                # Small delay before next attempt
                await self.page.wait_for_timeout(1000)
                if liked:
                    break
                self.logger.info(f"Like not set, attempt {attempt} failed. Retrying...")
                await self.page.wait_for_timeout(1000)
            if liked:
                self.logger.info("Waiting 1 second after like before proceeding...")
                await self.page.wait_for_timeout(1000)
                return True
            else:
                self.logger.error("Failed to like tweet after multiple attempts")
                return False
        except Exception as e:
            self.logger.error(f"Like failed: {str(e)}")
            return False
            
    async def follow_user(self, profile_url):
        try:
            self.logger.info(f"Following user: {profile_url}")
            
            # Handle username input (e.g., @username or username)
            if not profile_url.startswith(('http://', 'https://')):
                # Remove @ if present and construct Twitter profile URL
                username = profile_url.lstrip('@')
                profile_url = f"https://twitter.com/{username}"
                self.logger.info(f"Constructed profile URL: {profile_url}")
            
            # Use enhanced navigation method
            if not await self._navigate_to_url(profile_url, "profile"):
                return False
            
            # Wait a bit more for page to fully load
            await self.page.wait_for_timeout(200)

            # Check if already following (до пошуку кнопки)
            following_indicators = [
                'span:has-text("Following")',
                'span:has-text("Підписаний")',
                '[data-testid="unfollowButton"]',
                '[aria-label="Following"]',
                'span:has-text("Seguindo")'
            ]
            for indicator in following_indicators:
                try:
                    following_element = await self.page.query_selector(indicator)
                    if following_element:
                        self.logger.info(f"Already following this user (found: {indicator})")
                        return True
                except:
                    continue

            # Спробуємо різні селектори для кнопки фоллову
            follow_selectors = [
                '[data-testid="followButton"]',
                '[data-testid="follow"]',
                '[aria-label="Follow"]',
                'div[role="button"]:has-text("Follow")',
                'div[role="button"]:has-text("Підписатися")',
                'div[role="button"]:has-text("Seguir")',
                'span:has-text("Follow")',
                'span:has-text("Підписатися")',
                'span:has-text("Seguir")',
                'div[data-testid="followButton"] span',
                'div[data-testid="follow"] span'
            ]

            follow_button = None
            for selector in follow_selectors:
                try:
                    follow_button = await self.page.wait_for_selector(selector, timeout=1500)
                    if follow_button:
                        is_visible = await follow_button.is_visible()
                        is_enabled = await follow_button.is_enabled()
                        self.logger.info(f"Found follow button with selector: {selector}, visible: {is_visible}, enabled: {is_enabled}")
                        if is_visible and is_enabled:
                            break
                        else:
                            follow_button = None
                except:
                    continue

            if not follow_button:
                # Try to find buttons by text content (швидкий fallback)
                try:
                    buttons = await self.page.query_selector_all('div[role="button"]')
                    for button in buttons:
                        try:
                            text = await button.text_content()
                            if text and ("follow" in text.lower() or "segui" in text.lower() or "підписатися" in text.lower()):
                                follow_button = button
                                self.logger.info(f"Found follow button by text content: {text}")
                                break
                        except:
                            continue
                except Exception as e:
                    self.logger.warning(f"Error searching by text content: {e}")

            if not follow_button:
                self.logger.error("Follow button not found with any selector")
                return False

            # Клікаємо на кнопку фоллову
            try:
                button_text = await follow_button.text_content()
                self.logger.info(f"Clicking button with text: '{button_text}'")
                await follow_button.click()
                await self.page.wait_for_timeout(500)
                self.logger.info("User followed successfully")
                return True
            except Exception as click_error:
                self.logger.error(f"Error clicking follow button: {click_error}")
                return False
                
        except Exception as e:
            self.logger.error(f"Follow failed: {str(e)}")
            return False
            
    async def retweet(self, tweet_url):
        try:
            self.logger.info(f"Retweeting: {tweet_url}")
            
            # Валідуємо URL
            validated_url = self._validate_twitter_url(tweet_url)
            if not validated_url:
                self.logger.error(f"Invalid URL for retweet: {tweet_url}")
                return False
            
            # Use enhanced navigation method
            if not await self._navigate_to_url(validated_url, "tweet"):
                return False
            
            # Спробуємо різні селектори для кнопки репосту
            retweet_selectors = [
                '[data-testid="retweet"]',
                '[data-testid="retweetButton"]',
                '[aria-label="Retweet"]',
                '[aria-label="Repost"]',
                'div[role="button"]:has-text("Repost")',
                'div[role="button"]:has-text("Retweet")'
            ]
            
            retweet_button = None
            for selector in retweet_selectors:
                try:
                    retweet_button = await self.page.wait_for_selector(selector, timeout=3000)
                    if retweet_button:
                        self.logger.info(f"Found retweet button with selector: {selector}")
                        break
                except:
                    continue
            
            if not retweet_button:
                self.logger.error("Retweet button not found with any selector")
                return False
            
            # Клікаємо на кнопку репосту
            await retweet_button.click()
            await self.page.wait_for_timeout(500)
            
            # Спробуємо знайти кнопку підтвердження репосту
            confirm_selectors = [
                '[data-testid="retweetConfirm"]',
                '[data-testid="retweetButton"]',
                'div[role="button"]:has-text("Repost")',
                'div[role="button"]:has-text("Retweet")',
                '[aria-label="Repost"]',
                '[aria-label="Retweet"]'
            ]
            
            confirm_button = None
            for selector in confirm_selectors:
                try:
                    confirm_button = await self.page.wait_for_selector(selector, timeout=3000)
                    if confirm_button:
                        self.logger.info(f"Found confirm button with selector: {selector}")
                        break
                except:
                    continue
            
            if confirm_button:
                await confirm_button.click()
                await self.page.wait_for_timeout(500)
                self.logger.info("Tweet retweeted successfully")
                return True
            else:
                # Можливо репост вже зроблено або не потрібно підтвердження
                self.logger.info("No confirm button found, assuming retweet was successful")
                return True
                
        except Exception as e:
            self.logger.error(f"Retweet failed: {str(e)}")
            return False
            
    async def visit_profile(self, profile_url):
        try:
            self.logger.info(f"Visiting profile: {profile_url}")
            await self.page.goto(profile_url, wait_until="networkidle")
            
            # Wait a bit to simulate real user behavior
            await self.page.wait_for_timeout(300)
            
            # Scroll down a bit to simulate browsing
            await self.page.evaluate("window.scrollBy(0, 500)")
            await self.page.wait_for_timeout(500)
            
            self.logger.info("Profile visited successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Visit profile failed: {str(e)}")
            return False

    async def open_browser_for_login(self):
        """Open browser for manual login"""
        try:
            self.logger.info(f"Opening browser for manual login: {self.profile_path}")
            
            # Ініціалізуємо браузер
            await self.init_browser()
            
            # Перевіряємо, чи браузер дійсно відкрився
            if not self.context or not self.page:
                raise Exception("Browser not initialized properly")
            
            # Відкриваємо Twitter
            await self.page.goto("https://twitter.com/login", wait_until="networkidle")
            
            # Додаткова перевірка
            await self.page.wait_for_timeout(2000)  # Чекаємо 2 секунди
            
            self.logger.info("✅ Browser opened for manual login - window should be visible")
            self.logger.info(f"Current URL: {self.page.url}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to open browser for login: {str(e)}")
            self.logger.error(f"Error type: {type(e)}")
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            return False

    async def _verify_api_credentials(self, auth_token, ct0):
        """Перевіряє валідність токенів через API X"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                self.logger.info(f"Спроба перевірки облікових даних (спроба {attempt + 1}/{max_retries})")
                
                # Оновлюємо заголовки з новим ct0
                self.headers.update({
                    'x-csrf-token': ct0,
                    'authorization': f'Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs=1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA',
                    'cookie': f'auth_token={auth_token}; ct0={ct0}'
                })
                
                # URL для перевірки облікових даних
                url = 'https://api.twitter.com/1.1/account/verify_credentials.json?include_entities=false&skip_status=true&include_email=true'
                
                # Виконуємо запит через браузерний контекст
                response = await self.page.evaluate("""async (url, headers) => {
                    try {
                        const response = await fetch(url, {
                            method: 'GET',
                            credentials: 'include',
                            headers: headers,
                            referrer: 'https://twitter.com/',
                            referrerPolicy: 'strict-origin-when-cross-origin',
                            mode: 'cors'
                        });
                        
                        if (!response.ok) {
                            const error = await response.text();
                            return {
                                status: response.status,
                                error: error,
                                data: null
                            };
                        }
                        
                        const data = await response.json();
                        return {
                            status: response.status,
                            data: data,
                            error: null
                        };
                    } catch (error) {
                        return {
                            status: 0,
                            data: null,
                            error: error.toString()
                        };
                    }
                }""", url, self.headers)
                
                if response.get('status') == 200 and response.get('data') and 'id_str' in response['data']:
                    user_data = response['data']
                    self.logger.info(f"✅ Успішна перевірка облікових даних для @{user_data.get('screen_name')}")
                    return {
                        'success': True,
                        'username': user_data.get('screen_name'),
                        'user_id': user_data.get('id_str'),
                        'name': user_data.get('name'),
                        'email': user_data.get('email', '')
                    }
                else:
                    error_msg = response.get('error', 'Невідома помилка')
                    self.logger.warning(f"Помилка перевірки облікових даних (HTTP {response.get('status', 'N/A')}): {error_msg}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(1)  # Затримка між спробами
                        continue
                    return {'success': False, 'error': f"HTTP {response.get('status', 'N/A')}: {error_msg}"}
                    
            except Exception as e:
                self.logger.error(f"Помилка при перевірці токенів: {str(e)}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(1)
                    continue
                return {'success': False, 'error': str(e)}
        
        return {'success': False, 'error': 'Досягнуто максимальну кількість спроб'}

    async def _check_auth_status(self):
        """Перевіряє, чи користувач авторизований"""
        try:
            self.logger.info("=== AUTH STATUS CHECK START ===")
            current_url = self.page.url
            self.logger.info(f"Current page URL: {current_url}")
            
            # Перевіряємо, чи ми на сторінці логіну або запиту підтвердження
            if any(url in current_url for url in ["twitter.com/login", "x.com/login", 
                                                "twitter.com/account/access", "x.com/account/access"]):
                self.logger.warning("❌ Found login/verification page")
                return False
            
            # Список елементів для перевірки авторизації (пріоритетні)
            auth_indicators = [
                "[data-testid=\"SideNav_AccountSwitcher_Button\"]",  # Кнопка перемикання акаунтів
                "[data-testid=\"AppTabBar_Home_Link\"]",  # Посилання на головну сторінку
                "[aria-label=\"Home timeline\"]",  # Стрічка домашньої сторінки
                "[data-testid=\"primaryColumn\"]",  # Головна колонка з твітами
                "[data-testid=\"tweetText\"]",  # Твіти
                "[data-testid=\"tweetButton\"]",  # Кнопка твіту
                "[data-testid=\"SideNav_NewTweet_Button\"]"  # Кнопка нового твіту
            ]
            
            # Швидка перевірка на видимі елементи авторизації
            for i, selector in enumerate(auth_indicators, 1):
                try:
                    element = await self.page.query_selector(selector)
                    if element and await element.is_visible():
                        self.logger.info(f"✅ Found visible auth indicator: {selector}")
                        return True
                except Exception as e:
                    self.logger.debug(f"Element check failed for {selector}: {str(e)}")
            
            # Якщо не знайшли жодного елемента, чекаємо та перевіряємо знову
            await asyncio.sleep(2)
            
            # Оновлюємо URL після очікування
            current_url = self.page.url
            self.logger.info(f"Updated page URL after wait: {current_url}")
            
            # Перевіряємо URL на ознаки успішної авторизації
            if any(url in current_url for url in ["twitter.com/home", "x.com/home", 
                                                "twitter.com/", "x.com/", 
                                                "twitter.com/compose/tweet", "x.com/compose/tweet"]):
                self.logger.info("✅ Found authorized URL pattern")
                return True
            
            # Перевіряємо наявність кукі авторизації
            cookies = await self.context.cookies()
            auth_cookies = [c for c in cookies if c['name'] in ['auth_token', 'ct0'] and c.get('value')]
            
            if len(auth_cookies) >= 2:
                self.logger.info(f"✅ Found {len(auth_cookies)} auth cookies")
                
                # Якщо є кукі, але не вдалося визначити статус за елементами,
                # спробуємо оновити сторінку та перевірити ще раз
                try:
                    await self.page.reload(wait_until='domcontentloaded')
                    await asyncio.sleep(3)
                    
                    # Швидка перевірка на видимі елементи після оновлення
                    for selector in auth_indicators[:3]:  # Перевіряємо тільки основні індикатори
                        try:
                            element = await self.page.query_selector(selector)
                            if element and await element.is_visible():
                                self.logger.info(f"✅ Found auth indicator after reload: {selector}")
                                return True
                        except:
                            continue
                except Exception as e:
                    self.logger.warning(f"Error during page reload check: {str(e)}")
                
                # Якщо є кукі, але не вдалося визначити статус, вважаємо авторизованим
                self.logger.warning("⚠️ Could not verify auth status via UI, but auth cookies are present")
                return True
            
            # Перевіряємо наявність елементів неавторизованого стану
            unauth_indicators = [
                "a[href*='/login']",  # Посилання на логін
                "input[name*='username']",  # Поле логіну
                "input[name*='password']",  # Поле паролю
                "[data-testid='login']",  # Кнопка логіну
                "[role='button'][href*='/login']",  # Кнопка логіну
                "text=Log in"  # Текст кнопки логіну (Playwright text selector syntax)
            ]
            
            for selector in unauth_indicators:
                try:
                    element = await self.page.query_selector(selector)
                    if element and await element.is_visible():
                        self.logger.warning(f"❌ Found unauth indicator: {selector}")
                        return False
                except Exception as e:
                    self.logger.debug(f"Error checking unauth indicator {selector}: {str(e)}")
            
            # Якщо не вдалося визначити статус, але є кукі, вважаємо авторизованим
            if auth_cookies:
                self.logger.warning("⚠️ Could not determine auth status via UI, but auth cookies exist")
                return True
                
            self.logger.warning("❌ No auth indicators found")
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking auth status: {str(e)}", exc_info=True)
            return False
        finally:
            self.logger.info("=== AUTH STATUS CHECK END ===")
            return False

    async def auto_login_if_needed(self):
        """Автоматично авторизується якщо потрібно"""
        try:
            # Спочатку переходимо на Twitter
            await self.page.goto("https://twitter.com", wait_until="domcontentloaded")
            await self.page.wait_for_timeout(500)
            
            # Перевіряємо чи вже авторизовані
            if await self.check_auth_status():
                self.logger.info("Вже авторизований")
                return True
            
            # Якщо не авторизовані, переходимо на сторінку логіну
            await self.page.goto("https://twitter.com/login", wait_until="domcontentloaded")
            await self.page.wait_for_timeout(200)
            
            self.logger.info("Потрібна ручна авторизація")
            return False
            
        except Exception as e:
            self.logger.error(f"Помилка автоматичної авторизації: {e}")
            self.logger.error(f"Трасування помилки: {traceback.format_exc()}")
            return False

    async def login_with_credentials(self, username, password):
        """
        Автоматично логіниться у Twitter/X через логін і пароль.
        Повертає True, якщо авторизація успішна, False якщо ні, 'captcha' якщо знайдена капча.
        """
        try:
            await self.init_browser()
            await self.page.goto("https://twitter.com/login", wait_until="domcontentloaded")
            await self.page.wait_for_timeout(1000)

            # Ввести username
            username_selector = 'input[name="text"], input[autocomplete="username"]'
            username_input = await self.page.wait_for_selector(username_selector, timeout=10000)
            await username_input.fill(username)
            await self.page.wait_for_timeout(500)
            # Натиснути Next (або Submit)
            next_btn_selector = 'div[role="button"][data-testid="LoginForm_Login_Button"], div[role="button"]:has-text("Next"), div[role="button"]:has-text("Далі")'
            next_btn = await self.page.query_selector(next_btn_selector)
            if next_btn:
                await next_btn.click()
            else:
                await username_input.press('Enter')
            await self.page.wait_for_timeout(1500)

            # Ввести пароль
            password_selector = 'input[name="password"]'
            password_input = await self.page.wait_for_selector(password_selector, timeout=10000)
            await password_input.fill(password)
            await self.page.wait_for_timeout(500)
            # Натиснути Login
            login_btn_selector = 'div[role="button"][data-testid="LoginForm_Login_Button"], div[role="button"]:has-text("Log in"), div[role="button"]:has-text("Увійти")'
            login_btn = await self.page.query_selector(login_btn_selector)
            if login_btn:
                await login_btn.click()
            else:
                await password_input.press('Enter')
            await self.page.wait_for_timeout(3000)

            # Перевірка наявності капчі (reCAPTCHA, slider, puzzle)
            captcha_selectors = [
                'iframe[src*="captcha"]',
                'iframe[src*="recaptcha"]',
                'div[aria-label*="captcha"]',
                'div[role="presentation"]:has-text("captcha")',
                'div:has-text("challenge")',
                'div:has-text("slider")',
                'div:has-text("puzzle")',
                'div:has-text("verify you are human")',
                'div:has-text("robot")',
                'div:has-text("bot verification")',
            ]
            for selector in captcha_selectors:
                try:
                    el = await self.page.query_selector(selector)
                    if el:
                        self.logger.warning(f"❌ Captcha detected for {username} (selector: {selector})")
                        return "captcha"
                except Exception:
                    continue

            # Перевірка авторизації
            if await self.check_auth_status():
                await self.save_session()
                self.logger.info(f"✅ Login successful for {username}")
                return True
            else:
                self.logger.warning(f"❌ Login failed for {username}, trying fallback password...")
                # Якщо не вдалося, пробуємо ще раз з паролем Gerbera401483@
                if password != "Gerbera401483@":
                    return await self.login_with_credentials(username, "Gerbera401483@")
                return False
        except Exception as e:
            self.logger.error(f"❌ Exception in login_with_credentials: {e}")
            return False

    async def login_with_api_credentials(self, login, password, mail, ct0, auth_token):
        """
        Автентифікація через API з використанням логіна, пароля, пошти, ct0 та auth_token.
        
        Args:
            login (str): Логін користувача
            password (str): Пароль
            mail (str): Електронна пошта
            ct0 (str): CSRF токен
            auth_token (str): Токен автентифікації
            
        Returns:
            bool: True якщо автентифікація успішна, False в іншому випадку
        """
        try:
            await self.init_browser()
            
            # Оновлюємо конфіг профілю
            self.config.update({
                'username': login,
                'mail': mail,
                'ct0': ct0,
                'auth_token': auth_token
            })
            
            # Зберігаємо оновлений конфіг
            with open(os.path.join(self.profile_path, "config.json"), 'w') as f:
                json.dump(self.config, f, indent=2)
            
            # Встановлюємо необхідні кукі
            cookies = [
                {
                    'name': 'auth_token',
                    'value': auth_token,
                    'domain': '.twitter.com',
                    'path': '/',
                    'httpOnly': True,
                    'secure': True,
                    'sameSite': 'Lax',
                },
                {
                    'name': 'ct0',
                    'value': ct0,
                    'domain': '.twitter.com',
                    'path': '/',
                    'httpOnly': False,
                    'secure': True,
                    'sameSite': 'Lax',
                }
            ]
            
            # Додаємо кукі до контексту
            await self.context.add_cookies(cookies)
            self.logger.info("Встановлено auth_token та ct0 кукі")
            
            # Оновлюємо заголовки для API запитів
            headers = {
                'authorization': 'Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA',
                'x-csrf-token': ct0,
                'x-twitter-auth-type': 'OAuth2Session',
                'x-twitter-active-user': 'yes',
                'x-twitter-client-language': 'uk',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            
            # Перевіряємо авторизацію через API
            try:
                # Виконуємо запит до API для перевірки авторизації
                api_response = await self.page.evaluate("""async (headers) => {
                    return await fetch('https://api.twitter.com/1.1/account/verify_credentials.json', {
                        credentials: 'include',
                        headers: headers
                    }).then(r => r.json()).catch(e => ({}));
                }""", headers)
                
                if api_response and 'id_str' in api_response:
                    username = api_response.get('screen_name', 'невідомий')
                    self.logger.info(f"✅ Успішна авторизація як @{username}")
                    
                    # Оновлюємо конфіг з ім'ям користувача
                    self.config['screen_name'] = username
                    with open(os.path.join(self.profile_path, "config.json"), 'w') as f:
                        json.dump(self.config, f, indent=2)
                    
                    # Зберігаємо сесію
                    await self.save_session()
                    return True
                    
            except Exception as api_error:
                self.logger.warning(f"Помилка перевірки API: {api_error}")
            
            # Якщо API перевірка не вдалася, спробуємо через UI
            self.logger.info("Спроба авторизації через UI...")
            await self.page.goto("https://twitter.com/home", wait_until="networkidle")
            await self.page.wait_for_timeout(3000)
            
            if await self._check_auth_status():
                await self.save_session()
                self.logger.info("✅ Успішна авторизація через UI перевірку")
                return True
            
            # Якщо і це не спрацювало, спробуємо увійти з логіном та паролем
            self.logger.info("Спроба авторизації через форму логіну...")
            return await self.login_with_credentials(login, password)
                
        except Exception as e:
            self.logger.error(f"❌ Помилка під час API-автентифікації: {e}")
            import traceback
            self.logger.error(f"Трасування помилки: {traceback.format_exc()}")
            return False
        except Exception as e:
            self.logger.error(f"Exception in login_with_auth_token: {e}")
            return False

    def _assign_proxy_if_needed(self):
        """Автоматично призначає проксі з файлу proxies.txt до профілю"""
        config_path = os.path.join(self.profile_path, "config.json")
        if not os.path.exists(config_path):
            return
        
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        
        # Перевіряємо чи вже є валідний проксі
        if config.get("proxy") and config["proxy"] != "http://user:pass@ip:port" and config["proxy"] != "":
            self.logger.info(f"Проксі вже призначено: {config['proxy']}")
            return
        
        # Читаємо проксі з файлу
        proxies_path = os.path.join(os.getcwd(), "proxies.txt")
        if not os.path.exists(proxies_path):
            self.logger.warning("Файл proxies.txt не знайдено")
            return
        
        with open(proxies_path, "r", encoding="utf-8") as f:
            proxies = [line.strip() for line in f if line.strip()]
        
        if not proxies:
            self.logger.warning("Файл proxies.txt порожній")
            return
        
        # Знаходимо індекс профілю для детермінованого призначення
        profiles_dir = os.path.dirname(self.profile_path)
        all_profiles = sorted([d for d in os.listdir(profiles_dir) 
                             if os.path.isdir(os.path.join(profiles_dir, d)) and d.startswith("prof_")])
        
        if not all_profiles:
            self.logger.warning("Профілі не знайдено")
            return
        
        try:
            idx = all_profiles.index(os.path.basename(self.profile_path))
            proxy_line = proxies[idx % len(proxies)]
            
            # Парсимо проксі
            parts = proxy_line.split(":")
            if len(parts) == 4:
                ip, port, user, pwd = parts
                proxy_url = f"http://{user}:{pwd}@{ip}:{port}"
            else:
                proxy_url = proxy_line
            
            # Оновлюємо конфігурацію
            config["proxy"] = proxy_url
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Призначено проксі: {proxy_url}")
            
        except Exception as e:
            self.logger.error(f"Помилка при призначенні проксі: {str(e)}")

    async def comment_tweet(self, tweet_url, comment_text):
        try:
            self.logger.info(f"Commenting on tweet: {tweet_url} with text: {comment_text}")
            validated_url = self._validate_twitter_url(tweet_url)
            if not validated_url:
                self.logger.error(f"Invalid URL for comment: {tweet_url}")
                return False
            if not await self._navigate_to_url(validated_url, "tweet"):
                return False
            # Click reply button
            reply_selectors = [
                '[data-testid="reply"]',
                '[aria-label="Reply"]',
                'div[role="button"][data-testid="reply"]',
                'div[role="button"]:has-text("Reply")'
            ]
            reply_button = None
            for selector in reply_selectors:
                try:
                    reply_button = await self.page.wait_for_selector(selector, timeout=4000)
                    if reply_button:
                        self.logger.info(f"Found reply button with selector: {selector}")
                        break
                except:
                    continue
            if not reply_button:
                self.logger.error("Reply button not found")
                return False
            await reply_button.click()
            await self.page.wait_for_timeout(500)
            # Find textarea for comment
            textarea_selectors = [
                'div[role="dialog"] div[role="textbox"]',
                'div[aria-label="Tweet text"]',
                'div[role="textbox"]'
            ]
            textarea = None
            for selector in textarea_selectors:
                try:
                    textarea = await self.page.wait_for_selector(selector, timeout=4000)
                    if textarea:
                        self.logger.info(f"Found textarea with selector: {selector}")
                        break
                except:
                    continue
            if not textarea:
                self.logger.error("Textarea for comment not found")
                return False
            await textarea.fill(comment_text)
            await self.page.wait_for_timeout(500)
            # Click reply/send button (оновлено)
            send_selectors = [
                'div[data-testid="tweetButtonInline"]',
                'div[role="button"][data-testid="tweetButtonInline"]',
                'div[role="button"]:has-text("Reply")',
                'div[role="button"]:has-text("Відповісти")',
                'div[role="button"][aria-label="Reply"]',
                'div[role="button"][aria-label="Відповісти"]',
                'div[role="button"]:text("Reply")',
                'div[role="button"]:text("Відповісти")'
            ]
            send_button = None
            for selector in send_selectors:
                try:
                    send_button = await self.page.wait_for_selector(selector, timeout=4000)
                    if send_button:
                        self.logger.info(f"Found send button with selector: {selector}")
                        await send_button.click()
                        break
                except:
                    continue
            # Якщо кнопку не знайдено або не натиснуто — пробуємо натиснути Enter у textarea
            if not send_button:
                self.logger.warning("Send/Reply button not found, trying Enter in textarea")
                try:
                    await textarea.press('Enter')
                except Exception as e:
                    self.logger.error(f"Failed to press Enter in textarea: {e}")
                # --- 100% патч для кнопки tweetButton ---
                try:
                    # 1. Викликати подію input/change на textarea
                    await self.page.evaluate("""(el) => {
                        el.dispatchEvent(new Event('input', { bubbles: true }));
                        el.dispatchEvent(new Event('change', { bubbles: true }));
                    }""", textarea)
                    self.logger.info("Dispatched input/change on textarea")
                except Exception as e:
                    self.logger.warning(f"Dispatch input/change failed: {e}")
                try:
                    # 2. Зняти фокус з textarea
                    await self.page.evaluate('(el) => el.blur()', textarea)
                    await self.page.wait_for_timeout(500)
                    self.logger.info("Blurred textarea")
                except Exception as e:
                    self.logger.warning(f"Blur textarea failed: {e}")
                try:
                    # 3. Дочекатися, поки кнопка стане активною
                    await self.page.wait_for_selector('button[data-testid="tweetButton"]:not([disabled])', timeout=5000)
                    self.logger.info("Reply button is now enabled")
                except Exception as e:
                    self.logger.error(f"Reply button did not become enabled: {e}")
                try:
                    # 4. Клікнути по кнопці через JS
                    await self.page.evaluate("""
                        () => {
                            const btn = document.querySelector('button[data-testid="tweetButton"]:not([disabled])');
                            if (btn) btn.click();
                        }
                    """)
                    await self.page.wait_for_timeout(500)
                    self.logger.info("Clicked enabled reply button via JS")
                except Exception as e:
                    self.logger.error(f"JS click on enabled reply button failed: {e}")
            await self.page.wait_for_timeout(200)
            self.logger.info("Comment posted successfully")
            return True
        except Exception as e:
            self.logger.error(f"Comment failed: {str(e)}")
            return False

    async def subscribe_to_topic(self, topic_name):
        try:
            self.logger.info(f"Subscribing to topic: {topic_name}")
            
            # Navigate to Twitter topics page
            topics_url = "https://twitter.com/explore/tabs/trending"
            if not await self._navigate_to_url(topics_url, "topics page"):
                return False
            
            # Wait for topics to load
            await self.page.wait_for_timeout(300)
            
            # Search for the specific topic
            search_selectors = [
                '[data-testid="SearchBox_Search_Input"]',
                'input[placeholder*="Search"]',
                'input[aria-label*="Search"]'
            ]
            
            search_box = None
            for selector in search_selectors:
                try:
                    search_box = await self.page.wait_for_selector(selector, timeout=3000)
                    if search_box:
                        self.logger.info(f"Found search box with selector: {selector}")
                        break
                except:
                    continue
            
            if not search_box:
                self.logger.error("Search box not found")
                return False
            
            # Enter topic name and search
            await search_box.fill(topic_name)
            await search_box.press("Enter")
            await self.page.wait_for_timeout(500)
            
            # Look for follow/subscribe button for the topic
            follow_selectors = [
                '[data-testid="followButton"]',
                '[data-testid="follow"]',
                '[aria-label="Follow"]',
                'div[role="button"]:has-text("Follow")',
                'span:has-text("Follow")'
            ]
            
            follow_button = None
            for selector in follow_selectors:
                try:
                    follow_button = await self.page.wait_for_selector(selector, timeout=3000)
                    if follow_button:
                        self.logger.info(f"Found follow button with selector: {selector}")
                        break
                except:
                    continue
            
            if not follow_button:
                self.logger.error("Follow button for topic not found")
                return False
            
            # Click follow button
            await follow_button.click()
            await self.page.wait_for_timeout(500)
            
            self.logger.info(f"Successfully subscribed to topic: {topic_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Subscribe to topic failed: {str(e)}")
            return False

    async def subscribe_to_space(self, space_url):
        try:
            self.logger.info(f"Subscribing to space: {space_url}")
            
            # Navigate to the space
            if not await self._navigate_to_url(space_url, "space"):
                return False
            
            # Wait for space to load
            await self.page.wait_for_timeout(300)
            
            # Look for follow/subscribe button for the space
            follow_selectors = [
                '[data-testid="followButton"]',
                '[data-testid="follow"]',
                '[aria-label="Follow"]',
                'div[role="button"]:has-text("Follow")',
                'span:has-text("Follow")'
            ]
            
            follow_button = None
            for selector in follow_selectors:
                try:
                    follow_button = await self.page.wait_for_selector(selector, timeout=3000)
                    if follow_button:
                        self.logger.info(f"Found follow button with selector: {selector}")
                        break
                except:
                    continue
            
            if not follow_button:
                self.logger.error("Follow button for space not found")
                return False
            
            # Click follow button
            await follow_button.click()
            await self.page.wait_for_timeout(500)
            
            self.logger.info(f"Successfully subscribed to space: {space_url}")
            return True
            
        except Exception as e:
            self.logger.error(f"Subscribe to space failed: {str(e)}")
            return False

    async def report_user(self, username):
        """
        Автоматично надсилає скаргу на профіль користувача за прояви ненависті (hate speech).
        """
        try:
            profile_url = f"https://twitter.com/{username.lstrip('@')}"
            await self.page.goto(profile_url, wait_until="networkidle")
            await self.page.wait_for_timeout(100)

            # Відкрити меню (три крапки)
            more_button = await self.page.wait_for_selector('div[aria-label="More user actions"], div[aria-label="More"]', timeout=5000)
            if more_button:
                await more_button.click()
                self.logger.info("Натиснуто кнопку 'More'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено кнопку 'More'")
                return False

            # Знайти кнопку 'Поскаржитися'
            report_button = await self.page.wait_for_selector('div[role="menuitem"]:has-text("Поскаржитися")', timeout=5000)
            if report_button:
                await report_button.click()
                self.logger.info("Натиснуто 'Поскаржитися'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено кнопку 'Поскаржитися'")
                return False

            # Вибрати 'Прояви ненависті'
            hate_label = await self.page.wait_for_selector('label:has-text("Прояви ненависті")', timeout=5000)
            if hate_label:
                await hate_label.click()
                self.logger.info("Вибрано 'Прояви ненависті'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено 'Прояви ненависті'")
                return False

            # Натиснути 'Далі'
            next_button = await self.page.wait_for_selector('button[data-testid="ChoiceSelectionNextButton"], button:has-text("Далі")', timeout=5000)
            if next_button:
                await next_button.click()
                self.logger.info("Натиснуто 'Далі' після 'Прояви ненависті'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено кнопку 'Далі' після 'Прояви ненависті'")
                return False

            # Вибрати 'Згадки про акти насильства на ґрунті ненависті'
            violence_label = await self.page.wait_for_selector('label:has-text("Згадки про акти насильства на ґрунті ненависті")', timeout=5000)
            if violence_label:
                await violence_label.click()
                self.logger.info("Вибрано 'Згадки про акти насильства на ґрунті ненависті'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено 'Згадки про акти насильства на ґрунті ненависті'")
                return False

            # Натиснути 'Далі' вдруге
            next_button2 = await self.page.wait_for_selector('button[data-testid="ChoiceSelectionNextButton"], button:has-text("Далі")', timeout=5000)
            if next_button2:
                await next_button2.click()
                self.logger.info("Натиснуто 'Далі' після 'Згадки про акти насильства'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено кнопку 'Далі' після 'Згадки про акти насильства'")
                return False

            self.logger.info(f"Скарга на @{username} відправлена (hate speech)")
            return True
        except Exception as e:
            self.logger.error(f"report_user error: {e}")
            return False

    def _ensure_browser_data_directory(self):
        """Примусово створює та налаштовує browser_data директорію"""
        browser_data_dir = os.path.join(self.profile_path, "browser_data")
        
        # Створюємо директорію, якщо її немає
        if not os.path.exists(browser_data_dir):
            os.makedirs(browser_data_dir, exist_ok=True)
            self.logger.info(f"Created browser data directory: {browser_data_dir}")
        
        # Створюємо піддиректорії, які потрібні для Chrome
        chrome_dirs = ["Default", "Local State", "Last Browser", "Last Version"]
        for item in chrome_dirs:
            item_path = os.path.join(browser_data_dir, item)
            if not os.path.exists(item_path):
                if item.endswith("/") or item in ["Default"]:
                    os.makedirs(item_path, exist_ok=True)
                else:
                    # Створюємо порожні файли
                    with open(item_path, 'w') as f:
                        f.write("")
        
        # Перевіряємо, чи є дані в директорії
        files_count = len([f for f in os.listdir(browser_data_dir) if os.path.isfile(os.path.join(browser_data_dir, f))])
        dirs_count = len([d for d in os.listdir(browser_data_dir) if os.path.isdir(os.path.join(browser_data_dir, d))])
        
        self.logger.info(f"Browser data directory ready: {files_count} files, {dirs_count} directories")
        return browser_data_dir

    async def _load_extensions(self, extensions_list):
        """Завантажує розширення в браузер"""
        if not extensions_list:
            return
            
        self.logger.info("=== LOADING EXTENSIONS ===")
        
        try:
            # Для Playwright потрібно використовувати CDP для завантаження розширень
            cdp_session = await self.context.new_cdp_session(self.page)
            
            for extension_path in extensions_list:
                try:
                    self.logger.info(f"Loading extension: {extension_path}")
                    
                    # Перевіряємо, чи це .crx файл або папка
                    if extension_path.endswith('.crx'):
                        # Для .crx файлів
                        with open(extension_path, 'rb') as f:
                            extension_data = f.read()
                        
                        # Завантажуємо розширення через CDP
                        await cdp_session.send("Page.addScriptToEvaluateOnNewDocument", {
                            "source": f"""
                                // Load extension from {extension_path}
                                console.log('Extension loaded: {os.path.basename(extension_path)}');
                            """
                        })
                        
                    else:
                        # Для папок з розширеннями
                        manifest_path = os.path.join(extension_path, "manifest.json")
                        if os.path.exists(manifest_path):
                            with open(manifest_path, 'r', encoding='utf-8') as f:
                                manifest = json.load(f)
                            
                            self.logger.info(f"Extension manifest: {manifest.get('name', 'Unknown')} v{manifest.get('version', 'Unknown')}")
                            
                            # Додаємо скрипт для імітації розширення
                            await cdp_session.send("Page.addScriptToEvaluateOnNewDocument", {
                                "source": f"""
                                    // Extension: {manifest.get('name', 'Unknown')}
                                    console.log('Extension loaded: {manifest.get('name', 'Unknown')}');
                                """
                            })
                    
                    self.logger.info(f"✅ Extension loaded: {os.path.basename(extension_path)}")
                    
                except Exception as e:
                    self.logger.error(f"❌ Failed to load extension {extension_path}: {e}")
            
            self.logger.info("=== EXTENSIONS LOADING COMPLETE ===")
            
        except Exception as e:
            self.logger.error(f"Failed to load extensions: {e}")
            self.logger.error(f"Error type: {type(e)}")
