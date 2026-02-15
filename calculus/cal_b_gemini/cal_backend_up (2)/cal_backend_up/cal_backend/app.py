from flask import Flask
from flask_cors import CORS
from models import Base
from database import engine
from auth_routes import auth
from ocr_routes import ocr_bp
from calculus_routes import cal_bp
from calculus_solver.flask_blueprint import calc_bp
from history_routes import history_bp


app = Flask(__name__)
CORS(app,supports_credentials=True)

Base.metadata.create_all(bind=engine)

app.register_blueprint(auth, url_prefix="/auth")

app.register_blueprint(ocr_bp, url_prefix="/ocr")
app.register_blueprint(cal_bp, url_prefix="/calculus")
app.register_blueprint(calc_bp, url_prefix="/calc")
app.register_blueprint(history_bp, url_prefix="/history")
@app.get("/")
def home():
    return {"message": "API running!"}


if __name__ == "__main__":
    # Bind to all interfaces so physical devices on the same network can reach the API.
    # (127.0.0.1 only accepts connections from this machine.)
    app.run(host="0.0.0.0", port=5000, debug=True)
