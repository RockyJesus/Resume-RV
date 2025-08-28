from pdfminer.high_level import extract_text
import json
import requests
from bs4 import BeautifulSoup
import time, re

# --------------------------
# 1. Resume Parsing
# --------------------------



def extract_text_from_pdf(pdf_path):
    print(f"\n=== Attempting to read PDF: {pdf_path} ===")
    print(f"File exists: {os.path.exists(pdf_path)}")
    print(f"File size: {os.path.getsize(pdf_path) if os.path.exists(pdf_path) else 0} bytes")
    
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
        
        print(f"Extracted resume data: {json.dumps(resume_data, indent=2, ensure_ascii=False)}")
        return resume_data
        
    except Exception as e:
        print(f"Error in parse_resume: {str(e)}")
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
        print(f"Error making request to {url}: {str(e)}")
        return None

def scrape_github(username):
    """
    Scrape GitHub profile and repository information.
    
    Args:
        username (str): GitHub username
        
    Returns:
        dict: Dictionary containing GitHub profile and repository data
    """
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
            print(f"Error: Could not fetch profile for {username}")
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


def scrape_linkedin(profile_url, email, password):
    """
    Scrape LinkedIn profile information.
    
    Args:
        linkedin_url (str): LinkedIn profile URL
        
    Returns:
        dict: Dictionary containing LinkedIn profile information
    """

    print("\n=== Starting LinkedIn Scraping ===")
    
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
    import time

    # Check if credentials are provided
    if not email or not password:
        print("Warning: LinkedIn credentials not provided. Skipping LinkedIn scraping.")
        return {"error": "LinkedIn credentials not provided"}

    # Configure Chrome options
    chrome_options = Options()
    # Uncomment the next line to run in headless mode
    # chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    
    # Initialize the driver
    try:
        print("Initializing Chrome WebDriver...")
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
        driver.maximize_window()
        
        # Login to LinkedIn
        print("Logging into LinkedIn...")
        driver.get('https://www.linkedin.com/login')
        time.sleep(3)  # Wait for page to load
        
        # Enter credentials
        print("Entering credentials...")
        username_field = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, 'username'))
        )
        password_field = driver.find_element(By.ID, 'password')
        
        username_field.clear()
        username_field.send_keys(email)
        password_field.clear()
        password_field.send_keys(password)
        
        # Click login button
        login_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        login_button.click()
        time.sleep(5)  # Wait for login to complete
        
        # Check if login was successful
        if 'feed' not in driver.current_url.lower():
            print("Warning: Login might have failed. Current URL:", driver.current_url)
            
        # Navigate to profile
        print(f"Accessing profile: {profile_url}")
        driver.get(profile_url)
        time.sleep(5)  # Wait for profile to load
        
        # Extract profile data
        profile_data = {}
        
        # Get name
        try:
            name_element = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'h1.text-heading-xlarge'))
            )
            profile_data['name'] = name_element.text.strip()
            print(f"Found name: {profile_data['name']}")
        except Exception as e:
            print(f"Error getting name: {str(e)}")
            profile_data['name'] = "Not found"
            
        # Get headline
        try:
            headline = driver.find_element(By.CSS_SELECTOR, 'div.text-body-medium.break-words')
            profile_data['headline'] = headline.text.strip()
            print(f"Found headline: {profile_data['headline']}")
        except Exception as e:
            print(f"Error getting headline: {str(e)}")
            profile_data['headline'] = "Not found"
            
        # Get about section
        try:
            about_section = driver.find_element(By.ID, 'about')
            about_section.find_element(By.TAG_NAME, 'button').click()
            time.sleep(1)
            about_text = about_section.find_element(By.CSS_SELECTOR, 'div.display-flex.ph5.pv3').text
            profile_data['about'] = about_text.strip()
            print("Found about section")
        except Exception as e:
            print(f"Error getting about section: {str(e)}")
            profile_data['about'] = "Not available"
            
        # Get experience
        try:
            exp_section = driver.find_element(By.ID, 'experience')
            exp_section.find_element(By.TAG_NAME, 'a').click()  # Click 'Show all experience' if exists
            time.sleep(2)
            experiences = driver.find_elements(By.CSS_SELECTOR, 'li.pvs-list__paged-list-item')
            profile_data['experience'] = [exp.text for exp in experiences[:5]]  # Get first 5 experiences
            print(f"Found {len(profile_data['experience'])} experiences")
        except Exception as e:
            print(f"Error getting experience: {str(e)}")
            profile_data['experience'] = []
            
        # Get education
        try:
            edu_section = driver.find_element(By.ID, 'education')
            edu_section.find_element(By.TAG_NAME, 'a').click()  # Click 'Show all education' if exists
            time.sleep(2)
            education = driver.find_elements(By.CSS_SELECTOR, 'li.pvs-list__paged-list-item')
            profile_data['education'] = [edu.text for edu in education[:5]]  # Get first 5 educations
            print(f"Found {len(profile_data['education'])} education entries")
        except Exception as e:
            print(f"Error getting education: {str(e)}")
            profile_data['education'] = []
            
        # Get skills
        try:
            driver.get(f"{profile_url}/details/skills/")
            time.sleep(3)
            skills = driver.find_elements(By.CSS_SELECTOR, 'li.pvs-list__paged-list-item')
            profile_data['skills'] = [skill.text for skill in skills[:10]]  # Get first 10 skills
            print(f"Found {len(profile_data['skills'])} skills")
        except Exception as e:
            print(f"Error getting skills: {str(e)}")
            profile_data['skills'] = []
            
        print("=== LinkedIn Scraping Completed Successfully ===\n")
        return profile_data
        
    except Exception as e:
        error_msg = f"Error in LinkedIn scraping: {str(e)}"
        print(f"\n=== {error_msg} ===\n")
        return {"error": error_msg}
        
    finally:
        try:
            driver.quit()
            print("WebDriver closed successfully")
        except Exception as e:
            print(f"Error closing WebDriver: {str(e)}")
    
    return profile_data

import json
import os
from datetime import datetime

def save_to_json(data, filename_prefix="candidate_data"):
    """Save data to a JSON file with timestamp."""
    # Create output directory if it doesn't exist
    output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'output')
    os.makedirs(output_dir, exist_ok=True)
    
    # Create filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{filename_prefix}_{timestamp}.json"
    filepath = os.path.join(output_dir, filename)
    
    # Save to JSON file
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    return filepath

def gather_resources(resume_path, github_username=None, linkedin_url=None, linkedin_email=None, linkedin_password=None):
    result = {}
    
    # 1. Parse Resume
    resume_data = {}
    try:
        print("\n=== Starting Resume Processing ===")
        print(f"Resume path: {resume_path}")
        
        # Verify file exists and is accessible
        if not os.path.exists(resume_path):
            raise FileNotFoundError(f"Resume file not found at: {resume_path}")
            
        if os.path.getsize(resume_path) == 0:
            raise ValueError("Resume file is empty")
        
        # Extract text from PDF
        print("\n=== Extracting text from resume ===")
        resume_text = extract_text_from_pdf(resume_path)
        
        if not resume_text or resume_text.startswith("["):
            raise ValueError(f"Failed to extract meaningful text from PDF. Content: {resume_text[:200]}...")
        
        print("\n=== Parsing resume text ===")
        print(f"First 500 chars of extracted text: {resume_text[:500]}...")
        
        resume_data = parse_resume(resume_text)
        if not resume_data:
            raise ValueError("No data could be parsed from the resume")
            
        result['resume_data'] = resume_data
        print("\n=== Resume parsed successfully! ===")
        print(f"Extracted data: {json.dumps(resume_data, indent=2, ensure_ascii=False)}")
        
        # Initialize data containers
        linkedin_data = {}
        github_data = {}
        
        # Scrape LinkedIn if credentials provided
        if linkedin_url and linkedin_email and linkedin_password:
            print(f"Scraping LinkedIn profile: {linkedin_url}")
            try:
                linkedin_data = scrape_linkedin(linkedin_url, linkedin_email, linkedin_password)
                print("LinkedIn data scraped successfully")
            except Exception as e:
                print(f"Error scraping LinkedIn: {str(e)}")
                linkedin_data = {"error": f"Failed to scrape LinkedIn: {str(e)}"}
        
        # Scrape GitHub if username provided
        if github_username:
            print(f"Scraping GitHub profile: {github_username}")
            try:
                github_data = scrape_github(github_username)
                print("GitHub data scraped successfully")
            except Exception as e:
                print(f"Error scraping GitHub: {str(e)}")
                github_data = {"error": f"Failed to scrape GitHub: {str(e)}"}
        
        # Prepare final result
        result = {
            "timestamp": datetime.now().isoformat(),
            "resume": {
                "file_path": resume_path,
                "text": resume_text,
                "parsed_data": resume_data
            },
            "github": github_data,
            "linkedin": linkedin_data
        }
        
        # Save to JSON file
        output_file = save_to_json(result, f"candidate_{github_username or 'unknown'}")
        print(f"\n=== Data saved to: {output_file} ===\n")
        
        return result
        
    except Exception as e:
        print(f"\n=== Error in gather_resources: {str(e)} ===\n")
        raise


