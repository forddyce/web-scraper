import time
import re
import json
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager

from utils import load_config, is_valid_name, is_valid_email, write_to_csv
from providers import get_provider_for_url

CONFIG = load_config()
if not CONFIG:
    print("FATAL: Could not load configuration. Exiting.")
    exit()

# Global set to track all scraped data (for easy deduplication)
# Structure: { profile_link: {name, email, role_type} }
SCRAPED_DATA = {} 

def setup_driver():
    """Initializes and returns a configured Selenium WebDriver."""
    print("Setting up Chrome WebDriver...")
    
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
    
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.set_page_load_timeout(60)
        return driver
    except WebDriverException as e:
        print(f"Error initializing WebDriver. Ensure ChromeDriver is installed and in your PATH.")
        print(f"Details: {e}")
        return None

def is_valid_profile_data(profile, config):
    """Validate profile data against business rules"""
    # Check if name exists and is valid
    if not profile.get('name') or not is_valid_name(profile['name'], config):
        return False
    
    # Check for placeholder emails
    email = profile.get('email', '')
    if email and email.lower() in ('test@test.com', 'placeholder@example.com', 'example@example.com'):
        return False
    
    # Check if profile link exists
    if not profile.get('profile_link'):
        return False
    
    # Check role type matches expected roles
    role_type = profile.get('role_type', '').lower()
    expected_roles = ['video editor', 'thumbnail designer']
    if not any(expected_role in role_type for expected_role in expected_roles):
        return False
    
    return True

def scroll_to_load_profiles(driver, max_scrolls=20):
    """Scrolls the page to trigger dynamic content loading (infinite scroll)."""
    last_height = driver.execute_script("return document.body.scrollHeight")
    scroll_count = 0
    
    print("Scrolling to load profiles...")
    while scroll_count < max_scrolls:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2) 
        new_height = driver.execute_script("return document.body.scrollHeight")
        
        if new_height == last_height:
            print(f"Finished scrolling after {scroll_count} iterations (no new content loaded).")
            break
            
        last_height = new_height
        scroll_count += 1
        
    return driver

def collect_profile_urls(driver, provider_config, search_url, required_role):
    """Navigates to the search page and collects unique profile URLs."""
    
    print(f"\n--- Harvesting URLs for {required_role} on {provider_config['name']} ---")
    print(f"Searching URL: {search_url}")
    
    # Check if we have a specialized provider for this URL
    provider_name, provider_funcs = get_provider_for_url(search_url)
    if provider_name and provider_funcs:
        print(f"Using specialized provider: {provider_name}")
        return provider_funcs['process_profiles'](driver, provider_config, search_url, required_role)
    
    # Fall back to traditional scraping for other platforms
    driver.get(search_url)
    
    # Add some debugging
    print(f"Page title: {driver.title}")
    print(f"Current URL: {driver.current_url}")
    
    try:
        # Wait for page to load
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, 'body'))
        )
        print("Page body loaded")
        
        # Additional wait for dynamic content
        time.sleep(3)
        
        # Try to find elements with any of the selectors
        selectors = [s.strip() for s in provider_config['profile_selector'].split(',')]
        found_elements = False
        
        for selector in selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"Found {len(elements)} elements with selector: {selector}")
                    found_elements = True
                    break
            except:
                continue
                
        if not found_elements:
            print("No elements found with configured selectors, but page loaded successfully")
            
    except TimeoutException:
        print(f"Timeout waiting for page to load")
        print("Checking if page loaded with alternative selectors...")
        
        # Try to find any links as fallback
        all_links = driver.find_elements(By.TAG_NAME, 'a')
        print(f"Total links found on page: {len(all_links)}")
        
        if len(all_links) == 0:
            print("No links found at all - page may not have loaded properly")
            return set()

    scroll_to_load_profiles(driver)
    
    profile_links = set()
    
    # Split multiple selectors by comma and try each one
    selectors = [s.strip() for s in provider_config['profile_selector'].split(',')]
    
    for selector in selectors:
        try:
            link_elements = driver.find_elements(By.CSS_SELECTOR, selector)
            print(f"Found {len(link_elements)} elements with selector: {selector}")
            
            for element in link_elements:
                href = element.get_attribute('href')
                if href:
                    # Clean the URL and add to set
                    clean_url = href.split('?')[0]  # Remove query parameters
                    profile_links.add(clean_url)
                    
        except Exception as e:
            print(f"Error with selector '{selector}': {e}")
            continue
    
    print(f"Found {len(profile_links)} unique potential profiles across all selectors.")
    
    # If still no profiles found, try a more generic approach
    if len(profile_links) == 0:
        print("No profiles found with configured selectors. Trying generic approach...")
        try:
            all_links = driver.find_elements(By.TAG_NAME, 'a')
            print(f"Found {len(all_links)} total links on page")
            
            # Look for links that might be profiles based on URL patterns
            for link in all_links:
                href = link.get_attribute('href')
                if href and any(pattern in href.lower() for pattern in ['/user', '/profile', '/creative', '/member']):
                    profile_links.add(href.split('?')[0])
                    
            print(f"Found {len(profile_links)} potential profile links using generic patterns")
            
        except Exception as e:
            print(f"Error in generic link discovery: {e}")
            
    return profile_links

def extract_profile_data(driver, profile_link, role_type):
    """Visits an individual profile and attempts to extract name and email."""
    
    try:
        driver.get(profile_link)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, 'body'))
        )
        
        full_name = "Unknown"
        try:
            # Try multiple selectors for name extraction
            name_selectors = [
                'h1.Profile-name', 
                'h1[data-test="profile-name-text"]',
                '.profile-name',
                '.user-name',
                'h1',
                '.display-name'
            ]
            
            for selector in name_selectors:
                try:
                    name_element = driver.find_element(By.CSS_SELECTOR, selector)
                    full_name = name_element.text.strip()
                    if full_name and full_name != "Unknown":
                        break
                except NoSuchElementException:
                    continue
                    
        except NoSuchElementException:
            # Fallback to page title
            if driver.title:
                full_name = driver.title.split('|')[0].strip()
        
        email = None
        page_text = driver.find_element(By.TAG_NAME, 'body').text 
        
        emails_found = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', page_text)
        
        if emails_found:
            email = emails_found[0].strip()
        

        if not is_valid_name(full_name, CONFIG):
            return None
        
        if not email or not is_valid_email(email):
            return None 

        profile_record = {
            'name': full_name,
            'email': email,
            'profile_link': profile_link,
            'role_type': role_type
        }
        
        return profile_record

    except TimeoutException:
        print(f"Skipping profile {profile_link} (Timeout).")
    except WebDriverException as e:
        print(f"Skipping profile {profile_link} (WebDriver Error: {e.msg[:50]}).")
    except Exception as e:
        print(f"An unexpected error occurred for {profile_link}: {e}")
        
    return None

def run_scraper():
    """Orchestrates the entire scraping process."""
    
    driver = setup_driver()
    if not driver:
        return
    
    total_profiles_processed = 0
    total_successful_scrapes = 0
    target_profiles = CONFIG.get('target_profiles', 100)
    max_profiles_per_role = CONFIG.get('max_profiles_per_role', 500)
    
    print(f"🎯 Target: {target_profiles} total profiles")
    
    try:
        for provider in CONFIG.get('providers', []):
            # Skip disabled providers
            if not provider.get('enabled', True):
                print(f"Skipping disabled provider: {provider['name']}")
                continue
                
            provider_name = provider['name']
            
            for role_type, query in provider['role_queries'].items():
                
                search_url = f"{provider['base_url']}{provider['search_template']}{query.replace(' ', '+')}"
                
                # Check if we have a specialized provider for this URL
                provider_module_name, provider_funcs = get_provider_for_url(search_url)
                
                if provider_module_name and provider_funcs:
                    print(f"Using specialized provider: {provider_module_name}")
                    # Try to pass max_profiles_per_role, fall back if the function doesn't accept it
                    try:
                        profile_data = provider_funcs['process_profiles'](driver, provider, search_url, role_type, max_profiles_per_role)
                    except TypeError:
                        # Fall back to old signature
                        profile_data = provider_funcs['process_profiles'](driver, provider, search_url, role_type)
                else:
                    # Fall back to traditional method
                    profile_data = collect_profile_urls(driver, provider, search_url, role_type)
                
                # Handle provider modules that return complete profile objects
                if isinstance(profile_data, list) and profile_data and isinstance(profile_data[0], dict):
                    print(f"Processing {len(profile_data)} complete profiles...")
                    
                    for profile in profile_data:
                        profile_link = profile.get('profile_link', '')
                        
                        if profile_link in SCRAPED_DATA:
                            continue
                            
                        total_profiles_processed += 1
                        
                        # Validate profile data
                        if is_valid_profile_data(profile, CONFIG):
                            SCRAPED_DATA[profile_link] = profile
                            total_successful_scrapes += 1
                            print(f"  [SUCCESS] Added profile: {profile['name']} ({total_successful_scrapes}/{target_profiles})")
                        else:
                            print(f"  [INVALID] Skipped profile: {profile.get('name', 'Unknown')} ({total_profiles_processed})")
                        
                        if total_successful_scrapes >= target_profiles:
                            print(f"\n🎉 Target of {target_profiles} profiles reached! Stopping scraper.")
                            break
                
                # Handle traditional scraping for other platforms
                else:
                    profile_links = profile_data if isinstance(profile_data, set) else set()
                    print(f"Starting detailed extraction for {len(profile_links)} profiles...")
                    
                    for i, link in enumerate(profile_links):
                        if link in SCRAPED_DATA:
                            continue
                            
                        total_profiles_processed += 1
                        
                        profile_data_single = extract_profile_data(driver, link, role_type)
                        
                        if profile_data_single and is_valid_profile_data(profile_data_single, CONFIG):
                            SCRAPED_DATA[link] = profile_data_single
                            total_successful_scrapes += 1
                            print(f"  [SUCCESS] Scraped: {profile_data_single['name']} ({i+1}/{len(profile_links)})")
                        else:
                            print(f"  [INVALID] Skipped profile link ({i+1}/{len(profile_links)})")
                        
                        time.sleep(1) 
                        
                        if total_successful_scrapes >= target_profiles:
                            print(f"\n🎉 Target of {target_profiles} profiles reached! Stopping scraper.")
                            break
                
                if total_successful_scrapes >= target_profiles:
                    break
            
            if total_successful_scrapes >= target_profiles:
                break

    finally:
        if driver:
            driver.quit()
            print("\nWebDriver closed.")
            
        final_list = list(SCRAPED_DATA.values())
        if final_list:
            write_to_csv(final_list, CONFIG)
        
        print(f"\n--- SCRAPING SUMMARY ---")
        print(f"Total Unique Valid Profiles Found: {len(final_list)}")
        print(f"Total Profiles Processed: {total_profiles_processed}")
        print(f"Target Achievement: {len(final_list)}/{target_profiles} ({len(final_list)/target_profiles*100:.1f}%)")


if __name__ == '__main__':
    run_scraper()