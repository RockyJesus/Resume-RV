import os
import json
import time
import re
import random
import requests
import logging
from datetime import datetime
from bs4 import BeautifulSoup
from pdfminer.high_level import extract_text
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def save_to_json(data, filename_prefix="linkedin_profile"):
    """Save data to a JSON file with timestamp.
    
    Args:
        data: The data to save (must be JSON serializable)
        filename_prefix: Prefix for the output filename
        
    Returns:
        str: Path to the saved file, or None if saving failed
    """
    try:
        # Create output directory if it doesn't exist
        output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'debug')
        os.makedirs(output_dir, exist_ok=True)
        
        # Create filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}.json"
        filepath = os.path.join(output_dir, filename)
        
        # Save to JSON file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            
        logger.info(f"Saved data to {filepath}")
        return filepath
    except Exception as e:
        logger.error(f"Error saving to JSON: {str(e)}")
        return None

# --------------------------
# 1. Resume Parsing
# --------------------------



def extract_text_from_pdf(pdf_path):
    print(f"\n=== [DEBUG] extract_text_from_pdf() called with: {pdf_path} ===")
    print(f"[DEBUG] File exists: {os.path.exists(pdf_path)}")
    print(f"[DEBUG] File size: {os.path.getsize(pdf_path) if os.path.exists(pdf_path) else 0} bytes")
    print(f"[DEBUG] Current working directory: {os.getcwd()}")
    print(f"[DEBUG] Absolute path: {os.path.abspath(pdf_path)}")
    
    # First try with PyPDF2
    try:
        from PyPDF2 import PdfReader
        print("Trying PyPDF2...")
        reader = PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        if text.strip():
            print("Successfully extracted text using PyPDF2")
            return text
        raise ValueError("PyPDF2 returned empty text")
    except Exception as e1:
        print(f"PyPDF2 failed: {str(e1)}")
    
    # If PyPDF2 fails, try pdfminer
    try:
        print("Trying pdfminer...")
        text = extract_text(pdf_path)
        if text.strip():
            print("Successfully extracted text using pdfminer")
            return text
        raise ValueError("pdfminer returned empty text")
    except Exception as e2:
        print(f"pdfminer failed: {str(e2)}")
    
    # If both fail, try reading as binary
    try:
        print("Trying binary read...")
        with open(pdf_path, 'rb') as f:
            content = f.read()
            if b'%PDF-' not in content[:1024]:
                raise ValueError("File doesn't appear to be a valid PDF")
            return "[PDF content detected but couldn't extract text]"
    except Exception as e3:
        print(f"Binary read failed: {str(e3)}")
    
    return "[Could not extract text from PDF - file may be corrupted or password protected]"

def parse_resume(text):
    print("\n=== Parsing Resume Text ===")
    
    # Basic data structure
    resume_data = {
        "name": "",
        "email": "",
        "phone": "",
        "experience": [],
        "education": [],
        "skills": [],
        "languages": [],
        "certifications": []
    }
    
    try:
        # Basic info extraction
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        
        # Extract name (first non-empty line)
        resume_data["name"] = lines[0] if lines else ""
        
        # Extract email and phone using regex
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        phone_pattern = r'(\+\d{1,3}[- ]?)?\d{10}'
        
        # Try to find structured sections first
        try:
            # Look for standard section headers
            section_indices = {}
            for i, line in enumerate(lines):
                line_lower = line.lower()
                if "about" in line_lower or "summary" in line_lower:
                    section_indices["about"] = i
                elif "experience" in line_lower or "work" in line_lower:
                    section_indices["experience"] = i
                elif "education" in line_lower:
                    section_indices["education"] = i
                elif "skill" in line_lower:
                    section_indices["skills"] = i
                elif "certif" in line_lower:
                    section_indices["certifications"] = i
                elif "project" in line_lower:
                    section_indices["projects"] = i
            
            # Process each section if found
            section_order = sorted(section_indices.items(), key=lambda x: x[1])
            
            for i in range(len(section_order)):
                section_name, start_idx = section_order[i]
                end_idx = section_order[i+1][1] if i+1 < len(section_order) else len(lines)
                
                section_content = lines[start_idx+1:end_idx]
                section_content = [line for line in section_content if line.strip()]
                
                if section_name == "about" and section_content:
                    resume_data["summary"] = " ".join(section_content)
                elif section_name == "experience" and section_content:
                    resume_data["experience"] = section_content
                elif section_name == "education" and section_content:
                    resume_data["education"] = section_content
                elif section_name == "skills" and section_content:
                    # Split skills by common delimiters
                    skills = []
                    for line in section_content:
                        # Split by comma, slash, or bullet points
                        line_skills = re.split(r'[,•·\-\*\|]', line)
                        skills.extend([s.strip() for s in line_skills if s.strip()])
                    resume_data["skills"] = skills
                
        except Exception as e:
            print(f"Error in structured parsing: {str(e)}")
            # Fall back to simple parsing if structured parsing fails
            current_section = None
            for line in lines:
                line_lower = line.lower()
                
                # Update current section
                if "experience" in line_lower or "work" in line_lower:
                    current_section = "experience"
                    continue
                elif "education" in line_lower:
                    current_section = "education"
                    continue
                elif "skill" in line_lower:
                    current_section = "skills"
                    continue
                elif "about" in line_lower or "summary" in line_lower:
                    current_section = "summary"
                    continue
                    
                # Add content to current section
                if current_section == "experience" and line.strip() and len(line) > 5:
                    resume_data["experience"].append(line.strip())
                elif current_section == "education" and line.strip() and len(line) > 5:
                    resume_data["education"].append(line.strip())
                elif current_section == "skills" and line.strip() and len(line) > 2:
                    resume_data["skills"].extend([s.strip() for s in re.split(r'[,•·\-\*\|]', line) if s.strip()])
                elif current_section == "summary" and line.strip():
                    if resume_data["summary"]:
                        resume_data["summary"] += " " + line.strip()
                    else:
                        resume_data["summary"] = line.strip()
        
        # Clean up and standardize the extracted data
        if not resume_data["summary"] and resume_data.get("experience"):
            resume_data["summary"] = " ".join(resume_data["experience"][:2])
            
        # Extract contact information
        for line in lines:
            # Check for email
            email_match = re.search(email_pattern, line)
            if email_match and not resume_data["email"]:
                resume_data["email"] = email_match.group(0)
                
            # Check for phone
            phone_match = re.search(phone_pattern, line)
            if phone_match and not resume_data["phone"]:
                resume_data["phone"] = phone_match.group(0)
        
        # Clean up skills
        if resume_data["skills"]:
            # Remove duplicates while preserving order
            seen = set()
            resume_data["skills"] = [x for x in resume_data["skills"] 
                                   if not (x in seen or seen.add(x))]
        
        logger.info(f"Extracted resume data: {json.dumps(resume_data, indent=2, ensure_ascii=False)}")
        return resume_data
        
    except Exception as e:
        error_msg = f"Error in parse_resume: {str(e)}"
        logger.error(error_msg)
        # Return basic info if available
        if resume_data["name"] or resume_data["email"] or resume_data["phone"]:
            return resume_data
        # If we couldn't extract anything useful, return the first few lines as a fallback
        return {"raw_text": "\n".join(lines[:20]) if 'lines' in locals() and len(lines) > 0 else "No content found"}

# --------------------------
# 2. GitHub Scraper
# --------------------------
def get_github_token():
    """Get GitHub token from environment variable if available."""
    return os.environ.get('GITHUB_TOKEN')

def make_github_request(url, headers=None):
    """Make a request to GitHub with rate limiting and retries."""
    if headers is None:
        headers = {}
    
    # Add GitHub token if available
    token = get_github_token()
    if token:
        headers['Authorization'] = f'token {token}'
    
    try:
        response = requests.get(url, headers=headers)
        
        # Handle rate limiting
        if response.status_code == 403 and 'X-RateLimit-Remaining' in response.headers:
            if int(response.headers['X-RateLimit-Remaining']) == 0:
                reset_time = int(response.headers.get('X-RateLimit-Reset', 0))
                wait_time = max(0, reset_time - int(time.time()))
                if wait_time > 0:
                    print(f"Rate limit reached. Waiting for {wait_time} seconds...")
                    time.sleep(wait_time + 5)  # Add buffer time
                    return make_github_request(url, headers)
        
        response.raise_for_status()
        return response
    except requests.exceptions.RequestException as e:
        error_msg = f"Error making request to {url}: {str(e)}"
        logger.error(error_msg)
        return None

def scrape_github(username):
    """
    Scrape GitHub profile and repository information.
    
    Args:
        username (str): GitHub username
        
    Returns:
        dict: Dictionary containing GitHub profile and repository data
    """
    logger.info(f"Scraping GitHub profile for {username}...")
    print(f"\n=== Scraping GitHub profile for {username} ===")
    
    # Initialize result structure
    github_data = {
        'username': username,
        'profile': {},
        'repositories': [],
        'stats': {
            'total_repos': 0,
            'total_stars': 0,
            'total_forks': 0,
            'total_watchers': 0,
            'languages_used': set(),
            'has_pinned_repos': False
        },
        'analysis': {
            'profile_completeness': 0,
            'activity_level': 'low',
            'code_quality_indicators': [],
            'community_engagement': 0
        }
    }
    
    try:
        # Get user profile
        user_url = f"https://api.github.com/users/{username}"
        user_response = make_github_request(user_url)
        
        if not user_response or user_response.status_code != 200:
            error_msg = f"Error: Could not fetch profile for {username}"
            logger.error(error_msg)
            return github_data
            
        user_data = user_response.json()
        
        # Print basic profile info
        print(f"\n=== GitHub Profile: {username} ===")
        print(f"Name: {user_data.get('name', 'Not provided')}")
        print(f"Bio: {user_data.get('bio', 'Not provided')}")
        print(f"Location: {user_data.get('location', 'Not provided')}")
        print(f"Company: {user_data.get('company', 'Not provided')}")
        print(f"Public Repos: {user_data.get('public_repos', 0)}")
        print(f"Followers: {user_data.get('followers', 0)}")
        print(f"Following: {user_data.get('following', 0)}")
        print("=" * 40 + "\n")
        
        # Update profile info
        github_data['profile'] = {
            'name': user_data.get('name', ''),
            'bio': user_data.get('bio', ''),
            'location': user_data.get('location', ''),
            'company': user_data.get('company', ''),
            'blog': user_data.get('blog', ''),
            'email': user_data.get('email', ''),
            'public_repos': user_data.get('public_repos', 0),
            'public_gists': user_data.get('public_gists', 0),
            'followers': user_data.get('followers', 0),
            'following': user_data.get('following', 0),
            'created_at': user_data.get('created_at', ''),
            'updated_at': user_data.get('updated_at', ''),
            'avatar_url': user_data.get('avatar_url', ''),
            'html_url': user_data.get('html_url', '')
        }
        
        # Get repositories
        repos_url = user_data.get('repos_url')
        if repos_url:
            print(f"Fetching repositories for {username}...")
            page = 1
            per_page = 100
            all_repos = []
            
            while True:
                repos_response = make_github_request(f"{repos_url}?page={page}&per_page={per_page}&sort=updated")
                if not repos_response or repos_response.status_code != 200:
                    print(f"  - Failed to fetch repositories (page {page})")
                    break
                    
                repos_data = repos_response.json()
                if not repos_data or len(repos_data) == 0:
                    break
                    
                all_repos.extend(repos_data)
                print(f"  - Fetched {len(repos_data)} repositories (page {page})")
                page += 1
                
                # Be nice to GitHub API
                time.sleep(1)
            
            # Process each repository
            print(f"\n=== Repositories ({len(all_repos)}) ===")
            for repo in all_repos:
                repo_info = {
                    'name': repo.get('name', ''),
                    'full_name': repo.get('full_name', ''),
                    'description': repo.get('description', 'No description'),
                    'html_url': repo.get('html_url', ''),
                    'created_at': repo.get('created_at', ''),
                    'updated_at': repo.get('updated_at', ''),
                    'pushed_at': repo.get('pushed_at', ''),
                    'language': repo.get('language', 'Not specified'),
                    'stargazers_count': repo.get('stargazers_count', 0),
                    'watchers_count': repo.get('watchers_count', 0),
                    'forks_count': repo.get('forks_count', 0),
                    'open_issues_count': repo.get('open_issues_count', 0),
                    'has_issues': repo.get('has_issues', False),
                    'has_wiki': repo.get('has_wiki', False),
                    'license': repo.get('license', {}).get('name', '') if repo.get('license') else 'None',
                    'topics': repo.get('topics', []),
                }
                
                # Print repository info
                print(f"\nRepository: {repo_info['name']}")
                print(f"  - Description: {repo_info['description']}")
                print(f"  - Language: {repo_info['language']}")
                print(f"  - Stars: {repo_info['stargazers_count']}, Forks: {repo_info['forks_count']}")
                print(f"  - Updated: {repo_info['updated_at']}")
                print(f"  - URL: {repo_info['html_url']}")
                
                # Update stats
                github_data['repositories'].append(repo_info)
                github_data['stats']['total_repos'] += 1
                github_data['stats']['total_stars'] += repo_info['stargazers_count']
                github_data['stats']['total_forks'] += repo_info['forks_count']
                github_data['stats']['total_watchers'] += repo_info['watchers_count']
                
                if repo_info['language'] and repo_info['language'] != 'Not specified':
                    github_data['stats']['languages_used'].add(repo_info['language'])
        
        # Convert set to list for JSON serialization
        github_data['stats']['languages_used'] = list(github_data['stats']['languages_used'])
        
        # Print summary
        print("\n" + "="*40)
        print("=== Summary ===")
        print(f"Total Repositories: {github_data['stats']['total_repos']}")
        print(f"Total Stars: {github_data['stats']['total_stars']}")
        print(f"Total Forks: {github_data['stats']['total_forks']}")
        print(f"Languages Used: {', '.join(github_data['stats']['languages_used']) or 'None'}")
        print("="*40 + "\n")
        
        # Calculate profile completeness
        completeness_score = 0
        if github_data['profile']['name']: completeness_score += 10
        if github_data['profile']['bio']: completeness_score += 10
        if github_data['profile']['location']: completeness_score += 5
        if github_data['profile']['company']: completeness_score += 5
        if github_data['profile']['blog']: completeness_score += 5
        if github_data['profile']['email']: completeness_score += 5
        github_data['analysis']['profile_completeness'] = min(100, completeness_score * 2)
        
        # Calculate activity level
        if github_data['profile']['public_repos'] > 20:
            github_data['analysis']['activity_level'] = 'high'
        elif github_data['profile']['public_repos'] > 5:
            github_data['analysis']['activity_level'] = 'medium'
        
        # Add code quality indicators
        if github_data['stats']['total_stars'] > 10:
            github_data['analysis']['code_quality_indicators'].append('popular_repositories')
        if len(github_data['stats']['languages_used']) > 3:
            github_data['analysis']['code_quality_indicators'].append('diverse_tech_stack')
        
        # Calculate community engagement
        engagement = 0
        if github_data['profile']['followers'] > 10: engagement += 20
        if github_data['profile']['following'] > 10: engagement += 10
        if github_data['stats']['total_forks'] > 5: engagement += 20
        if github_data['stats']['total_watchers'] > 10: engagement += 10
        github_data['analysis']['community_engagement'] = min(100, engagement)
        
        print("GitHub data scraped successfully")

        import json
        import os
        from datetime import datetime
        
        # Create output directory if it doesn't exist
        output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'output')
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(output_dir, f"github_{username}_{timestamp}.json")
        
        # Save to file
        with open(output_file, 'w', encoding='utf-8') as f:
            print(json.dumps(github_data, indent=4, ensure_ascii=False))
        
        print(f"GitHub data saved to: {output_file}")
        return github_data
        
    except Exception as e:
        print(f"Error scraping GitHub: {str(e)}")
        import traceback
        traceback.print_exc()
        return github_data

# --------------------------
# 3. LinkedIn Scraper (Simplified - avoid exposing login credentials here)
# --------------------------
# --------------------------
# 3. LinkedIn Scraper
# --------------------------
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import time, re, json

def extract_connections(driver):
    """Extract connection count from profile"""
    try:
        # Try different selectors to find the connections text
        selectors = [
            "//span[contains(@class, 'top-card__subline-item') and contains(., 'connections')]",
            "//span[contains(@class, 't-bold') and contains(., 'connections')]",
            "//a[contains(@href, 'connections')]//span[contains(@class, 't-bold')]",
            "//span[contains(., 'connections')]"
        ]
        
        for selector in selectors:
            try:
                element = WebDriverWait(driver, 3).until(
                    EC.visibility_of_element_located((By.XPATH, selector))
                )
                if element and element.text.strip():
                    return element.text.strip()
            except:
                continue
                
        # Fallback to text search if no element found
        full_text = driver.page_source
        match = re.search(r'(\d[\d,]*\+?)\s*connections?', full_text, re.IGNORECASE)
        if match:
            return f"{match.group(1)} connections"
            
        return "0 connections"
    except Exception as e:
        print(f"⚠ Error extracting connections: {str(e)}")
        return "0 connections"

def extract_skills(driver):
    """Extract skills from profile"""
    try:
        skills = []
        # Try to find skills section
        skill_elements = driver.find_elements(
            By.CSS_SELECTOR,
            "li.pv-skill-category-entity__skill-wrapper, " + 
            "li.pvs-list__paged-list-item, " +
            "span.pv-skill-category__skill-name"
        )
        
        for skill in skill_elements[:20]:  # Limit to top 20 skills
            try:
                skill_name = skill.text.strip()
                if skill_name and skill_name not in skills:
                    skills.append(skill_name)
            except:
                continue
                
        return skills
    except Exception as e:
        print(f"⚠ Error extracting skills: {str(e)}")
        return []

def extract_posts(driver, max_posts=5):
    """Extract recent posts and activity"""
    try:
        posts = []
        post_elements = driver.find_elements(
            By.CSS_SELECTOR,
            ".occludable-update, " +
            ".feed-shared-update-v2, " +
            ".profile-creator-shared-feed-update"
        )[:max_posts]
        
        for i, post in enumerate(post_elements, 1):
            try:
                content = post.find_element(
                    By.CSS_SELECTOR,
                    ".update-components-text, " +
                    ".feed-shared-text, " +
                    ".update-components-update-v2__commentary"
                ).text.strip()
                
                # Try to get engagement metrics
                try:
                    reactions = post.find_element(
                        By.CSS_SELECTOR,
                        ".social-details-social-counts__reactions-count"
                    ).text.strip() or "0"
                except:
                    reactions = "0"
                    
                posts.append({
                    'post_number': i,
                    'content': content,
                    'reactions': reactions,
                    'comments': 'N/A'  # LinkedIn typically hides comment counts
                })
            except Exception as e:
                print(f"⚠ Error extracting post {i}: {str(e)}")
                continue
                
        return {
            'total_posts_scraped': len(posts),
            'post_details': posts
        }
    except Exception as e:
        print(f"⚠ Error extracting posts: {str(e)}")
        return {'total_posts_scraped': 0, 'post_details': []}

def scrape_linkedin(profile_url, email, password):
    """
    Enhanced LinkedIn profile scraper with robust error handling and data extraction.
    
    Args:
        profile_url (str): LinkedIn profile URL
        email (str): LinkedIn login email
        password (str): LinkedIn login password
        
    Returns:
        dict: {
            'status': 'success'|'error'|'login_failed'|'verification_required',
            'data': {profile_data},
            'message': str
        }
    """
    logger.info(f"Scraping LinkedIn profile: {profile_url}")
    print("\n=== Starting LinkedIn Scraping ===")
    
    # Input validation
    if not all([email, password]):
        error_msg = "Error: LinkedIn email and password are required"
        logger.error(error_msg)
        return {'status': 'error', 'message': error_msg}
        
    if not profile_url or 'linkedin.com/in/' not in profile_url:
        error_msg = f"Error: Invalid LinkedIn profile URL: {profile_url}"
        logger.error(error_msg)
        return {'status': 'error', 'message': error_msg}
    
    # Configure Chrome options
    chrome_options = webdriver.ChromeOptions()
    
    # Browser settings
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--start-maximized')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_experimental_option('excludeSwitches', ['enable-automation', 'enable-logging'])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # User agent and language settings
    user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    chrome_options.add_argument(f'user-agent={user_agent}')
    chrome_options.add_argument('--lang=en-US,en;q=0.9')
    
    # Disable extensions and notifications
    chrome_options.add_argument('--disable-extensions')
    chrome_options.add_argument('--disable-notifications')
    chrome_options.add_argument('--disable-popup-blocking')
    
    driver = None
    try:
        # Initialize the Chrome driver
        print("🚀 Initializing Chrome WebDriver...")
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.set_page_load_timeout(30)
        
        # Execute CDP commands to prevent detection
        driver.execute_cdp_cmd('Network.setUserAgentOverride', {"userAgent": user_agent})
        driver.execute_script("""
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        window.navigator.chrome = {runtime: {}};
        """)
        
        # Login to LinkedIn
        print("🔐 Logging in to LinkedIn...")
        driver.get("https://www.linkedin.com/login")
        
        try:
            # Wait for login form
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.ID, "username"))
            )
            
            # Enter credentials
            email_field = driver.find_element(By.ID, "username")
            password_field = driver.find_element(By.ID, "password")
            email_field.clear()
            email_field.send_keys(email)
            password_field.clear()
            password_field.send_keys(password)
            
            # Click login button
            login_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
            login_button.click()
            
            # Wait for login to complete
            time.sleep(5)
            
            # Check for 2FA or verification
            if 'checkpoint/challenge' in driver.current_url:
                return {
                    'status': 'verification_required',
                    'message': 'Additional verification required. Please check your email/phone.',
                    'data': {}
                }
                
            print("✅ Login successful!")
            
        except Exception as e:
            error_msg = f"Login failed: {str(e)}"
            logger.error(error_msg)
            return {'status': 'login_failed', 'message': error_msg}
        
        # Navigate to profile
        print(f"\n📄 Accessing profile: {profile_url}")
        driver.get(profile_url)
        time.sleep(3)  # Wait for profile to load
        
        # Initialize result structure with all fields
        result = {
            'name': '',
            'headline': '',
            'connections': '0 connections',
            'about': '',
            'experience': [],
            'education': [],
            'skills': [],
            'posts': {'total_posts_scraped': 0, 'post_details': []},
            'endorsements': []
        }
        
        # Extract profile information
        try:
            # Extract name
            name_selectors = [
                'h1.text-heading-xlarge',
                'h1.top-card-layout__title',
                'h1.pv-top-card--name',
                'h1.break-words',
                'h1.text-heading-xlarge.inline.t-24.v-align-middle.break-words',
                'h1.pv-text-details__title',
                'h1.t-24.t-bold.inline-block.mr1'
            ]
            
            for selector in name_selectors:
                try:
                    name_element = WebDriverWait(driver, 5).until(
                        EC.visibility_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    if name_element and name_element.text.strip():
                        result['name'] = name_element.text.strip()
                        print(f"✅ Found name: {result['name']}")
                        break
                except:
                    continue
            
            # Extract headline
            headline_selectors = [
                'div.text-body-medium.break-words',
                'div.text-body-medium',
                'div.pv-text-details__left-panel span.text-body-medium',
                'div[class*="top-card-layout__headline"]'
            ]
            
            for selector in headline_selectors:
                try:
                    headline_element = driver.find_element(By.CSS_SELECTOR, selector)
                    if headline_element and headline_element.text.strip():
                        result['headline'] = headline_element.text.strip()
                        print(f"✅ Found headline: {result['headline']}")
                        break
                except:
                    continue
            
            # Extract connections
            print("\nExtracting connections...")
            result['connections'] = extract_connections(driver)
            print(f"✅ Found connections: {result['connections']}")
            
            # Extract skills
            try:
                print("\nExtracting skills...")
                skills_url = profile_url.rstrip('/') + '/details/skills/'
                driver.get(skills_url)
                time.sleep(3)  # Wait for skills page to load
                result['skills'] = extract_skills(driver)
                print(f"✅ Found {len(result['skills'])} skills")
            except Exception as e:
                print(f"⚠ Error extracting skills: {str(e)}")
                result['skills'] = []

            # Extract posts
            try:
                print("\nExtracting recent posts...")
                posts_url = profile_url.rstrip('/') + '/recent-activity/'
                driver.get(posts_url)
                time.sleep(3)  # Wait for posts to load
                result['posts'] = extract_posts(driver)
                print(f"✅ Found {result['posts']['total_posts_scraped']} posts")
            except Exception as e:
                print(f"⚠ Error extracting posts: {str(e)}")
                result['posts'] = {'total_posts_scraped': 0, 'post_details': []}
            
            # Extract about section with multiple fallback selectors
            result['about'] = ""
            about_selectors = [
                "section.pv-about-section .pv-about__summary-text",
                "section.about-section .description",
                "div.about-edit-form .display-flex.ph5.pv3 .pv-about__summary-text",
                "div.about .description"
            ]
            
            for selector in about_selectors:
                try:
                    about_elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    if about_elements:
                        # Click show more if exists
                        show_more_buttons = driver.find_elements(By.CSS_SELECTOR, "button[aria-expanded='false']")
                        for btn in show_more_buttons:
                            if "more" in btn.text.lower():
                                driver.execute_script("arguments[0].scrollIntoView();", btn)
                                btn.click()
                                time.sleep(1)
                        
                        about_text = about_elements[0].text.strip()
                        if about_text:
                            result['about'] = about_text
                            print("✅ Found about section")
                            break
                except Exception as e:
                    continue
            
            if not result['about']:
                print("⚠ Could not extract about section")
            
            # Extract education with direct navigation and multiple selectors
            result['education'] = []
            try:
                # Navigate to education page
                driver.get(f"{profile_url.rstrip('/')}/details/education/")
                time.sleep(3)
                
                # Try different container selectors
                container_selectors = [
                    "section.pv-profile-section",
                    "section.education-section",
                    "div#education-section",
                    "div.profile-section"
                ]
                
                education_section = None
                for selector in container_selectors:
                    try:
                        education_section = WebDriverWait(driver, 3).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                        )
                        if education_section:
                            break
                    except:
                        continue
                
                if education_section:
                    # Try different item selectors
                    item_selectors = [
                        "li.pv-education-entity",
                        "div.pv-education-entity",
                        "div.education-item",
                        "div.profile-section-card"
                    ]
                    
                    for item_selector in item_selectors:
                        try:
                            education_items = education_section.find_elements(By.CSS_SELECTOR, item_selector)
                            if education_items:
                                break
                        except:
                            continue
                    
                    for edu in education_items:
                        try:
                            # Extract school name with multiple selectors
                            school_selectors = [
                                "h3.pv-entity__school-name",
                                "h3.institution-name",
                                "h3.school-name",
                                "h3[data-field='school']"
                            ]
                            
                            school = ""
                            for selector in school_selectors:
                                try:
                                    school_elem = edu.find_element(By.CSS_SELECTOR, selector)
                                    if school_elem:
                                        school = school_elem.text.strip()
                                        break
                                except:
                                    continue
                            
                            # Extract degree and field of study
                            degree = ""
                            field_of_study = ""
                            
                            # Try combined degree/field first
                            try:
                                degree_field = edu.find_element(
                                    By.CSS_SELECTOR,
                                    "p.pv-entity__secondary-title, span.degree-field"
                                ).text.strip()
                                if " in " in degree_field:
                                    degree, field_of_study = degree_field.split(" in ", 1)
                                elif "•" in degree_field:
                                    degree, field_of_study = degree_field.split("•", 1)
                                    degree = degree.strip()
                                    field_of_study = field_of_study.strip()
                                else:
                                    degree = degree_field
                            except:
                                # Try separate degree and field
                                try:
                                    degree_elem = edu.find_element(
                                        By.CSS_SELECTOR,
                                        "span.pv-entity__degree, span.degree"
                                    )
                                    degree = degree_elem.text.strip()
                                except:
                                    pass
                                    
                                try:
                                    field_elem = edu.find_element(
                                        By.CSS_SELECTOR,
                                        "span.pv-entity__fos, span.field-of-study"
                                    )
                                    field_of_study = field_elem.text.strip()
                                except:
                                    pass
                            
                            # Extract dates with multiple selectors
                            dates = ""
                            date_selectors = [
                                "p.pv-entity__dates", 
                                "span.dates",
                                "time.date-range",
                                "span[data-field='date']"
                            ]
                            
                            for selector in date_selectors:
                                try:
                                    date_elem = edu.find_element(By.CSS_SELECTOR, selector)
                                    if date_elem:
                                        dates = date_elem.text.strip()
                                        break
                                except:
                                    continue
                            
                            if school:  # Only add if we have at least the school name
                                result['education'].append({
                                    'school': school,
                                    'degree': degree,
                                    'field_of_study': field_of_study,
                                    'dates': dates
                                })
                                
                        except Exception as e:
                            print(f"⚠ Error processing education item: {str(e)}")
                            continue
                
                print(f"✅ Found {len(result['education'])} education entries")
                
            except Exception as e:
                print(f"⚠ Could not extract education: {str(e)}")
                result['education'] = []
                
            # Extract skills
            try:
                print("\nExtracting skills...")
                skills_url = profile_url.rstrip('/') + '/details/skills/'
                driver.get(skills_url)
                time.sleep(3)  # Wait for skills page to load
                result['skills'] = extract_skills(driver)
                print(f"✅ Found {len(result['skills'])} skills")
            except Exception as e:
                print(f"⚠ Error extracting skills: {str(e)}")
                result['skills'] = []

            # Extract posts
            try:
                print("\nExtracting recent posts...")
                posts_url = profile_url.rstrip('/') + '/recent-activity/'
                driver.get(posts_url)
                time.sleep(3)  # Wait for posts to load
                result['posts'] = extract_posts(driver)
                print(f"✅ Found {result['posts']['total_posts_scraped']} posts")
            except Exception as e:
                print(f"⚠ Error extracting posts: {str(e)}")
                result['posts'] = {'total_posts_scraped': 0, 'post_details': []}

            # Extract endorsements if needed
            if not result['skills']:
                try:
                    print("\nExtracting endorsements...")
                    skills_url = profile_url.rstrip('/') + '/details/skills/'
                    driver.get(skills_url)
                    time.sleep(3)
                    
                    # Extract skills again if first attempt failed
                    result['skills'] = extract_skills(driver)
                    print(f"✅ Found {len(result['skills'])} skills")
                except Exception as e:
                    print(f"⚠ Error extracting endorsements: {str(e)}")
            
            # Extract analytics/activity metrics
            try:
                print("\nExtracting profile analytics...")
                analytics_url = 'https://www.linkedin.com/analytics/profile-views/'
                driver.get(analytics_url)
                time.sleep(3)
                
                # Check if we're on the analytics page
                if 'analytics' in driver.current_url:
                    result['analytics'] = {}
                    
                    # Get profile views (last 90 days)
                    try:
                        views_element = WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((
                                By.CSS_SELECTOR,
                                "div.analytics-container h3[data-test-profile-views-count]"
                            ))
                        )
                        result['analytics']['profile_views'] = views_element.text.strip()
                    except:
                        result['analytics']['profile_views'] = "N/A"
                    
                    # Get search appearances (last 90 days)
                    try:
                        search_element = WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((
                                By.CSS_SELECTOR,
                                "div.analytics-container h3[data-test-search-appearances-count]"
                            ))
                        )
                        result['analytics']['search_appearances'] = search_element.text.strip()
                    except:
                        result['analytics']['search_appearances'] = "N/A"
                    
                    # Get post impressions (last 90 days)
                    try:
                        posts_element = WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((
                                By.CSS_SELECTOR,
                                "div.analytics-container h3[data-test-post-impressions-count]"
                            ))
                        )
                        result['analytics']['post_impressions'] = posts_element.text.strip()
                    except:
                        result['analytics']['post_impressions'] = "N/A"
                    
                    # Get follower count
                    try:
                        follower_element = WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((
                                By.CSS_SELECTOR,
                                "div.analytics-container h3[data-test-followers-count]"
                            ))
                        )
                        result['analytics']['followers'] = follower_element.text.strip()
                    except:
                        result['analytics']['followers'] = "N/A"
                    
                    print("✅ Extracted profile analytics")
                else:
                    print("⚠ Could not access analytics page - may require additional permissions")
                    result['analytics'] = {
                        'profile_views': 'N/A',
                        'search_appearances': 'N/A',
                        'post_impressions': 'N/A',
                        'followers': 'N/A',
                        'note': 'Analytics data requires additional permissions'
                    }
                    
            except Exception as e:
                print(f"⚠ Error extracting analytics: {str(e)}")
                result['analytics'] = {
                    'error': 'Could not extract analytics data',
                    'details': str(e)
                }
            
            return {
                'status': 'success',
                'data': result,
                'message': 'Profile scraped successfully'
            }
            
        except Exception as e:
            error_msg = f"Error scraping profile: {str(e)}"
            logger.error(error_msg)
            return {
                'status': 'error',
                'data': result,  # Return partial results
                'message': error_msg
            }
            
    except Exception as e:
        error_msg = f"An error occurred: {str(e)}"
        logger.error(error_msg)
        return {
            'status': 'error',
            'message': error_msg
        }
        
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass


def save_to_json(data, filename_prefix="linkedin_profile"):
    """Save data to a JSON file with timestamp.
    
    Args:
        data: The data to save (must be JSON serializable)
        filename_prefix: Prefix for the output filename
        
    Returns:
        str: Path to the saved file, or None if saving failed
    """
    try:
        # Create output directory if it doesn't exist
        output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'debug')
        os.makedirs(output_dir, exist_ok=True)
        
        # Create filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}.json"
        filepath = os.path.join(output_dir, filename)
        
        # Save to JSON file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            
        logger.info(f"Saved data to {filepath}")
        return filepath
    except Exception as e:
        logger.error(f"Error saving to JSON: {str(e)}")
        return None

def gather_resources(resume_path, github_username=None, linkedin_url=None, linkedin_email=None, linkedin_password=None):
    result = {}
    
    # 1. Parse Resume
    try:
        print("\n=== Extracting text from resume ===")
        # Verify file exists and is accessible
        if not os.path.exists(resume_path):
            raise FileNotFoundError(f"Resume file not found: {resume_path}")
            
        if not os.path.isfile(resume_path):
            raise ValueError(f"Path is not a file: {resume_path}")
            
        if os.path.getsize(resume_path) == 0:
            raise ValueError(f"Resume file is empty: {resume_path}")
            
        print(f"[DEBUG] Attempting to read file: {resume_path}")
        print(f"[DEBUG] File size: {os.path.getsize(resume_path)} bytes")
        
        # First extract text from the resume file
        resume_text = extract_text_from_pdf(resume_path)
        
        if not resume_text or not resume_text.strip():
            raise ValueError("Failed to extract text from resume - extracted text is empty")
            
        print("\n=== Parsing resume content ===")
        # Then parse the extracted text
        result['resume_data'] = parse_resume(resume_text)
        print(f"Successfully parsed resume. Found name: {result['resume_data'].get('name', 'Not found')}")
        
        # 2. Scrape GitHub if username provided
        github_data = {}
        if github_username:
            print("\n=== Fetching GitHub data ===")
            try:
                github_data = scrape_github(github_username)
                result['github_data'] = github_data
            except Exception as e:
                print(f"Warning: Failed to fetch GitHub data: {str(e)}")
                result['github_data'] = {"error": str(e)}
        
        # 3. Scrape LinkedIn if URL and credentials provided
        linkedin_data = {}
        if linkedin_url and linkedin_email and linkedin_password:
            print("\n=== Fetching LinkedIn data ===")
            print(f"LinkedIn URL: {linkedin_url}")
            print(f"Using email: {linkedin_email}")
            try:
                print("Starting LinkedIn scraping...")
                linkedin_data = scrape_linkedin(linkedin_url, linkedin_email, linkedin_password)
                print("LinkedIn scraping completed successfully")
                result['linkedin_data'] = linkedin_data
            except Exception as e:
                import traceback
                error_trace = traceback.format_exc()
                print(f"\n=== LinkedIn Scraping Error ===")
                print(f"Error Type: {type(e).__name__}")
                print(f"Error Message: {str(e)}")
                print("\nStack Trace:")
                print(error_trace)
                print("============================\n")
                result['linkedin_data'] = {
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "traceback": error_trace
                }
        
        # Save to JSON file
        output_file = save_to_json(result, f"candidate_{github_username or 'unknown'}")
        print(f"\n=== Data saved to: {output_file} ===\n")
        
        return result
        
    except Exception as e:
        print(f"\n=== Error in gather_resources: {str(e)} ===\n")
        raise


