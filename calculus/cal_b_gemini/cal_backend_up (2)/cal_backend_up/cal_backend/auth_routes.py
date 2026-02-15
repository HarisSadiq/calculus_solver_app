import uuid
import base64
from datetime import datetime, timedelta
from functools import wraps

from flask import Blueprint, request, jsonify, render_template_string
from passlib.hash import bcrypt
import jwt
import os
from models import User
from database import SessionLocal
from utils import send_email
import config

auth = Blueprint("auth", __name__)

# ---------- SIGNUP ----------
@auth.route("/signup", methods=["POST"])
def signup():
    data = request.json
    full_name = data["full_name"]
    username = data["username"]
    email = data["email"]
    password = data["password"]

    # Truncate and encode password safely
    password_bytes = password.encode("utf-8")[:72]

    db = SessionLocal()

    # Check username already exists
    if db.query(User).filter(User.username == username).first():
        return jsonify({"message": "Username already exists"}), 400

    # Check email already exists
    if db.query(User).filter(User.email == email).first():
        return jsonify({"message": "Email already exists"}), 400

    # Hash password
    hashed = bcrypt.hash(password_bytes)

    new_user = User(
        full_name=full_name,
        username=username,
        email=email,
        password_hash=hashed
    )
    db.add(new_user)
    db.commit()

    return jsonify({"message": "User created successfully"}), 201



# ---------- LOGIN ----------
@auth.route("/login", methods=["POST"])
def login():
    data = request.json
    username = data["username"]
    password = data["password"]

    # Truncate and encode password consistently
    password_bytes = password.encode("utf-8")[:72]

    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()

    if not user or not bcrypt.verify(password_bytes, user.password_hash):
        return jsonify({"message": "Invalid username or password"}), 401

    token = jwt.encode({"user_id": user.id}, config.SECRET_KEY, algorithm="HS256")

    return jsonify({
        "token": token,
        "user_id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "profile_picture": user.profile_picture if user.profile_picture else None
    })

# ---------- RESET PASSWORD PAGE (WEB UI) ----------
@auth.route("/reset-password-page", methods=["GET"])
def reset_password_page():
    """Serve HTML page for password reset"""
    token = request.args.get("token", "")
    
    html_template = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Reset Password - Calculus Solver</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                justify-content: center;
                align-items: center;
                padding: 20px;
            }
            .container {
                background: white;
                border-radius: 20px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                padding: 40px;
                max-width: 450px;
                width: 100%;
            }
            h1 {
                color: #7b5cff;
                margin-bottom: 10px;
                font-size: 28px;
            }
            .subtitle {
                color: #666;
                margin-bottom: 30px;
                font-size: 14px;
            }
            .form-group {
                margin-bottom: 20px;
            }
            label {
                display: block;
                margin-bottom: 8px;
                color: #333;
                font-weight: 500;
                font-size: 14px;
            }
            input {
                width: 100%;
                padding: 12px 15px;
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                font-size: 16px;
                transition: border-color 0.3s;
            }
            input:focus {
                outline: none;
                border-color: #7b5cff;
            }
            .token-display {
                background: #f5f5f5;
                padding: 12px;
                border-radius: 8px;
                font-family: monospace;
                font-size: 12px;
                word-break: break-all;
                color: #666;
                margin-top: 5px;
            }
            button {
                width: 100%;
                padding: 14px;
                background: linear-gradient(135deg, #7b5cff 0%, #5a4fcf 100%);
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 16px;
                font-weight: 600;
                cursor: pointer;
                transition: transform 0.2s, box-shadow 0.2s;
            }
            button:hover {
                transform: translateY(-2px);
                box-shadow: 0 5px 15px rgba(123, 92, 255, 0.4);
            }
            button:active {
                transform: translateY(0);
            }
            button:disabled {
                background: #ccc;
                cursor: not-allowed;
                transform: none;
            }
            .message {
                margin-top: 20px;
                padding: 12px;
                border-radius: 8px;
                text-align: center;
                font-size: 14px;
                display: none;
            }
            .success {
                background: #d4edda;
                color: #155724;
                border: 1px solid #c3e6cb;
            }
            .error {
                background: #f8d7da;
                color: #721c24;
                border: 1px solid #f5c6cb;
            }
            .info {
                background: #d1ecf1;
                color: #0c5460;
                border: 1px solid #bee5eb;
                margin-bottom: 20px;
                padding: 12px;
                border-radius: 8px;
                font-size: 13px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🔐 Reset Password</h1>
            <p class="subtitle">Enter your new password below</p>
            
            <div id="tokenInfo" class="info" style="display: none;">
                <strong>Token:</strong> <span id="tokenValue"></span>
            </div>
            
            <form id="resetForm">
                <div class="form-group">
                    <label for="token">Reset Token</label>
                    <input type="text" id="token" name="token" placeholder="Paste your reset token here" required>
                </div>
                
                <div class="form-group">
                    <label for="password">New Password</label>
                    <input type="password" id="password" name="password" placeholder="Enter your new password" required minlength="6">
                </div>
                
                <div class="form-group">
                    <label for="confirmPassword">Confirm Password</label>
                    <input type="password" id="confirmPassword" name="confirmPassword" placeholder="Confirm your new password" required>
                </div>
                
                <button type="submit" id="submitBtn">Reset Password</button>
            </form>
            
            <div id="message" class="message"></div>
        </div>
        
        <script>
            // Get token from URL
            const urlParams = new URLSearchParams(window.location.search);
            const token = urlParams.get('token');
            
            if (token) {
                document.getElementById('token').value = token;
                document.getElementById('tokenValue').textContent = token;
                document.getElementById('tokenInfo').style.display = 'block';
            }
            
            document.getElementById('resetForm').addEventListener('submit', async function(e) {
                e.preventDefault();
                
                const submitBtn = document.getElementById('submitBtn');
                const messageDiv = document.getElementById('message');
                const password = document.getElementById('password').value;
                const confirmPassword = document.getElementById('confirmPassword').value;
                const tokenValue = document.getElementById('token').value;
                
                // Validate passwords match
                if (password !== confirmPassword) {
                    messageDiv.className = 'message error';
                    messageDiv.textContent = 'Passwords do not match!';
                    messageDiv.style.display = 'block';
                    return;
                }
                
                // Validate password length
                if (password.length < 6) {
                    messageDiv.className = 'message error';
                    messageDiv.textContent = 'Password must be at least 6 characters!';
                    messageDiv.style.display = 'block';
                    return;
                }
                
                submitBtn.disabled = true;
                submitBtn.textContent = 'Resetting...';
                messageDiv.style.display = 'none';
                
                try {
                    const response = await fetch('/auth/reset-password', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            token: tokenValue,
                            password: password
                        })
                    });
                    
                    const data = await response.json();
                    
                    if (response.ok) {
                        messageDiv.className = 'message success';
                        messageDiv.textContent = '✅ Password reset successfully! You can now login with your new password.';
                        messageDiv.style.display = 'block';
                        document.getElementById('resetForm').reset();
                        submitBtn.textContent = 'Reset Password';
                        
                        // Redirect to login after 3 seconds
                        setTimeout(() => {
                            window.location.href = '/';
                        }, 3000);
                    } else {
                        messageDiv.className = 'message error';
                        messageDiv.textContent = '❌ ' + (data.message || 'Failed to reset password. Token may be invalid or expired.');
                        messageDiv.style.display = 'block';
                        submitBtn.textContent = 'Reset Password';
                    }
                } catch (error) {
                    messageDiv.className = 'message error';
                    messageDiv.textContent = '❌ Network error. Please check your connection and try again.';
                    messageDiv.style.display = 'block';
                    submitBtn.textContent = 'Reset Password';
                } finally {
                    submitBtn.disabled = false;
                }
            });
        </script>
    </body>
    </html>
    """
    
    return render_template_string(html_template)


#/reset password
@auth.route("/reset-password", methods=["POST"])
def reset_password():
    data = request.json
    token = data.get("token")
    new_password = data.get("password")

    if not token or not new_password:
        return jsonify({"message": "Token and new password are required"}), 400

    db = SessionLocal()
    user = db.query(User).filter(
        User.reset_token == token,
        User.reset_token_expiry > datetime.utcnow()
    ).first()

    if not user:
        return jsonify({"message": "Invalid or expired token"}), 400

    user.password_hash = bcrypt.hash(new_password.encode()[:72])
    user.reset_token = None
    user.reset_token_expiry = None
    db.commit()

    return jsonify({"message": "Password updated successfully"}), 200

# ---------- FORGOT PASSWORD ----------
@auth.route("/forgot-password", methods=["POST"])
def forgot_password():
    data = request.json
    email = data.get("email")

    if not email:
        return jsonify({"message": "Email is required"}), 400

    db = SessionLocal()
    user = db.query(User).filter(User.email == email).first()

    if not user:
        return jsonify({"message": "Email not registered"}), 404

    # Generate a unique token and expiry
    token_value = str(uuid.uuid4())
    user.reset_token = token_value
    user.reset_token_expiry = datetime.utcnow() + timedelta(minutes=15)
    db.add(user)
    db.commit()

   


    # Create reset link - use web URL that works immediately
    # Replace with your actual server IP/domain (e.g., http://192.168.18.11:5000)
    reset_link = f"http://192.168.18.11:5000/auth/reset-password-page?token={token_value}"

    # Send reset link via email
    send_email(email, reset_link, token_value)

    return jsonify({"message": "Reset link sent to your email"}), 200


# ---------- TOKEN VERIFICATION DECORATOR ----------
def verify_token(f):
    """Decorator to verify JWT token"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Check for token in headers
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                # Extract token from "Bearer <token>"
                token = auth_header.split(' ')[1] if ' ' in auth_header else auth_header
            except Exception:
                return jsonify({"message": "Invalid token format"}), 401
        
        if not token:
            return jsonify({"message": "Token is missing"}), 401
        
        try:
            # Decode token
            data = jwt.decode(token, config.SECRET_KEY, algorithms=["HS256"])
            current_user_id = data['user_id']
        except jwt.ExpiredSignatureError:
            return jsonify({"message": "Token has expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"message": "Invalid token"}), 401
        
        return f(current_user_id, *args, **kwargs)
    
    return decorated


# ---------- UPLOAD/UPDATE PROFILE PICTURE ----------
@auth.route("/profile-picture", methods=["POST", "PUT"])
@verify_token
def upload_profile_picture(user_id):
    """Upload or update user profile picture"""
    db = None
    try:
        data = request.json
        
        # Get profile picture as base64 string
        profile_picture = data.get("profile_picture")
        
        if not profile_picture:
            return jsonify({"message": "Profile picture is required"}), 400
        
        # Validate base64 format (optional: check if it's valid image data)
        try:
            # Remove data URL prefix if present (e.g., "data:image/png;base64,")
            if "," in profile_picture:
                profile_picture = profile_picture.split(",")[1]
            
            # Validate base64
            base64.b64decode(profile_picture, validate=True)
        except Exception as e:
            return jsonify({"message": "Invalid base64 image format"}), 400
        
        db = SessionLocal()
        
        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return jsonify({"message": "User not found"}), 404
        
        # Update profile picture
        user.profile_picture = profile_picture
        db.commit()
        
        return jsonify({
            "message": "Profile picture updated successfully",
            "profile_picture": profile_picture
        }), 200
        
    except Exception as e:
        if db:
            db.rollback()
        import traceback
        print(f"[Auth] Error updating profile picture: {e}")
        traceback.print_exc()
        return jsonify({"message": f"Error updating profile picture: {str(e)}"}), 500
    finally:
        if db:
            db.close()


# ---------- GET USER PROFILE ----------
@auth.route("/profile", methods=["GET"])
@verify_token
def get_profile(user_id):
    """Get user profile including profile picture"""
    db = None
    try:
        db = SessionLocal()
        
        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return jsonify({"message": "User not found"}), 404
        
        return jsonify({
            "user_id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "email": user.email,
            "profile_picture": user.profile_picture if user.profile_picture else None
        }), 200
        
    except Exception as e:
        import traceback
        print(f"[Auth] Error getting profile: {e}")
        traceback.print_exc()
        return jsonify({"message": f"Error getting profile: {str(e)}"}), 500
    finally:
        if db:
            db.close()


# ---------- DELETE PROFILE PICTURE ----------
@auth.route("/profile-picture", methods=["DELETE"])
@verify_token
def delete_profile_picture(user_id):
    """Delete user profile picture"""
    db = None
    try:
        db = SessionLocal()
        
        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return jsonify({"message": "User not found"}), 404
        
        # Remove profile picture
        user.profile_picture = None
        db.commit()
        
        return jsonify({"message": "Profile picture deleted successfully"}), 200
        
    except Exception as e:
        if db:
            db.rollback()
        import traceback
        print(f"[Auth] Error deleting profile picture: {e}")
        traceback.print_exc()
        return jsonify({"message": f"Error deleting profile picture: {str(e)}"}), 500
    finally:
        if db:
            db.close()
