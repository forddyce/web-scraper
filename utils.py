import json
import re
import csv
from typing import List, Dict, Any

EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

def load_config(file_path: str = 'config.json') -> Dict[str, Any]:
    """Loads the configuration settings from the specified JSON file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: Configuration file '{file_path}' not found.")
        return {}
    except json.JSONDecodeError:
        print(f"Error: Invalid JSON format in '{file_path}'.")
        return {}


def is_valid_email(email: str) -> bool:
    """Checks if the string is a valid email address and not a placeholder."""
    if not email or email.lower() in ('test@test.com', 'placeholder@example.com'):
        return False
    return re.match(EMAIL_REGEX, email) is not None

def is_valid_name(full_name: str, config: Dict[str, Any]) -> bool:
    """Checks if the name is NOT a brand name based on keywords and prefixes."""
    
    if not full_name:
        return False

    name_lower = full_name.lower().strip()
    
    prefix = config.get("invalid_name_prefix", "").lower()
    if prefix and name_lower.startswith(prefix.lower()):
        return False
        
    invalid_keywords = [k.lower() for k in config.get("invalid_name_keywords", [])]
    
    for keyword in invalid_keywords:
        if re.search(r'\b' + re.escape(keyword) + r'\b', name_lower) or keyword in name_lower:
            return False
            
    if len(name_lower) < 2:
        return False

    return True

def write_to_csv(data: List[Dict[str, str]], config: Dict[str, Any], filename: str = 'output.csv'):
    """Writes the list of valid profile data to a CSV file."""
    
    if not data:
        print("No valid data to write to CSV.")
        return

    # Use columns from config, fallback to basic columns
    fieldnames = config.get('csv_columns', ['name', 'email', 'profile_link', 'role_type'])
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            
            # Extract only the required columns
            filtered_data = []
            for profile in data:
                filtered_profile = {}
                for field in fieldnames:
                    filtered_profile[field] = profile.get(field, '')
                filtered_data.append(filtered_profile)
            
            writer.writerows(filtered_data)
            
        print(f"\n✅ Successfully wrote {len(data)} profiles to {filename}")

    except IOError as e:
        print(f"Error writing to CSV file '{filename}': {e}")