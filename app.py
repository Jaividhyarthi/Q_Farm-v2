"""
Q-Farm: AI + Quantum Smart Crop Advisory System
Full farmer journey: soil image → location → AI analysis → quantum optimization → daily tracking
"""
import os
import json
import uuid
from flask import (Flask, render_template, request, redirect, url_for,
                   flash, session, jsonify, send_from_directory)
from werkzeug.utils import secure_filename
from config import SECRET_KEY
from auth import (signup_user, login_user, login_required,
                  set_session, clear_session, reset_password)
from ai_model import recommender, FEATURE_NAMES
from quantum_opt import optimizer
from soil_analyzer import soil_analyzer
from weather_service import weather_service
import journey as journey_db

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max upload

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

# ─── Init AI Model ───
def init_model():
    if not recommender.load():
        meta = recommender.train("dataset.csv")
        print(f"Model trained: accuracy={meta['accuracy']}")
    else:
        print(f"Model loaded: accuracy={recommender.accuracy}")

init_model()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ═══════════════════════
# AUTH ROUTES
# ═══════════════════════

@app.route("/")
def index():
    if "user" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if not email or not password:
            flash("Enter both email and password.", "error")
            return render_template("login.html")
        result = login_user(email, password)
        if result["success"]:
            set_session(result)
            return redirect(url_for("dashboard"))
        else:
            flash(result["error"], "error")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if "user" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not all([name, email, password, confirm]):
            flash("All fields are required.", "error")
            return render_template("register.html")
        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("register.html")
        result = signup_user(email, password, name)
        if result["success"]:
            set_session(result)
            return redirect(url_for("dashboard"))
        else:
            flash(result.get("error", "Registration failed"), "error")
    return render_template("register.html")

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        if email:
            result = reset_password(email)
            flash("Reset email sent. Check inbox." if result["success"] else "Error sending reset.", "success" if result["success"] else "error")
    return render_template("forgot_password.html")

@app.route("/logout")
def logout():
    clear_session()
    flash("Logged out.", "info")
    return redirect(url_for("login"))


# ═══════════════════════
# DASHBOARD
# ═══════════════════════

@app.route("/dashboard")
@login_required
def dashboard():
    journeys = journey_db.get_user_journeys(session["user"]["uid"])
    active = [j for j in journeys if j["status"] == "active"]
    completed = [j for j in journeys if j["status"] == "completed"]
    return render_template("dashboard.html", user=session["user"],
                           active_journeys=active, completed_journeys=completed)


# ═══════════════════════
# ANALYZE — the main farmer flow
# ═══════════════════════

@app.route("/analyze", methods=["GET"])
@login_required
def analyze():
    """Step 1: Upload soil image + location."""
    return render_template("analyze.html", user=session["user"])

@app.route("/analyze/process", methods=["POST"])
@login_required
def analyze_process():
    """Step 2: Process soil image + location → AI + Quantum results."""
    # Get location
    lat = request.form.get("latitude")
    lon = request.form.get("longitude")
    if not lat or not lon:
        flash("Location is required. Please enable GPS.", "error")
        return redirect(url_for("analyze"))

    lat, lon = float(lat), float(lon)

    # Get soil image
    soil_result = None
    image_filename = None
    if "soil_image" in request.files:
        file = request.files["soil_image"]
        if file and file.filename and allowed_file(file.filename):
            ext = file.filename.rsplit(".", 1)[1].lower()
            image_filename = f"{uuid.uuid4().hex}.{ext}"
            filepath = os.path.join(UPLOAD_FOLDER, image_filename)
            file.save(filepath)
            soil_result = soil_analyzer.analyze(image_path=filepath)

    if not soil_result or "error" in soil_result:
        flash("Could not analyze soil image. Please try again.", "error")
        return redirect(url_for("analyze"))

    # Fetch weather
    weather = weather_service.get_weather(lat, lon)
    location_name = weather_service.reverse_geocode(lat, lon)

    if not weather.get("success"):
        # Use defaults if weather API fails
        weather = {
            "success": True, "temperature": 28, "humidity": 65,
            "rainfall_estimate": 80, "soil_moisture": 40,
            "rainfall_today": 0, "rainfall_weekly": 10,
        }

    # AI Crop Recommendation
    params = {
        "N": soil_result["nutrients"]["N"],
        "P": soil_result["nutrients"]["P"],
        "K": soil_result["nutrients"]["K"],
        "temperature": weather["temperature"],
        "humidity": weather["humidity"],
        "ph": soil_result["ph"],
        "rainfall": weather.get("rainfall_estimate", 100),
    }
    crop_recommendations = recommender.predict(**params)
    soil_health = recommender.get_soil_health_score(
        params["N"], params["P"], params["K"], params["ph"]
    )

    # Quantum Optimization — irrigation
    irrigation = optimizer.optimize_irrigation(
        temperature=weather["temperature"],
        humidity=weather["humidity"],
        rainfall=weather.get("rainfall_estimate", 100),
        soil_moisture=weather.get("soil_moisture", 50),
        water_budget=3,
    )

    # Quantum Optimization — fertilizer
    top_crop = crop_recommendations[0]["crop"] if crop_recommendations else "Rice"
    fertilizer = optimizer.optimize_fertilizer_mix(
        target_N=max(10, 80 - params["N"]),
        target_P=max(10, 50 - params["P"]),
        target_K=max(10, 45 - params["K"]),
        budget_per_acre=2000,
    )

    # Generate advisories
    advisories = recommender.generate_advisory(
        top_crop, params["N"], params["P"], params["K"],
        params["temperature"], params["humidity"], params["ph"],
        params["rainfall"]
    )

    # Store in session for journey creation
    session["last_analysis"] = {
        "soil": soil_result,
        "weather": weather,
        "location_name": location_name,
        "lat": lat, "lon": lon,
        "params": params,
        "recommendations": crop_recommendations,
        "soil_health": soil_health,
        "irrigation": irrigation,
        "fertilizer": fertilizer,
        "advisories": advisories,
        "image_filename": image_filename,
    }

    return render_template("analyze_results.html",
                           user=session["user"],
                           soil=soil_result,
                           weather=weather,
                           location_name=location_name,
                           recommendations=crop_recommendations,
                           soil_health=soil_health,
                           irrigation=irrigation,
                           fertilizer=fertilizer,
                           advisories=advisories,
                           params=params,
                           model_accuracy=recommender.accuracy)


# ═══════════════════════
# JOURNEY
# ═══════════════════════

@app.route("/journey/start", methods=["POST"])
@login_required
def journey_start():
    """Create a new crop journey from analysis results."""
    analysis = session.get("last_analysis")
    if not analysis:
        flash("No analysis found. Please analyze first.", "error")
        return redirect(url_for("analyze"))

    crop = request.form.get("crop", analysis["recommendations"][0]["crop"])

    jid = journey_db.create_journey(
        user_id=session["user"]["uid"],
        crop=crop,
        location_name=analysis["location_name"],
        lat=analysis["lat"], lon=analysis["lon"],
        soil_type=analysis["soil"]["soil_type"],
        initial_analysis=analysis,
    )

    # Add initial entry (Day 1)
    stage = journey_db.get_crop_stage(crop, 1)
    journey_db.add_journal_entry(
        journey_id=jid, day_number=1,
        image_path=analysis.get("image_filename"),
        notes="Journey started. Initial soil analysis complete.",
        weather_data=analysis["weather"],
        soil_analysis=analysis["soil"],
        advisory=analysis["advisories"],
        stage=stage["stage"],
    )

    session.pop("last_analysis", None)
    flash(f"Journey started for {crop}!", "success")
    return redirect(url_for("journey_view", journey_id=jid))

@app.route("/journey/<int:journey_id>")
@login_required
def journey_view(journey_id):
    """View a crop journey with all entries."""
    j = journey_db.get_journey(journey_id)
    if not j or j["user_id"] != session["user"]["uid"]:
        flash("Journey not found.", "error")
        return redirect(url_for("dashboard"))
    return render_template("journey.html", user=session["user"], journey=j)

@app.route("/journey/<int:journey_id>/entry", methods=["POST"])
@login_required
def journey_add_entry(journey_id):
    """Add a daily entry — farmer uploads current crop image."""
    j = journey_db.get_journey(journey_id)
    if not j or j["user_id"] != session["user"]["uid"]:
        flash("Journey not found.", "error")
        return redirect(url_for("dashboard"))

    day_number = j["day_number"]
    notes = request.form.get("notes", "")

    # Process uploaded image
    image_filename = None
    soil_result = None
    if "crop_image" in request.files:
        file = request.files["crop_image"]
        if file and file.filename and allowed_file(file.filename):
            ext = file.filename.rsplit(".", 1)[1].lower()
            image_filename = f"{uuid.uuid4().hex}.{ext}"
            filepath = os.path.join(UPLOAD_FOLDER, image_filename)
            file.save(filepath)
            soil_result = soil_analyzer.analyze(image_path=filepath)

    # Fetch current weather
    weather = weather_service.get_weather(j["latitude"], j["longitude"])
    if not weather.get("success"):
        weather = {"temperature": 28, "humidity": 65}

    # Get stage
    stage_info = journey_db.get_crop_stage(j["crop"], day_number)

    # Generate advisory for current stage
    params_for_advisory = j.get("initial_analysis", {})
    if isinstance(params_for_advisory, dict):
        p = params_for_advisory.get("params", {})
    else:
        p = {}
    advisories = recommender.generate_advisory(
        j["crop"],
        p.get("N", 50), p.get("P", 50), p.get("K", 50),
        weather.get("temperature", 28), weather.get("humidity", 65),
        p.get("ph", 6.5), p.get("rainfall", 100),
    )

    journey_db.add_journal_entry(
        journey_id=journey_id,
        day_number=day_number,
        image_path=image_filename,
        notes=notes,
        weather_data=weather,
        soil_analysis=soil_result,
        advisory=advisories,
        stage=stage_info["stage"],
    )

    flash(f"Day {day_number} entry recorded!", "success")
    return redirect(url_for("journey_view", journey_id=journey_id))

@app.route("/journey/<int:journey_id>/complete", methods=["POST"])
@login_required
def journey_complete(journey_id):
    """Mark journey as harvested."""
    j = journey_db.get_journey(journey_id)
    if j and j["user_id"] == session["user"]["uid"]:
        journey_db.complete_journey(journey_id)
        flash("Journey marked as completed. Congratulations on the harvest!", "success")
    return redirect(url_for("dashboard"))


# ═══════════════════════
# QUANTUM OPTIMIZER (standalone)
# ═══════════════════════

@app.route("/quantum", methods=["GET", "POST"])
@login_required
def quantum():
    irrigation_result = None
    fertilizer_result = None

    if request.method == "POST":
        action = request.form.get("action")
        if action == "irrigation":
            irrigation_result = optimizer.optimize_irrigation(
                temperature=float(request.form.get("temperature", 30)),
                humidity=float(request.form.get("humidity", 60)),
                rainfall=float(request.form.get("rainfall", 50)),
                soil_moisture=float(request.form.get("soil_moisture", 50)),
                water_budget=int(request.form.get("water_budget", 3)),
            )
        elif action == "fertilizer":
            fertilizer_result = optimizer.optimize_fertilizer_mix(
                target_N=float(request.form.get("target_N", 50)),
                target_P=float(request.form.get("target_P", 30)),
                target_K=float(request.form.get("target_K", 40)),
                budget_per_acre=float(request.form.get("budget", 2000)),
            )

    return render_template("quantum.html", user=session["user"],
                           irrigation_result=irrigation_result,
                           fertilizer_result=fertilizer_result,
                           method=optimizer.method)


# ═══════════════════════
# SERVE UPLOADED IMAGES
# ═══════════════════════

@app.route("/uploads/<filename>")
@login_required
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


# ═══════════════════════
# ERROR HANDLERS
# ═══════════════════════

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404

@app.errorhandler(500)
def server_error(e):
    return render_template("500.html"), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "0") == "1")
