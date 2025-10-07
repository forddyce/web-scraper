#!/usr/bin/env python3
"""
Behance provider for the web scraper
Handles Behance-specific data extraction using JSON parsing
"""

import time
import re
import json
from selenium.common.exceptions import WebDriverException

def extract_behance_users(driver, query, page_num=1):
    """Extract user data from a Behance search page using JSON parsing"""
    url = f"https://www.behance.net/search/users?search={query.replace(' ', '%20')}&page={page_num}"
    print(f"Loading Behance URL: {url}")
    
    try:
        driver.get(url)
        time.sleep(5)
        
        page_source = driver.page_source
        
        # Find all script tags with type="application/json"
        json_scripts = re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', page_source, re.DOTALL)
        
        users_data = []
        
        for script_content in json_scripts:
            try:
                data = json.loads(script_content)
                
                # Check if this JSON has the search.users.search.nodes structure
                if (isinstance(data, dict) and 
                    'search' in data and 
                    isinstance(data['search'], dict) and
                    'users' in data['search'] and
                    isinstance(data['search']['users'], dict) and
                    'search' in data['search']['users'] and
                    isinstance(data['search']['users']['search'], dict) and
                    'nodes' in data['search']['users']['search']):
                    
                    print("Found Behance users data!")
                    nodes = data['search']['users']['search']['nodes']
                    
                    for node in nodes:
                        try:
                            # Extract basic profile data
                            profile_record = {
                                'name': node.get('displayName', '').strip(),
                                'email': None,  # Behance doesn't expose emails publicly
                                'profile_link': node.get('url', ''),
                                'role_type': query,
                                # Additional data for internal use (not in final CSV)
                                'username': node.get('username', ''),
                                'location': node.get('location', ''),
                                'country': node.get('country', ''),
                                'isAvailableFreelance': node.get('availabilityInfo', {}).get('isAvailableFreelance', False),
                                'isAvailableFullTime': node.get('availabilityInfo', {}).get('isAvailableFullTime', False),
                                'availabilityTimeline': node.get('availabilityInfo', {}).get('availabilityTimeline', ''),
                                'stats': {
                                    'followers': node.get('stats', {}).get('followers', 0),
                                    'appreciations': node.get('stats', {}).get('appreciations', 0),
                                    'views': node.get('stats', {}).get('views', 0)
                                }
                            }
                            
                            # Get profile image
                            if 'images' in node and 'allAvailable' in node['images']:
                                for img in node['images']['allAvailable']:
                                    if img.get('width') == 100:
                                        profile_record['profileImage'] = img.get('url', '')
                                        break
                            
                            # Add freelance info if available
                            if 'freelanceProjectUserInfo' in node:
                                profile_record['freelanceInfo'] = {
                                    'completedProjectCount': node['freelanceProjectUserInfo'].get('completedProjectCount', 0),
                                    'reviews': node['freelanceProjectUserInfo'].get('reviews', [])
                                }
                            
                            # Only add if we have valid data
                            if profile_record['name'] and profile_record['profile_link']:
                                users_data.append(profile_record)
                                print(f"✅ Extracted: {profile_record['name']} (@{profile_record['username']})")
                                
                        except Exception as e:
                            print(f"❌ Error extracting user data: {e}")
                            continue
                    
                    break  # Found the right JSON, no need to check others
                    
            except json.JSONDecodeError:
                continue
        
        return users_data
        
    except Exception as e:
        print(f"Error extracting Behance users: {e}")
        return []


def is_compatible_url(url):
    """Check if this provider can handle the given URL"""
    return 'behance.net' in url.lower()


def process_profiles(driver, provider_config, search_url, role_type, max_profiles=100):
    """Main entry point for Behance profile processing with pagination"""
    all_users = []
    page_num = 1
    max_pages = 5  # Safety limit to prevent infinite loops
    profiles_per_page = 24  # Behance typically shows 24 profiles per page
    
    print(f"🎯 Target: {max_profiles} profiles for '{role_type}'")
    
    while len(all_users) < max_profiles and page_num <= max_pages:
        print(f"\n📄 Loading page {page_num}...")
        
        page_users = extract_behance_users(driver, role_type, page_num)
        
        if not page_users:
            print(f"No more users found on page {page_num}. Stopping pagination.")
            break
        
        # Add new users (avoid duplicates)
        new_users_count = 0
        for user in page_users:
            # Check if we already have this profile
            if not any(existing['profile_link'] == user['profile_link'] for existing in all_users):
                all_users.append(user)
                new_users_count += 1
                
                if len(all_users) >= max_profiles:
                    print(f"✅ Reached target of {max_profiles} profiles!")
                    break
        
        print(f"📊 Page {page_num}: Added {new_users_count} new profiles (Total: {len(all_users)})")
        
        # If we got fewer users than expected, we might be at the end
        if len(page_users) < profiles_per_page:
            print(f"Page {page_num} returned only {len(page_users)} profiles, likely reached end.")
            break
        
        page_num += 1
        
        # Add delay between pages to be respectful to the server
        time.sleep(2)
    
    print(f"🎉 Pagination complete! Collected {len(all_users)} profiles across {page_num - 1} pages.")
    return all_users