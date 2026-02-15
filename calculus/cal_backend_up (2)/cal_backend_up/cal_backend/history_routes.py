from flask import Blueprint, request, jsonify
from models import History, User
from database import SessionLocal
import jwt
import config
import json
from functools import wraps

history_bp = Blueprint("history", __name__)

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
            except Exception as e:
                print(f"[History] Token extraction error: {e}")
                return jsonify({"message": "Invalid token format"}), 401
        
        if not token:
            return jsonify({"message": "Token is missing"}), 401
        
        try:
            # Decode token
            data = jwt.decode(token, config.SECRET_KEY, algorithms=["HS256"])
            current_user_id = data['user_id']
        except jwt.ExpiredSignatureError:
            return jsonify({"message": "Token has expired"}), 401
        except jwt.InvalidTokenError as e:
            print(f"[History] Invalid token error: {e}")
            return jsonify({"message": "Invalid token"}), 401
        except Exception as e:
            print(f"[History] Token verification error: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({"message": f"Token verification failed: {str(e)}"}), 401
        
        return f(current_user_id, *args, **kwargs)
    
    return decorated

@history_bp.route("/save", methods=["POST"])
@verify_token
def save_history(user_id):
    """Save a solved question to user's history"""
    db = None
    try:
        data = request.json
        
        # Validate required fields
        if not data:
            return jsonify({"message": "No data provided"}), 400
        
        db = SessionLocal()
        
        # Verify user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return jsonify({"message": "User not found"}), 404
        
        # Create history entry
        history_entry = History(
            user_id=user_id,
            latex=data.get("latex"),
            cleaned_question=data.get("cleaned_question"),
            question_type=data.get("question_type"),
            solution=data.get("solution"),
            steps=data.get("steps"),
            steps_list=json.dumps(data.get("steps_list", [])) if data.get("steps_list") else None
        )
        
        db.add(history_entry)
        db.commit()
        db.refresh(history_entry)
        
        return jsonify({
            "message": "History saved successfully",
            "history_id": history_entry.id
        }), 201
        
    except Exception as e:
        if db:
            db.rollback()
        import traceback
        print(f"[History] Error saving history: {e}")
        traceback.print_exc()
        return jsonify({"message": f"Error saving history: {str(e)}"}), 500
    finally:
        if db:
            db.close()

@history_bp.route("/get", methods=["GET"])
@verify_token
def get_history(user_id):
    """Get all history entries for the current user"""
    db = None
    try:
        print(f"[History] Getting history for user_id: {user_id}")
        db = SessionLocal()
        
        # Get all history entries for this user, ordered by most recent first
        history_entries = db.query(History).filter(
            History.user_id == user_id
        ).order_by(History.created_at.desc()).all()
        
        print(f"[History] Found {len(history_entries)} history entries")
        
        # Convert to list of dictionaries
        history_list = []
        for entry in history_entries:
            try:
                # Safely parse steps_list JSON
                steps_list_data = []
                if entry.steps_list:
                    try:
                        steps_list_data = json.loads(entry.steps_list)
                    except (json.JSONDecodeError, TypeError, ValueError) as json_err:
                        print(f"[History] JSON parse error for entry {entry.id}: {json_err}")
                        steps_list_data = []
                
                # Safely format created_at
                created_at_str = None
                if entry.created_at:
                    try:
                        if isinstance(entry.created_at, str):
                            created_at_str = entry.created_at
                        else:
                            created_at_str = entry.created_at.isoformat()
                    except Exception as date_err:
                        print(f"[History] Date format error for entry {entry.id}: {date_err}")
                        created_at_str = str(entry.created_at) if entry.created_at else None
                
                history_list.append({
                    "id": entry.id,
                    "latex": entry.latex if entry.latex else None,
                    "cleaned_question": entry.cleaned_question if entry.cleaned_question else None,
                    "question_type": entry.question_type if entry.question_type else None,
                    "solution": entry.solution if entry.solution else None,
                    "steps": entry.steps if entry.steps else None,
                    "steps_list": steps_list_data,
                    "created_at": created_at_str
                })
            except Exception as entry_err:
                print(f"[History] Error processing entry {entry.id}: {entry_err}")
                import traceback
                traceback.print_exc()
                # Skip this entry and continue
                continue
        
        print(f"[History] Returning {len(history_list)} entries")
        return jsonify({
            "history": history_list,
            "count": len(history_list)
        }), 200
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"[History] Error retrieving history: {e}")
        print(f"[History] Traceback: {error_details}")
        return jsonify({
            "message": f"Error retrieving history: {str(e)}",
            "error": str(e)
        }), 500
    finally:
        if db:
            try:
                db.close()
            except Exception as close_err:
                print(f"[History] Error closing DB: {close_err}")

@history_bp.route("/delete/<int:history_id>", methods=["DELETE"])
@verify_token
def delete_history(user_id, history_id):
    """Delete a specific history entry (only if it belongs to the user)"""
    db = None
    try:
        db = SessionLocal()
        
        # Find the history entry and verify it belongs to the user
        history_entry = db.query(History).filter(
            History.id == history_id,
            History.user_id == user_id
        ).first()
        
        if not history_entry:
            return jsonify({"message": "History entry not found"}), 404
        
        db.delete(history_entry)
        db.commit()
        
        return jsonify({"message": "History entry deleted successfully"}), 200
        
    except Exception as e:
        if db:
            db.rollback()
        import traceback
        print(f"[History] Error deleting history: {e}")
        traceback.print_exc()
        return jsonify({"message": f"Error deleting history: {str(e)}"}), 500
    finally:
        if db:
            db.close()

@history_bp.route("/clear", methods=["DELETE"])
@verify_token
def clear_history(user_id):
    """Clear all history entries for the current user"""
    db = None
    try:
        db = SessionLocal()
        
        # Delete all history entries for this user
        deleted_count = db.query(History).filter(
            History.user_id == user_id
        ).delete()
        
        db.commit()
        
        return jsonify({
            "message": "History cleared successfully",
            "deleted_count": deleted_count
        }), 200
        
    except Exception as e:
        if db:
            db.rollback()
        import traceback
        print(f"[History] Error clearing history: {e}")
        traceback.print_exc()
        return jsonify({"message": f"Error clearing history: {str(e)}"}), 500
    finally:
        if db:
            db.close()
