from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone
from math import radians, sin, cos, sqrt, atan2
import os

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///smartmove.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)
socketio = SocketIO(app, cors_allowed_origins="*",async_mode="threading")

class Bus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_number = db.Column(db.String(30), unique=True, nullable=False)
    route_name = db.Column(db.String(120), nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    speed_kmh = db.Column(db.Float, default=20)
    heading = db.Column(db.Float, default=0)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    active = db.Column(db.Boolean, default=False)

class Stop(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    route_name = db.Column(db.String(120), nullable=False)

def distance_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    dlat, dlon = radians(lat2-lat1), radians(lon2-lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1))*cos(radians(lat2))*sin(dlon/2)**2
    return 2*r*atan2(sqrt(a), sqrt(1-a))

def bus_json(bus):
    
    updated_at = bus.updated_at

    if updated_at and updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)

    age = (datetime.now(timezone.utc) - updated_at).total_seconds() if updated_at else 999999

    return {
        "id": bus.id,
        "bus_number": bus.bus_number,
        "route_name": bus.route_name,
        "latitude": bus.latitude,
        "longitude": bus.longitude,
        "speed_kmh": bus.speed_kmh,
        "heading": bus.heading,
        "active": bool(bus.active),
        "last_update_seconds": int(age)
    }

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/operator")
def operator():
    return render_template("operator.html")

@app.route("/api/buses")
def buses():
    return jsonify([bus_json(b) for b in Bus.query.order_by(Bus.bus_number).all()])

@app.route("/api/stops")
def stops():
    return jsonify([{"id":s.id,"name":s.name,"latitude":s.latitude,"longitude":s.longitude,"route_name":s.route_name} for s in Stop.query.all()])

@app.route("/api/eta")
def eta():
    try:
        lat, lon = float(request.args["lat"]), float(request.args["lon"])
    except (KeyError, ValueError):
        return jsonify({"error":"Provide passenger lat and lon"}), 400
    results = []
    for b in Bus.query.filter_by(active=True).all():
        if b.latitude is None or b.longitude is None:
            continue
        km = distance_km(lat, lon, b.latitude, b.longitude)
        speed = max(float(b.speed_kmh or 20), 8)
        # Straight-line estimate with a conservative road/route multiplier.
        minutes = (km * 1.35 / speed) * 60 + 1
        results.append({**bus_json(b), "distance_km": round(km,2), "eta_minutes": max(1, round(minutes))})
    results.sort(key=lambda x: x["eta_minutes"])
    return jsonify(results)

@app.route("/api/buses", methods=["POST"])
def create_bus():
    data = request.get_json(force=True)
    number, route = data.get("bus_number","").strip(), data.get("route_name","").strip()
    if not number or not route:
        return jsonify({"error":"Bus number and route are required"}), 400
    if Bus.query.filter_by(bus_number=number).first():
        return jsonify({"error":"That bus number already exists"}), 409
    bus = Bus(bus_number=number, route_name=route)
    db.session.add(bus); db.session.commit()
    return jsonify(bus_json(bus)), 201

@app.route("/api/stops", methods=["POST"])
def create_stop():
    data = request.get_json(force=True)
    try:
        stop = Stop(name=data["name"].strip(), latitude=float(data["latitude"]),
                    longitude=float(data["longitude"]), route_name=data["route_name"].strip())
        db.session.add(stop); db.session.commit()
        return jsonify({"id":stop.id,"name":stop.name}), 201
    except (KeyError, ValueError, AttributeError):
        return jsonify({"error":"Provide stop name, route, latitude and longitude"}), 400

@socketio.on("driver_location")
def driver_location(data):
    try:
        bus = Bus.query.filter_by(bus_number=str(data["bus_number"]).strip()).first()
        if not bus:
            emit("tracking_error", {"message":"Bus not found. Create it in the operator page first."})
            return
        lat, lon = float(data["latitude"]), float(data["longitude"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError()
        bus.latitude, bus.longitude = lat, lon
        bus.speed_kmh = max(0, min(float(data.get("speed_kmh") or 20), 150))
        bus.heading = float(data.get("heading") or 0)
        bus.active = True
        bus.updated_at = datetime.now(timezone.utc)
        db.session.commit()
        payload = bus_json(bus)
        emit("bus_update", payload, broadcast=True)
    except (KeyError, ValueError, TypeError):
        emit("tracking_error", {"message":"Invalid GPS coordinates."})

@socketio.on("stop_tracking")
def stop_tracking(data):
    bus = Bus.query.filter_by(bus_number=str(data.get("bus_number","")).strip()).first()
    if bus:
        bus.active = False
        bus.updated_at = datetime.now(timezone.utc)
        db.session.commit()
        emit("bus_update", bus_json(bus), broadcast=True)

def seed():
    if not Bus.query.first():
        db.session.add_all([
            Bus(bus_number="SM-101", route_name="Central – Tambaram"),
            Bus(bus_number="SM-102", route_name="Guindy – Velachery"),
        ])
    if not Stop.query.first():
        db.session.add_all([
            Stop(name="Chennai Central", latitude=13.0827, longitude=80.2707, route_name="Central – Tambaram"),
            Stop(name="Guindy", latitude=13.0067, longitude=80.2206, route_name="Central – Tambaram"),
            Stop(name="Tambaram", latitude=12.9249, longitude=80.1000, route_name="Central – Tambaram"),
            Stop(name="Velachery", latitude=12.9750, longitude=80.2212, route_name="Guindy – Velachery"),
        ])
    db.session.commit()

with app.app_context():
    db.create_all()
    seed()

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
