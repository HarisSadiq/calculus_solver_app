from flask import Blueprint, request, jsonify
from calculus_service import solve_from_image

import json
import jwt
import config
from database import SessionLocal
from models import History

cal_bp = Blueprint("calculus", __name__)

ALLOWED_TYPES = {"integral", "derivative", "limit"}


def _get_bearer_token() -> str | None:
    auth = request.headers.get("Authorization")
    if not auth:
        return None
    try:
        return auth.split(" ", 1)[1].strip() if " " in auth else auth.strip()
    except Exception:
        return None


def _try_save_history(solution_data: dict) -> None:
    """
    Best-effort save. Never blocks the main response.
    Saves only when a valid JWT is provided.
    """
    token = _get_bearer_token()
    if not token:
        return

    try:
        data = jwt.decode(token, config.SECRET_KEY, algorithms=["HS256"])
        user_id = data.get("user_id")
        if not user_id:
            return
    except Exception:
        return

    db = None
    try:
        db = SessionLocal()
        steps_list = solution_data.get("steps_list") if isinstance(solution_data.get("steps_list"), list) else []

        history_entry = History(
            user_id=user_id,
            latex=solution_data.get("question_latex") or solution_data.get("latex"),
            cleaned_question=solution_data.get("question_latex"),
            question_type=solution_data.get("question_type"),
            solution=solution_data.get("overall_solution"),
            steps=solution_data.get("steps"),
            steps_list=json.dumps(steps_list) if steps_list else None,
        )
        db.add(history_entry)
        db.commit()
    except Exception:
        if db:
            db.rollback()
        # swallow errors by design
        return
    finally:
        if db:
            try:
                db.close()
            except Exception:
                pass


@cal_bp.route("/solve", methods=["POST"])
def solve():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    file = request.files["image"]
    image_bytes = file.read()

    try:
        solution_data = solve_from_image(image_bytes)

        qtype = (solution_data.get("question_type") or "").strip().lower()
        if qtype == "unsupported":
            return jsonify(
                {
                    "error": "Only calculus problems are supported (integrals, derivatives, limits).",
                    "solution": solution_data,
                }
            ), 400
        if qtype not in ALLOWED_TYPES:
            return jsonify(
                {
                    "error": "Could not detect a supported calculus type (integral/derivative/limit).",
                    "solution": solution_data,
                }
            ), 400

        # Best-effort: auto-save to history when user is authenticated
        _try_save_history(solution_data)

        # Wrap in 'solution' key so Flutter gets result['solution']
        return jsonify({"solution": solution_data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
