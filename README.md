# Supplier Profile Scraper

A modern, modular Python web scraper designed to extract verified supplier profiles (Video Editors and Thumbnail Designers) from creative platforms like Behance. Features intelligent pagination, strict validation rules, and configurable provider management.

## ✨ Features

- 🔄 **Multi-page scraping** - Automatically paginate through multiple pages to collect up to 1000+ profiles
- 🧩 **Modular provider system** - Easy to add new platforms (Dribbble, 99designs, etc.)
- ⚙️ **Configuration-based control** - Enable/disable providers and adjust settings via JSON
- 🔍 **Advanced filtering** - Removes brand names, validates role types, filters incomplete data
- 📊 **Progress tracking** - Real-time progress indicators and detailed logging
- 🛡️ **Anti-detection** - Respectful scraping with delays and human-like behavior
- 💾 **Clean CSV output** - Only essential columns: name, email, profile_link, role_type

## Prerequisites

- **Python 3.7+** 
- **Google Chrome browser**
- Internet connection

## 🚀 Quick Start

### 1. Environment Setup

```bash
# Clone or download the project
cd web-scraper

# Create and activate virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# .\venv\Scripts\activate  # Windows PowerShell

# Install dependencies
pip install selenium webdriver-manager
```

### 2. Configuration

The scraper is configured via `config.json`. Key settings:

```json
{
    "target_profiles": 1000,        // Total profiles to collect
    "max_profiles_per_role": 500,   // Max per role type
    "providers": [
        {
            "name": "Behance",
            "enabled": true,         // ← Set to false to disable
            "provider_module": "behance",
            "role_queries": {
                "Video Editor": "video editor",
                "Thumbnail Designer": "thumbnail designer"
            }
        }
    ]
}
```

### 3. Run the Scraper

```bash
python3 scraper.py
```

## 📊 Sample Output

The scraper will show real-time progress:

```
🎯 Target: 1000 total profiles
📄 Loading page 1...
✅ Extracted: John Smith (@johnsmith_video)
📊 Page 1: Added 24 new profiles (Total: 24)
📄 Loading page 2...
✅ Extracted: Sarah Designer (@sarahdesigns)
[SUCCESS] Added profile: Sarah Designer (47/1000)
🎉 Target of 1000 profiles reached! Stopping scraper.
```

Final output: `output.csv`
```csv
name,email,profile_link,role_type
John Smith,,https://www.behance.net/johnsmith_video,Video Editor
Sarah Designer,,https://www.behance.net/sarahdesigns,Thumbnail Designer
```

## 🔧 Advanced Configuration

### Provider Management

Enable/disable providers easily:

```json
{
    "providers": [
        {
            "name": "Behance",
            "enabled": true,           // ← Toggle providers
            "provider_module": "behance",
            "base_url": "https://www.behance.net/search/users",
            "search_template": "?search=",
            "role_queries": {
                "Video Editor": "video editor",
                "Thumbnail Designer": "thumbnail designer"
            }
        }
    ]
}
```

### Filtering Rules

The scraper automatically filters out:
- **Brand names**: Studio, Media, Agency, Productions, Designs, Labs, Official, Channel, Team, LLC, Inc, Ltd, etc.
- **Wrong roles**: Web designers when searching for thumbnail designers
- **Incomplete data**: Missing names, placeholder emails, broken links
- **Duplicates**: Same profile URLs across pages

### Scaling Options

For larger scraping operations:

```json
{
    "target_profiles": 5000,        // Increase target
    "max_profiles_per_role": 2500,  // Increase per-role limit
}
```

**Performance Notes:**
- ~24 profiles per page on Behance
- ~2 second delay between pages (respectful scraping)
- ~1000 profiles takes approximately 15-20 minutes
- Automatic duplicate detection across pagination

## 🏗️ Architecture

### Modular Provider System

```
scraper/
├── scraper.py              # Main orchestrator
├── config.json             # Configuration
├── utils.py                # Validation & CSV utilities
└── providers/              # Modular provider system
    ├── __init__.py         # Provider registry
    └── behance_scraper.py  # Behance-specific logic
```

### Adding New Providers

1. Create `providers/new_platform_scraper.py`
2. Implement required functions:
   ```python
   def process_profiles(driver, config, url, role, max_profiles=500):
       # Your scraping logic here
       return list_of_profiles
   
   def is_compatible_url(url):
       return 'yourplatform.com' in url.lower()
   ```
3. Register in `providers/__init__.py`
4. Add configuration to `config.json`

## 🚨 Troubleshooting

### Chrome Driver Issues
The scraper uses `webdriver-manager` to automatically download and manage ChromeDriver. If you encounter issues:

```bash
# Clear webdriver cache
rm -rf ~/.wdm  # Linux/macOS
# del %USERPROFILE%\.wdm /s /q  # Windows
```

### Common Issues

**No profiles found:**
- Check if the target platform has changed their layout
- Verify your internet connection
- Ensure the provider is enabled in config.json

**High memory usage:**
- Reduce `target_profiles` and `max_profiles_per_role`
- The scraper processes profiles in batches to manage memory

**Rate limiting:**
- Increase delays between pages in provider modules
- Reduce concurrent requests

## 📈 Performance & Limits

| Platform | Profiles/Page | Est. Time/1000 | Max Realistic |
|----------|---------------|----------------|---------------|
| Behance  | ~24           | 15-20 min     | 5000+         |

**Respectful Scraping:**
- 2-5 second delays between requests
- Headless browser mode
- User-agent rotation
- Automatic retry on failures

### Code Style
- Follow PEP 8
- Add type hints where possible
- Include docstrings for functions
- Use meaningful variable names

## 📄 License

This project is for educational and research purposes. Please respect the terms of service of the platforms you're scraping and use responsibly.

## 🔗 Related Tools

- [Selenium Documentation](https://selenium-python.readthedocs.io/)
- [Chrome DevTools](https://developer.chrome.com/docs/devtools/) - For inspecting page structures
- [JSON Validator](https://jsonlint.com/) - For validating config.json

---

**Happy Scraping! 🕷️**