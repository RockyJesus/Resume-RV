import os
import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

class LinkedInScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        self.base_url = 'https://www.linkedin.com'
        self.login_url = 'https://www.linkedin.com/checkpoint/lg/login'
        self.profile_data = {}

    def login(self, email, password):
        """Attempt to log in to LinkedIn"""
        try:
            # First, get the login page to get CSRF token
            response = self.session.get('https://www.linkedin.com/login')
            if 'checkpoint/challenge' in response.url:
                print("LinkedIn is showing a security checkpoint. Please log in manually in a browser first.")
                return False
                
            # Try to get the login form
            soup = BeautifulSoup(response.text, 'html.parser')
            csrf = soup.find('input', {'name': 'loginCsrfParam'})
            
            if not csrf:
                print("Could not find login form. LinkedIn might have changed their structure.")
                return False
                
            # Prepare login data
            login_data = {
                'session_key': email,
                'session_password': password,
                'loginCsrfParam': csrf['value']
            }
            
            # Try to log in
            response = self.session.post(self.login_url, data=login_data)
            
            # Check if login was successful
            if 'feed' in response.url or 'in/' in response.url:
                print("Successfully logged in to LinkedIn")
                return True
            else:
                print("Login failed. Check your credentials or if LinkedIn is showing a security challenge.")
                return False
                
        except Exception as e:
            print(f"Error during login: {str(e)}")
            return False

    def scrape_profile(self, profile_url):
        """Scrape basic profile information"""
        try:
            print(f"\nScraping profile: {profile_url}")
            response = self.session.get(profile_url)
            
            if response.status_code != 200:
                print(f"Failed to load profile. Status code: {response.status_code}")
                return None
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Save the page for debugging
            os.makedirs('debug', exist_ok=True)
            with open('debug/linkedin_profile.html', 'w', encoding='utf-8') as f:
                f.write(response.text)
            
            # Extract basic info
            profile = {}
            
            # Name
            name_elem = soup.find('h1', {'class': 'text-heading-xlarge'})
            if name_elem:
                profile['name'] = name_elem.get_text(strip=True)
            
            # Headline
            headline_elem = soup.find('div', {'class': 'text-body-medium'})
            if headline_elem:
                profile['headline'] = headline_elem.get_text(strip=True)
            
            # About section
            about_section = soup.find('div', {'id': 'about'})
            if about_section:
                about_text = about_section.find_next('div', {'class': 'display-flex'})
                if about_text:
                    profile['about'] = about_text.get_text(strip=True)
            
            print(f"Successfully scraped profile for {profile.get('name', 'unknown')}")
            return profile
            
        except Exception as e:
            print(f"Error scraping profile: {str(e)}")
            return None

def test_linkedin_scraper():
    print("=== LinkedIn Scraper Test ===\n")
    
    # Get credentials
    email = input("Enter your LinkedIn email: ")
    password = input("Enter your LinkedIn password: ")
    profile_url = input("\nEnter LinkedIn profile URL to scrape: ")
    
    # Initialize scraper
    scraper = LinkedInScraper()
    
    # Log in
    print("\nAttempting to log in...")
    if not scraper.login(email, password):
        print("Login failed. Exiting...")
        return
    
    # Scrape profile
    print("\nStarting profile scraping...")
    profile_data = scraper.scrape_profile(profile_url)
    
    # Print results
    if profile_data:
        print("\n=== Profile Data ===")
        for key, value in profile_data.items():
            print(f"\n{key.upper()}:")
            print(value)
        
        # Save to file
        with open('debug/profile_data.json', 'w', encoding='utf-8') as f:
            json.dump(profile_data, f, indent=2, ensure_ascii=False)
        print("\nProfile data saved to debug/profile_data.json")
    else:
        print("\nFailed to scrape profile data.")

if __name__ == "__main__":
    test_linkedin_scraper()
