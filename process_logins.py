import re
import json

def parse_login_status(status_text):
    """Parse the login status text and return a list of (username, status) tuples."""
    lines = status_text.split('\n')
    logins = []
    
    for line in lines:
        # Match lines with either checkmark or cross followed by username
        match = re.match(r'([❌✅])\s+([^—]+)\s+—', line)
        if match:
            status = match.group(1)
            username = match.group(2).strip()
            logins.append((username, status == '✅'))
    
    return logins

def parse_credentials(cred_text):
    """Parse the credentials text and return a dict of {username: password}."""
    creds = {}
    current_user = None
    
    for line in cred_text.split('\n'):
        line = line.strip()
        if line.startswith('login:'):
            current_user = line.split(':', 1)[1].strip()
        elif line.startswith('password:') and current_user:
            password = line.split(':', 1)[1].strip()
            creds[current_user] = password
    
    return creds

def process_logins(login_status, creds_individual, creds_common):
    """Process login status and return a dict of {username: password}."""
    result = {}
    
    for username, is_active in login_status:
        if is_active:
            # Use common password for active accounts
            result[username] = 'Gerbera401483@'
        elif username in creds_individual:
            # Use individual password for inactive accounts
            result[username] = creds_individual[username]
    
    return result

def main():
    # Read the login status from file or use the provided text
    with open('login_status.txt', 'r', encoding='utf-8') as f:
        status_text = f.read()
    
    # Read individual credentials from file
    with open('individual_creds.txt', 'r', encoding='utf-8') as f:
        creds_individual = parse_credentials(f.read())
    
    # Parse login status
    login_status = parse_login_status(status_text)
    
    # Process logins
    result = process_logins(login_status, creds_individual, 'Gerbera401483@')
    
    # Save results to JSON
    with open('updated_credentials.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"Processed {len(result)} accounts. Results saved to updated_credentials.json")

if __name__ == "__main__":
    main()
