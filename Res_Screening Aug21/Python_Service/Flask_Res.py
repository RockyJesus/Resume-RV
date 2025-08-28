import os
import json
import logging
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory, send_file, Response
from flask_cors import CORS
from resources import gather_resources
import mimetypes
from werkzeug.utils import secure_filename

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get the root directory of the project
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__)
CORS(app)

def get_file_mimetype(filename):
    if filename.endswith('.js'):
        return 'application/javascript'
    elif filename.endswith('.css'):
        return 'text/css'
    elif filename.endswith('.json'):
        return 'application/json'
    elif filename.endswith(('.png', '.jpg', '.jpeg', '.gif')):
        return f'image/{filename.split(".")[-1]}'
    return 'text/plain'

# Serve all files from the root directory
@app.route('/<path:filename>')
def serve_file(filename):
    # If no extension, assume it's an HTML file
    if '.' not in filename:
        filename += '.html'
    
    file_path = os.path.join(BASE_DIR, filename)
    
    # Check if file exists
    if not os.path.exists(file_path):
        return f"File not found: {filename}", 404
    
    # Get MIME type
    mime_type = get_file_mimetype(filename)
    
    # Read and return the file with appropriate MIME type
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        return Response(content, mimetype=mime_type)
    except Exception as e:
        return str(e), 500

# Serve the main HTML file
@app.route("/")
def home():
    return send_from_directory(BASE_DIR, 'index.html')

# Configure upload folder
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# API endpoint for processing
@app.route("/process", methods=["POST"])
def process():
    try:
        print("\n=== Received process request ===")
        print(f"Request files: {request.files}")
        print(f"Request form: {request.form}")
        
        # Check if the post request has the file part
        if 'resume' not in request.files:
            error_msg = "No file part in the request"
            print(f"Error: {error_msg}")
            return jsonify({"status": "error", "message": error_msg}), 400
            
        file = request.files['resume']
        
        # If user does not select file, browser also
        # submit an empty part without filename
        if file.filename == '':
            error_msg = "No file selected"
            print(f"Error: {error_msg}")
            return jsonify({"status": "error", "message": error_msg}), 400
            
        if not allowed_file(file.filename):
            error_msg = f"File type not allowed: {file.filename}"
            print(f"Error: {error_msg}")
            return jsonify({"status": "error", "message": error_msg}), 400
            
        try:
            # Ensure upload directory exists
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            
            # Create a secure filename and save the file
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            
            # Save the file
            file.save(filepath)
            print(f"File saved to: {filepath}")
            
            # Verify file was saved and is not empty
            if not os.path.exists(filepath):
                raise FileNotFoundError(f"Failed to save file: {filepath}")
                
            if os.path.getsize(filepath) == 0:
                raise ValueError("Uploaded file is empty")
                
        except Exception as e:
            error_msg = f"Error handling file upload: {str(e)}"
            print(f"Error: {error_msg}")
            return jsonify({"status": "error", "message": error_msg}), 500
            
        # Get form data
        name = request.form.get('name', '')
        email = request.form.get('email', '')
        linkedin = request.form.get('linkedin', '')
        github = request.form.get('github', '')
        
        # Print received data to terminal
        print("\n=== Fetching of Data  ===")
        print(f"Name: {name}")
        print(f"Email: {email}")
        print(f"LinkedIn: {linkedin}")
        print(f"GitHub: {github}")
        print(f"Resume: {filename}")
        
        # Process the data
        try:
            # Extract GitHub username from URL if needed
            github_username = github.split('/')[-1] if github else ''
            
            # Get LinkedIn credentials from environment variables
            linkedin_email = os.getenv('LINKEDIN_EMAIL')
            linkedin_password = os.getenv('LINKEDIN_PASSWORD')
            
            # Check if LinkedIn credentials are provided
            if not linkedin_email or not linkedin_password:
                logger.warning("LinkedIn credentials not found in environment variables")
                linkedin = None  # Skip LinkedIn scraping if credentials are not provided
            
            print(f"\n=== Starting Data Collection ===")
            print(f"GitHub Username: {github_username}")
            print(f"LinkedIn Profile: {linkedin}")
            
            # Process resume and scrape social media
            result = gather_resources(
                resume_path=filepath,
                github_username=github_username,
                linkedin_url=linkedin,
                linkedin_email=linkedin_email,
                linkedin_password=linkedin_password
            )
            
            # Print processing results
            print("\n=== Processing Results ===")
            print(f"Resume parsed successfully: {'name' in result.get('resume_data', {})}")
            print(f"GitHub data fetched: {bool(result.get('github_data'))}")
            print(f"LinkedIn data fetched: {bool(result.get('linkedin_data'))}")
            print("========================\n")
            
            return jsonify({
                "status": "success",
                "message": "Data processed successfully",
                "data": {
                    "resume": result.get('resume_data', {}),
                    "github": result.get('github_data', {}),
                    "linkedin": result.get('linkedin_data', {})
                }
            })
            
        except Exception as e:
            print(f"\n=== Error during processing ===")
            print(f"Error: {str(e)}")
            print("==========================\n")
            return jsonify({
                "status": "error",
                "message": f"Error processing data: {str(e)}"
            }), 500
            
    except Exception as e:
        print(f"\n=== Error processing request ===\n{str(e)}\n")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

# Serve other HTML pages
@app.route("/<path:path>")
def serve_page(path):
    if '.' not in path:
        path += '.html'
    return send_from_directory(BASE_DIR, path)

if __name__ == "__main__":
    app.run(port=5000, debug=True)
