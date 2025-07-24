import asyncio
import json
import os
from playwright.async_api import async_playwright
import logging
from typing import Dict, Optional

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('auto_login.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('AutoLogin')

class TwitterAutoLogin:
    def __init__(self, credentials_file: str = 'updated_credentials.json'):
        self.credentials_file = credentials_file
        self.credentials = self._load_credentials()
        self.browser = None
        self.context = None
        self.page = None

    def _load_credentials(self) -> Dict[str, str]:
        """Load credentials from JSON file."""
        try:
            with open(self.credentials_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Credentials file {self.credentials_file} not found.")
            return {}
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON in {self.credentials_file}.")
            return {}

    async def init_browser(self, headless: bool = False):
        """Initialize the browser and context."""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=headless,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        # Create a new context with viewport settings
        self.context = await self.browser.new_context(
            viewport={'width': 1366, 'height': 768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36'
        )
        
        # Grant permissions for notifications (prevents popups)
        await self.context.grant_permissions(['notifications'])
        
        # Create a new page
        self.page = await self.context.new_page()
        
        # Disable webdriver property to avoid detection
        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

    async def _wait_and_click(self, selector: str, timeout: int = 10000) -> bool:
        """Wait for an element and click it with retries and better error handling."""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # Wait for the element to be visible and enabled
                element = await self.page.wait_for_selector(
                    selector,
                    state='visible',
                    timeout=timeout
                )
                
                # Scroll the element into view
                await element.scroll_into_view_if_needed()
                
                # Wait a bit for any animations
                await asyncio.sleep(0.5)
                
                # Try multiple click methods
                try:
                    # Method 1: Standard click
                    await element.click()
                    logger.debug(f"Clicked {selector} (attempt {attempt + 1})")
                    return True
                except:
                    # Method 2: JavaScript click
                    await self.page.evaluate('element => element.click()', element)
                    logger.debug(f"Used JS to click {selector} (attempt {attempt + 1})")
                    return True
                    
            except Exception as e:
                if attempt == max_retries - 1:  # Last attempt
                    logger.warning(f"Could not find/click {selector} after {max_retries} attempts: {str(e)}")
                    return False
                await asyncio.sleep(1)  # Wait before retry

    async def _fill_field(self, selector: str, value: str, timeout: int = 10000) -> bool:
        """Fill a form field with the given value."""
        try:
            await self.page.wait_for_selector(selector, state='visible', timeout=timeout)
            await self.page.fill(selector, value)
            return True
        except Exception as e:
            logger.warning(f"Could not fill field {selector}: {str(e)}")
            return False

    async def login(self, username: str, password: str) -> bool:
        """Login to Twitter with the given credentials."""
        if not self.page:
            logger.error("Browser not initialized. Call init_browser() first.")
            return False

        try:
            logger.info(f"Attempting to login as {username}...")
            
            # Navigate to X (Twitter) login page with a fresh context
            await self.page.goto('https://x.com/i/flow/login', 
                              timeout=30000, 
                              wait_until='domcontentloaded')
            
            # Wait for the page to fully load
            await self.page.wait_for_load_state('networkidle', timeout=30000)
            
            # Accept cookies if the banner appears
            try:
                accept_button = await self.page.wait_for_selector('span:has-text("Accept")', timeout=5000)
                if accept_button:
                    await accept_button.click()
                    await asyncio.sleep(1)  # Wait for the banner to disappear
            except:
                pass  # No cookie banner found, continue
            
            # Try multiple possible username field selectors for x.com
            username_selectors = [
                'input[autocomplete="username"]',
                'input[autocapitalize="none"]',
                'input[data-testid="login-username"]',
                'input[name="text"]',
                'input[type="text"]',
                'input[enterkeyhint="next"]'
            ]
            
            username_filled = False
            for selector in username_selectors:
                if await self._fill_field(selector, username, timeout=5000):
                    username_filled = True
                    break
            
            if not username_filled:
                logger.error(f"Could not find username field for {username}")
                return False
            
            # Click "Next" button or press Enter
            next_button_selectors = [
                'div[role="button"]:has-text("Next")',
                'div[data-testid="ocfEnterTextNextButton"]',
                'button[type="submit"]',
                'div[role="button"]:has-text("Далее")',  # Russian "Next"
                'div[role="button"]:has-text("Next"):not([disabled])',
                'div[data-testid="Signup_Next_Button"]',
                'div[data-testid="LoginForm_Login_Button"]',
                'div[role="button"][tabindex="0"] span:has-text("Next")'
            ]
            
            next_clicked = False
            for selector in next_button_selectors:
                if await self._wait_and_click(selector, timeout=5000):
                    next_clicked = True
                    break
            
            if not next_clicked:
                # If no next button found, try pressing Enter
                await self.page.keyboard.press('Enter')
            
            # Wait for either password field or unusual activity check
            try:
                # Check for unusual activity or phone verification
                unusual_selectors = [
                    'text=Check your phone',
                    'text=Verify your identity',
                    'text=Подтвердите личность',
                    'input[data-testid="ocfEnterTextTextInput"]',
                    'input[name="verification"]'
                ]
                
                for selector in unusual_selectors:
                    if await self.page.is_visible(selector, timeout=3000):
                        logger.warning(f"{username}: Verification required. Manual intervention needed.")
                        await self.page.screenshot(path=f"verification_required_{username}.png")
                        return False
                
                # Wait for password field with multiple possible selectors
                password_selectors = [
                    'input[autocomplete="current-password"]',
                    'input[type="password"]',
                    'input[name="password"]',
                    'input[data-testid="login-password"]',
                    'input[enterkeyhint="done"]',
                    'input[data-encore]',
                    'input[data-testid]'
                ]
                
                password_filled = False
                for selector in password_selectors:
                    if await self._fill_field(selector, password, timeout=5000):
                        password_filled = True
                        break
                
                if not password_filled:
                    logger.error(f"Could not find password field for {username}")
                    return False
                
                # Click login button with multiple attempts and methods
                login_attempted = False
                
                # Try different selectors and methods
                login_attempts = [
                    # Method 1: Click by testid
                    lambda: self._wait_and_click('div[data-testid="LoginForm_Login_Button"]', 3000),
                    # Method 2: Click by text
                    lambda: self._wait_and_click('div[role="button"]:has-text("Log in")', 3000),
                    lambda: self._wait_and_click('div[role="button"]:has-text("Войти")', 3000),  # Russian
                    # Method 3: Click by type submit
                    lambda: self._wait_and_click('button[type="submit"]', 3000),
                    # Method 4: Press Enter on password field
                    lambda: self.page.keyboard.press('Enter'),
                    # Method 5: Try JavaScript click
                    lambda: self.page.evaluate('''() => {
                        const buttons = Array.from(document.querySelectorAll('div[role="button"]'));
                        const loginBtn = buttons.find(btn => 
                            btn.textContent.includes('Log in') || 
                            btn.textContent.includes('Войти')
                        );
                        if (loginBtn) {
                            loginBtn.click();
                            return true;
                        }
                        return false;
                    }''')
                ]
                
                # Try each method until one works
                for attempt in login_attempts:
                    try:
                        result = await attempt()
                        if result:
                            login_attempted = True
                            logger.info("Login button clicked successfully")
                            await asyncio.sleep(2)  # Wait for any animations
                            break
                    except Exception as e:
                        logger.debug(f"Login attempt failed: {str(e)}")
                        continue
                
                if not login_attempted:
                    logger.warning("Could not click login button, trying fallback methods...")
                    # Fallback: Try clicking at the center of the viewport
                    try:
                        await self.page.mouse.click(500, 500)
                        await asyncio.sleep(1)
                        await self.page.keyboard.press('Enter')
                    except:
                        pass
                
                # Wait for successful login indicators
                success_selectors = [
                    'a[href="/home"]',
                    'a[href*="x.com/home"]',
                    'a[href*="twitter.com/home"]',
                    'div[data-testid="AppTabBar_Home_Link"]',
                    'a[href*="главная"]',  # Russian "home"
                    'div[data-testid="SideNav_AccountSwitcher_Button"]',
                    'div[data-testid="AppTabBar_Notifications_Link"]',
                    'a[href*="notifications"]',
                    'div[data-testid="SideNav_AccountSwitcher_Button"]',
                    'div[role="navigation"]',
                    'nav[aria-label="Primary"]',
                    'div[data-testid="SideNav"]'
                ]
                
                for selector in success_selectors:
                    try:
                        await self.page.wait_for_selector(selector, timeout=10000)
                        logger.info(f"Successfully logged in as {username}")
                        return True
                    except:
                        continue
                
                # Check for login errors
                error_selectors = [
                    'div[role="alert"]',
                    'div[data-testid="toast"]',
                    'span:has-text("Incorrect password")',
                    'span:has-text("Неверный пароль")',  # Russian "Incorrect password"
                    'span:has-text("error"):visible'
                ]
                
                for selector in error_selectors:
                    if await self.page.is_visible(selector, timeout=2000):
                        error_text = await self.page.inner_text(selector)
                        logger.error(f"Login failed for {username}: {error_text}")
                        return False
                
                # If we get here, login status is unclear
                logger.warning(f"Login status unclear for {username}, checking URL...")
                if 'home' in self.page.url.lower() or 'twitter.com' in self.page.url.lower():
                    logger.info(f"Likely logged in as {username} (based on URL)")
                    return True
                
                return False
                
            except Exception as e:
                logger.error(f"Error during login for {username}: {str(e)}")
                return False
                
        except Exception as e:
            logger.error(f"Fatal error during login for {username}: {str(e)}")
            await self.page.screenshot(path=f"login_error_{username}.png")
            return False

    async def close(self):
        """Close the browser."""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()

async def main():
    # Create output directory for screenshots if it doesn't exist
    os.makedirs('login_results', exist_ok=True)
    
    # Initialize the auto-login system
    auto_login = TwitterAutoLogin()
    
    if not auto_login.credentials:
        logger.error("No credentials found. Exiting...")
        return
    
    logger.info(f"Loaded {len(auto_login.credentials)} accounts for login")
    
    # Initialize browser
    await auto_login.init_browser(headless=False)  # Set to True for headless mode
    
    # Try to login to each account
    success_count = 0
    for username, password in auto_login.credentials.items():
        try:
            # Create a new context for each login to ensure clean state
            await auto_login.close()
            await auto_login.init_browser(headless=False)
            
            # Attempt login
            success = await auto_login.login(username, password)
            
            if success:
                success_count += 1
                # Take a screenshot as proof of successful login
                await auto_login.page.screenshot(path=f"login_results/success_{username}.png")
                
                # Save cookies for future use if needed
                cookies = await auto_login.context.cookies()
                with open(f'login_results/cookies_{username}.json', 'w') as f:
                    json.dump(cookies, f, indent=2)
            
            # Small delay between accounts
            await asyncio.sleep(2)
            
        except Exception as e:
            logger.error(f"Error processing {username}: {str(e)}")
    
    # Clean up
    await auto_login.close()
    
    logger.info(f"Login process completed. Successfully logged into {success_count}/{len(auto_login.credentials)} accounts.")

if __name__ == "__main__":
    asyncio.run(main())
