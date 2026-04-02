"""
Firebase Configuration
Replace these values with your Firebase project credentials.
Get them from: Firebase Console > Project Settings > General > Web App
"""
from dotenv import load_dotenv
load_dotenv()
import os

FIREBASE_CONFIG = {
    "apiKey": os.environ.get("FIREBASE_API_KEY", "YOUR_API_KEY"),
    "authDomain": os.environ.get("FIREBASE_AUTH_DOMAIN", "YOUR_PROJECT.firebaseapp.com"),
    "projectId": os.environ.get("FIREBASE_PROJECT_ID", "YOUR_PROJECT_ID"),
    "storageBucket": os.environ.get("FIREBASE_STORAGE_BUCKET", "YOUR_PROJECT.appspot.com"),
    "messagingSenderId": os.environ.get("FIREBASE_MESSAGING_SENDER_ID", ""),
    "appId": os.environ.get("FIREBASE_APP_ID", ""),
}

# Flask secret key for session management
SECRET_KEY = os.environ.get("SECRET_KEY", "qfarm-dev-secret-change-in-production")

# Firebase REST API endpoint
FIREBASE_AUTH_URL = "https://identitytoolkit.googleapis.com/v1/accounts"

# Demo mode: auto-enabled when Firebase API key is not configured
# Allows testing the full app without Firebase setup
DEMO_MODE = FIREBASE_CONFIG["apiKey"] in ("YOUR_API_KEY", "")
