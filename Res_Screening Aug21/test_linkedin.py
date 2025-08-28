import os
import sys
from resources import scrape_linkedin

def main():
    print("=== LinkedIn Scraper Test ===\n")
    
    # Get LinkedIn credentials from environment variables or user input
    linkedin_email = os.getenv('LINKEDIN_EMAIL')
    linkedin_password = os.getenv('LINKEDIN_PASSWORD')
    
    if not linkedin_email or not linkedin_password:
        print("Please enter your LinkedIn credentials:")
        linkedin_email = input("Email: ")
        linkedin_password = input("Password: ")
    
    # Test profile URL (you can change this to any public LinkedIn profile)
    profile_url = "https://www.linkedin.com/in/example"  # Replace with actual profile URL
    
    print("\nStarting LinkedIn scraping...")
    
    try:
        result = scrape_linkedin(
            profile_url=profile_url,
            email=linkedin_email,
            password=linkedin_password
        )
        
        print("\n=== Scraping Result ===")
        print(f"Status: {result.get('status', 'unknown')}")
        print(f"Message: {result.get('message', 'No message')}")
        
        # Print additional data if available
        for key in result:
            if key not in ['status', 'message']:
                print(f"\n{key.upper()}:")
                print(result[key])
                
    except Exception as e:
        print(f"\nError during scraping: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\nTest completed. Check the 'debug' folder for additional information.")

if __name__ == "__main__":
    # Add the parent directory to Python path
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    main()
