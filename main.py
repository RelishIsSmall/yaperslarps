from flask import Flask, render_template, request, jsonify
import logging
import os
from roblox_api import get_user_info

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/get_user_info', methods=['POST'])
def fetch_user_info():
    try:
        # Get client IP for logging
        client_ip = request.remote_addr
        username = request.form.get('username')
        
        if not username:
            logger.error("No username provided")
            return jsonify({'error': 'Username is required'}), 400

        logger.info(f"[USER SEARCH] IP: {client_ip} | Username: {username}")
        logger.debug(f"Starting API fetch for username: {username}")
        
        user_info = get_user_info(username)

        # Log successful lookup
        logger.info(f"[SEARCH SUCCESS] Username: {username} | Found user ID: {user_info.get('id', 'unknown')}")
        
        # Only log detailed response in debug mode
        logger.debug(f"API Response for {username}: {user_info}")

        return jsonify(user_info)
    except Exception as e:
        logger.error(f"Error in fetch_user_info: {str(e)}")
        return jsonify({'error': str(e)}), 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)