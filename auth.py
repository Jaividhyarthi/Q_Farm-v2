"""
Firebase Authentication via REST API.
Handles signup, login, token verification, and session management.
"""
import requests
import json
from functools import wraps
from flask import session, redirect, url_for, flash
from config import FIREBASE_CONFIG, FIREBASE_AUTH_URL


def get_api_key():
    return FIREBASE_CONFIG["apiKey"]


def signup_user(email, password, display_name=""):
    """Register a new user with Firebase Auth."""
    url = f"{FIREBASE_AUTH_URL}:signUp?key={get_api_key()}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        data = resp.json()

        if "error" in data:
            return {"success": False, "error": data["error"]["message"]}

        # Update display name if provided
        if display_name:
            update_profile(data["idToken"], display_name)

        return {
            "success": True,
            "idToken": data["idToken"],
            "refreshToken": data["refreshToken"],
            "email": data["email"],
            "localId": data["localId"],
            "displayName": display_name
        }
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Network error: {str(e)}"}


def login_user(email, password):
    """Sign in an existing user."""
    url = f"{FIREBASE_AUTH_URL}:signInWithPassword?key={get_api_key()}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        data = resp.json()

        if "error" in data:
            error_msg = data["error"]["message"]
            friendly = {
                "EMAIL_NOT_FOUND": "No account found with this email.",
                "INVALID_PASSWORD": "Incorrect password.",
                "INVALID_LOGIN_CREDENTIALS": "Invalid email or password.",
                "USER_DISABLED": "This account has been disabled.",
                "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many attempts. Try again later.",
            }
            return {"success": False, "error": friendly.get(error_msg, error_msg)}

        return {
            "success": True,
            "idToken": data["idToken"],
            "refreshToken": data["refreshToken"],
            "email": data["email"],
            "localId": data["localId"],
            "displayName": data.get("displayName", "")
        }
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Network error: {str(e)}"}


def update_profile(id_token, display_name):
    """Update user's display name."""
    url = f"{FIREBASE_AUTH_URL}:update?key={get_api_key()}"
    payload = {
        "idToken": id_token,
        "displayName": display_name,
        "returnSecureToken": True
    }
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception:
        pass


def get_user_info(id_token):
    """Get current user profile from Firebase."""
    url = f"{FIREBASE_AUTH_URL}:lookup?key={get_api_key()}"
    payload = {"idToken": id_token}
    try:
        resp = requests.post(url, json=payload, timeout=10)
        data = resp.json()
        if "users" in data and len(data["users"]) > 0:
            return data["users"][0]
        return None
    except Exception:
        return None


def reset_password(email):
    """Send password reset email."""
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key={get_api_key()}"
    payload = {
        "requestType": "PASSWORD_RESET",
        "email": email
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        data = resp.json()
        if "error" in data:
            return {"success": False, "error": data["error"]["message"]}
        return {"success": True}
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": str(e)}


def login_required(f):
    """Decorator to protect routes that need authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def set_session(user_data):
    """Store user info in Flask session after successful auth."""
    session["user"] = {
        "email": user_data["email"],
        "uid": user_data["localId"],
        "token": user_data["idToken"],
        "name": user_data.get("displayName", user_data["email"].split("@")[0])
    }


def clear_session():
    """Remove user data from session."""
    session.pop("user", None)
