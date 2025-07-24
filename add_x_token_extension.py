#!/usr/bin/env python3
"""
Скрипт для додавання X Token Login розширення до профілів
"""

import os
import shutil
import sys
import json

def find_chrome_extension():
    """Знаходить X Token Login розширення в Chrome"""
    possible_paths = [
        os.path.expanduser("~/AppData/Local/Google/Chrome/User Data/Default/Extensions/lebmjgeajaflbnbggmpeibnpeonjlmgb"),
        os.path.expanduser("~/AppData/Local/Google/Chrome/User Data/Profile 1/Extensions/lebmjgeajaflbnbggmpeibnpeonjlmgb"),
        os.path.expanduser("~/AppData/Local/Google/Chrome/User Data/Profile 2/Extensions/lebmjgeajaflbnbggmpeibnpeonjlmgb"),
        "C:/Users/Administrator/AppData/Local/Google/Chrome/User Data/Default/Extensions/lebmjgeajaflbnbggmpeibnpeonjlmgb",
        "C:/Users/Public/AppData/Local/Google/Chrome/User Data/Default/Extensions/lebmjgeajaflbnbggmpeibnpeonjlmgb"
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            print(f"✅ Found X Token Login extension at: {path}")
            # Знаходимо версію розширення
            versions = [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d))]
            if versions:
                latest_version = sorted(versions)[-1]  # Остання версія
                extension_path = os.path.join(path, latest_version)
                print(f"✅ Using version: {latest_version}")
                return extension_path
    
    print("❌ X Token Login extension not found in Chrome")
    print("Please install it from: https://chromewebstore.google.com/detail/x-token-login/lebmjgeajaflbnbggmpeibnpeonjlmgb")
    return None

def add_x_token_to_profiles():
    """Додає X Token Login розширення до всіх профілів"""
    extension_path = find_chrome_extension()
    if not extension_path:
        return False
    
    profiles_dir = "profiles"
    if not os.path.exists(profiles_dir):
        print("❌ Profiles directory not found!")
        return False
    
    profiles = [d for d in os.listdir(profiles_dir) 
               if d.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, d))]
    
    if not profiles:
        print("❌ No profiles found!")
        return False
    
    print(f"Found {len(profiles)} profiles")
    
    success_count = 0
    for profile in sorted(profiles):
        profile_path = os.path.join(profiles_dir, profile)
        extensions_dir = os.path.join(profile_path, "extensions")
        
        # Створюємо директорію extensions
        if not os.path.exists(extensions_dir):
            os.makedirs(extensions_dir)
            print(f"✅ Created extensions directory for {profile}")
        
        # Копіюємо розширення
        target_path = os.path.join(extensions_dir, "x-token-login")
        if os.path.exists(target_path):
            print(f"⚠️  X Token Login already exists in {profile}, skipping...")
            success_count += 1
            continue
        
        try:
            shutil.copytree(extension_path, target_path)
            print(f"✅ Added X Token Login to {profile}")
            success_count += 1
        except Exception as e:
            print(f"❌ Failed to add X Token Login to {profile}: {e}")
    
    print(f"\n✅ Successfully added X Token Login to {success_count}/{len(profiles)} profiles")
    return success_count > 0

def verify_extension():
    """Перевіряє, чи правильно встановлено розширення"""
    extension_path = find_chrome_extension()
    if not extension_path:
        return False
    
    # Перевіряємо manifest.json
    manifest_path = os.path.join(extension_path, "manifest.json")
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
            
            print("✅ Extension manifest found:")
            print(f"   Name: {manifest.get('name', 'Unknown')}")
            print(f"   Version: {manifest.get('version', 'Unknown')}")
            print(f"   Description: {manifest.get('description', 'No description')}")
            
            # Перевіряємо наявність popup
            if 'action' in manifest and 'default_popup' in manifest['action']:
                popup_file = os.path.join(extension_path, manifest['action']['default_popup'])
                if os.path.exists(popup_file):
                    print("✅ Popup file found")
                else:
                    print("❌ Popup file not found")
            
            return True
        except Exception as e:
            print(f"❌ Error reading manifest: {e}")
            return False
    else:
        print("❌ manifest.json not found")
        return False

def show_usage_instructions():
    """Показує інструкції по використанню"""
    print("\n" + "="*50)
    print("X TOKEN LOGIN - ІНСТРУКЦІЇ ПО ВИКОРИСТАННЮ")
    print("="*50)
    print("\n1. Встановіть розширення в Chrome:")
    print("   https://chromewebstore.google.com/detail/x-token-login/lebmjgeajaflbnbggmpeibnpeonjlmgb")
    print("\n2. Запустіть цей скрипт для додавання до профілів:")
    print("   python add_x_token_extension.py")
    print("\n3. Відкрийте браузер через бота")
    print("\n4. Клікніть на іконку розширення X Token Login")
    print("\n5. Введіть ваш ct0 токен і натисніть 'Login'")
    print("\n6. Сторінка автоматично оновиться і ви будете авторизовані")
    print("\n" + "="*50)

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--verify":
        print("=== VERIFYING X TOKEN LOGIN EXTENSION ===")
        verify_extension()
        return
    
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        show_usage_instructions()
        return
    
    print("=== ADDING X TOKEN LOGIN EXTENSION TO PROFILES ===")
    
    # Спочатку перевіряємо розширення
    if not verify_extension():
        print("\n❌ Extension verification failed!")
        print("Please install X Token Login extension first:")
        print("https://chromewebstore.google.com/detail/x-token-login/lebmjgeajaflbnbggmpeibnpeonjlmgb")
        return
    
    # Додаємо до профілів
    if add_x_token_to_profiles():
        print("\n✅ X Token Login extension successfully added to profiles!")
        show_usage_instructions()
    else:
        print("\n❌ Failed to add extension to profiles")

if __name__ == "__main__":
    main() 