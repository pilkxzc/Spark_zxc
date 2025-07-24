#!/usr/bin/env python3
"""
Скрипт для додавання розширень до профілів
"""

import os
import json
import shutil
import zipfile
import sys

def create_extension_directory(profile_path):
    """Створює директорію extensions для профілю"""
    extensions_dir = os.path.join(profile_path, "extensions")
    if not os.path.exists(extensions_dir):
        os.makedirs(extensions_dir)
        print(f"✅ Created extensions directory: {extensions_dir}")
    return extensions_dir

def extract_crx_to_directory(crx_path, target_dir):
    """Розпаковує .crx файл в директорію"""
    try:
        # Створюємо унікальну назву для розширення
        extension_name = os.path.splitext(os.path.basename(crx_path))[0]
        extension_dir = os.path.join(target_dir, extension_name)
        
        if os.path.exists(extension_dir):
            print(f"⚠️  Extension {extension_name} already exists, skipping...")
            return extension_dir
        
        os.makedirs(extension_dir)
        
        # Розпаковуємо .crx файл (це zip архів)
        with zipfile.ZipFile(crx_path, 'r') as zip_ref:
            zip_ref.extractall(extension_dir)
        
        print(f"✅ Extracted {extension_name} to {extension_dir}")
        return extension_dir
        
    except Exception as e:
        print(f"❌ Error extracting {crx_path}: {e}")
        return None

def copy_extension_folder(source_path, target_dir):
    """Копіює папку з розширенням"""
    try:
        extension_name = os.path.basename(source_path)
        target_path = os.path.join(target_dir, extension_name)
        
        if os.path.exists(target_path):
            print(f"⚠️  Extension {extension_name} already exists, skipping...")
            return target_path
        
        # Копіюємо папку
        shutil.copytree(source_path, target_path)
        
        print(f"✅ Copied {extension_name} to {target_path}")
        return target_path
        
    except Exception as e:
        print(f"❌ Error copying {source_path}: {e}")
        return None

def add_extension_to_profile(profile_path, extension_path):
    """Додає розширення до профілю"""
    print(f"=== ADDING EXTENSION TO {os.path.basename(profile_path)} ===")
    
    # Створюємо директорію extensions
    extensions_dir = create_extension_directory(profile_path)
    
    # Додаємо розширення
    if extension_path.endswith('.crx'):
        return extract_crx_to_directory(extension_path, extensions_dir)
    elif os.path.isdir(extension_path):
        return copy_extension_folder(extension_path, extensions_dir)
    else:
        print(f"❌ Invalid extension path: {extension_path}")
        return None

def add_extension_to_all_profiles(extension_path):
    """Додає розширення до всіх профілів"""
    profiles_dir = "profiles"
    if not os.path.exists(profiles_dir):
        print("❌ Profiles directory not found!")
        return
    
    profiles = [d for d in os.listdir(profiles_dir) 
               if d.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, d))]
    
    if not profiles:
        print("❌ No profiles found!")
        return
    
    print(f"Found {len(profiles)} profiles")
    
    success_count = 0
    for profile in sorted(profiles):
        profile_path = os.path.join(profiles_dir, profile)
        result = add_extension_to_profile(profile_path, extension_path)
        if result:
            success_count += 1
    
    print(f"\n✅ Successfully added extension to {success_count}/{len(profiles)} profiles")

def list_extensions_in_profile(profile_path):
    """Показує список розширень у профілі"""
    extensions_dir = os.path.join(profile_path, "extensions")
    if not os.path.exists(extensions_dir):
        print(f"No extensions directory in {os.path.basename(profile_path)}")
        return
    
    extensions = os.listdir(extensions_dir)
    if not extensions:
        print(f"No extensions in {os.path.basename(profile_path)}")
        return
    
    print(f"Extensions in {os.path.basename(profile_path)}:")
    for ext in extensions:
        ext_path = os.path.join(extensions_dir, ext)
        if os.path.isdir(ext_path):
            manifest_path = os.path.join(ext_path, "manifest.json")
            if os.path.exists(manifest_path):
                try:
                    with open(manifest_path, 'r', encoding='utf-8') as f:
                        manifest = json.load(f)
                    print(f"  📦 {ext} - {manifest.get('name', 'Unknown')} v{manifest.get('version', 'Unknown')}")
                except:
                    print(f"  📦 {ext} - Invalid manifest")
            else:
                print(f"  📦 {ext} - No manifest.json")
        else:
            print(f"  📦 {ext}")

def list_all_extensions():
    """Показує розширення у всіх профілях"""
    profiles_dir = "profiles"
    if not os.path.exists(profiles_dir):
        print("❌ Profiles directory not found!")
        return
    
    profiles = [d for d in os.listdir(profiles_dir) 
               if d.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, d))]
    
    for profile in sorted(profiles):
        profile_path = os.path.join(profiles_dir, profile)
        list_extensions_in_profile(profile_path)
        print()

def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python add_extension.py <extension_path> [profile_name]")
        print("  python add_extension.py --list")
        print("  python add_extension.py --list-all")
        print("\nExamples:")
        print("  python add_extension.py extension.crx")
        print("  python add_extension.py /path/to/extension_folder")
        print("  python add_extension.py extension.crx prof_1")
        print("  python add_extension.py --list prof_1")
        return
    
    if sys.argv[1] == "--list":
        if len(sys.argv) > 2:
            profile_name = sys.argv[2]
            profile_path = os.path.join("profiles", profile_name)
            if os.path.exists(profile_path):
                list_extensions_in_profile(profile_path)
            else:
                print(f"❌ Profile {profile_name} not found!")
        else:
            print("Please specify profile name: python add_extension.py --list prof_1")
        return
    
    if sys.argv[1] == "--list-all":
        list_all_extensions()
        return
    
    extension_path = sys.argv[1]
    
    if not os.path.exists(extension_path):
        print(f"❌ Extension path not found: {extension_path}")
        return
    
    if len(sys.argv) > 2:
        # Додаємо до конкретного профілю
        profile_name = sys.argv[2]
        profile_path = os.path.join("profiles", profile_name)
        if os.path.exists(profile_path):
            add_extension_to_profile(profile_path, extension_path)
        else:
            print(f"❌ Profile {profile_name} not found!")
    else:
        # Додаємо до всіх профілів
        add_extension_to_all_profiles(extension_path)

if __name__ == "__main__":
    main() 