#!/usr/bin/env python3
"""
Тестовий скрипт для перевірки логування браузера
"""

import asyncio
import logging
import os
import sys

# Додаємо поточну директорію до шляху
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.worker import check_profiles_auth
from core.twitter_api import TwitterAPI

# Налаштовуємо логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('test_logging.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('TestLogging')

async def test_single_profile():
    """Тестуємо один профіль з детальним логуванням"""
    logger.info("=== TESTING SINGLE PROFILE ===")
    
    # Знаходимо перший профіль
    profiles_dir = "profiles"
    if not os.path.exists(profiles_dir):
        logger.error("Profiles directory not found!")
        return
    
    profiles = [d for d in os.listdir(profiles_dir) if d.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, d))]
    if not profiles:
        logger.error("No profiles found!")
        return
    
    profile_name = sorted(profiles)[0]  # Перший профіль
    logger.info(f"Testing profile: {profile_name}")
    
    profile_path = os.path.join(profiles_dir, profile_name)
    logger.info(f"Profile path: {profile_path}")
    
    # Перевіряємо структуру профілю
    logger.info("=== PROFILE STRUCTURE ===")
    for root, dirs, files in os.walk(profile_path):
        level = root.replace(profile_path, '').count(os.sep)
        indent = ' ' * 2 * level
        logger.info(f"{indent}{os.path.basename(root)}/")
        subindent = ' ' * 2 * (level + 1)
        for file in files:
            logger.info(f"{subindent}{file}")
    
    # Тестуємо TwitterAPI
    logger.info("=== TESTING TWITTER API ===")
    api = TwitterAPI(profile_path)
    
    try:
        logger.info("Initializing browser...")
        await api.init_browser()
        logger.info("Browser initialized successfully")
        
        logger.info("Checking auth status...")
        is_auth = await api.check_auth_status()
        logger.info(f"Auth status: {is_auth}")
        
        logger.info("Saving session...")
        await api.save_session()
        
        logger.info("Closing browser...")
        await api.close()
        logger.info("Browser closed successfully")
        
    except Exception as e:
        logger.error(f"Error during testing: {e}")
        logger.error(f"Error type: {type(e)}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        
        # Спробуємо закрити браузер навіть при помилці
        try:
            await api.close()
        except:
            pass

async def test_browser_data_directory():
    """Тестуємо створення та використання browser_data директорії"""
    logger.info("=== TESTING BROWSER DATA DIRECTORY ===")
    
    # Знаходимо перший профіль
    profiles_dir = "profiles"
    if not os.path.exists(profiles_dir):
        logger.error("Profiles directory not found!")
        return
    
    profiles = [d for d in os.listdir(profiles_dir) if d.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, d))]
    if not profiles:
        logger.error("No profiles found!")
        return
    
    profile_name = sorted(profiles)[0]
    profile_path = os.path.join(profiles_dir, profile_name)
    browser_data_dir = os.path.join(profile_path, "browser_data")
    
    logger.info(f"Profile: {profile_name}")
    logger.info(f"Profile path: {profile_path}")
    logger.info(f"Browser data dir: {browser_data_dir}")
    logger.info(f"Browser data dir exists: {os.path.exists(browser_data_dir)}")
    logger.info(f"Browser data dir absolute: {os.path.abspath(browser_data_dir)}")
    
    if os.path.exists(browser_data_dir):
        logger.info("=== BROWSER DATA CONTENTS ===")
        for root, dirs, files in os.walk(browser_data_dir):
            level = root.replace(browser_data_dir, '').count(os.sep)
            indent = ' ' * 2 * level
            logger.info(f"{indent}{os.path.basename(root)}/")
            subindent = ' ' * 2 * (level + 1)
            for file in files:
                file_path = os.path.join(root, file)
                file_size = os.path.getsize(file_path)
                logger.info(f"{subindent}{file} ({file_size} bytes)")

async def main():
    """Головна функція тестування"""
    logger.info("=== STARTING LOGGING TEST ===")
    
    try:
        # Тестуємо структуру профілю
        await test_browser_data_directory()
        
        # Тестуємо один профіль
        await test_single_profile()
        
        logger.info("=== LOGGING TEST COMPLETED ===")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")

if __name__ == "__main__":
    asyncio.run(main()) 