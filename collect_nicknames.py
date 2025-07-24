import os
import json

profiles_dir = "profiles"
output_file = "all_nicknames.txt"
nickname_keys = ["username", "nickname", "user", "login"]

nicknames = []

for profile in os.listdir(profiles_dir):
    profile_path = os.path.join(profiles_dir, profile)
    log_path = os.path.join(profile_path, "log.json")
    if os.path.isdir(profile_path) and os.path.exists(log_path):
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Try to find a nickname in known keys
                nickname = None
                for key in nickname_keys:
                    if key in data:
                        nickname = data[key]
                        break
                if nickname:
                    nicknames.append(f"{profile}: {nickname}")
                else:
                    nicknames.append(f"{profile}: [NO NICKNAME FOUND]")
        except Exception as e:
            nicknames.append(f"{profile}: [ERROR: {e}]")

with open(output_file, "w", encoding="utf-8") as f:
    for line in nicknames:
        f.write(line + "\n")

print(f"Nicknames collected in {output_file}") 