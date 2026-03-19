# app.py - Liam Full-Stack Deployment Ready
from flask import Flask, render_template, request, jsonify
import json
from datetime import datetime
import folium
from folium.plugins import MarkerCluster
import os

app = Flask(__name__)

# Load OpenCage API key from environment
OC_KEY = os.getenv("43fed22794f840c19b3a8de794b7e7fb")
if not OC_KEY:
    print("Warning: OPENCAGE_KEY not found. Geocoding will fail if used.")

# --- Homepage ---
@app.route("/")
def home():
    return render_template("index.html")

# --- Receive Location + IP ---
@app.route("/location", methods=["POST"])
def location():
    try:
        data = request.json
        ip = request.remote_addr
        lat = data.get("latitude")
        lon = data.get("longitude")

        if lat is None or lon is None:
            return jsonify({"status":"error","message":"Invalid coordinates"}), 400

        entry = {
            "ip": ip,
            "latitude": lat,
            "longitude": lon,
            "timestamp": datetime.now().isoformat()
        }

        # save coordinates
        os.makedirs(os.path.dirname("coords.json"), exist_ok=True)
        with open("coords.json", "a") as f:
            f.write(json.dumps(entry) + "\n")

        print("Received location:", entry)
        return jsonify({"status":"success","message":"Location saved"}), 200

    except Exception as e:
        print("Error saving location:", e)
        return jsonify({"status":"error","message":str(e)}), 500

# --- Embedded cyber map with clustering + pulsing latest visitor ---
@app.route("/map_embed")
def map_embed():
    m = folium.Map(location=[-1.286389, 36.817223], zoom_start=6, tiles="CartoDB dark_matter")
    cluster = MarkerCluster().add_to(m)

    total_visitors = 0
    last_timestamp = "N/A"

    try:
        if os.path.exists("coords.json"):
            with open("coords.json", "r") as f:
                entries = [json.loads(line) for line in f]

            for entry in entries:
                lat = entry.get("latitude")
                lon = entry.get("longitude")
                ip = entry.get("ip")
                timestamp = entry.get("timestamp")

                if lat and lon:
                    folium.CircleMarker(
                        location=[lat, lon],
                        radius=7,
                        color="#00ffcc",
                        fill=True,
                        fill_color="#00ffcc",
                        fill_opacity=0.6,
                        popup=f"IP: {ip}<br>Time: {timestamp}",
                        tooltip="Visitor Location"
                    ).add_to(cluster)

                    total_visitors += 1
                    last_timestamp = timestamp

            # Pulsing marker for latest visitor
            latest = entries[-1]
            folium.map.Marker(
                [latest["latitude"], latest["longitude"]],
                icon=folium.DivIcon(html="""
                    <div style="
                        width:16px;
                        height:16px;
                        background:#ff0055;
                        border-radius:50%;
                        box-shadow: 0 0 12px #ff0055;
                        animation: pulse 1s infinite;
                        ">
                    </div>
                    <style>
                    @keyframes pulse {
                        0% { transform: scale(0.8); opacity: 0.7; }
                        50% { transform: scale(1.5); opacity: 0.3; }
                        100% { transform: scale(0.8); opacity: 0.7; }
                    }
                    </style>
                """)
            ).add_to(m)

    except Exception as e:
        print("Error loading coords:", e)

    # Counter panel overlay
    folium.map.Marker(
        [-1.0, 36.0],
        icon=folium.DivIcon(html=f"""
        <div style="
            font-family:monospace;
            color:#00ffcc;
            background:#0f172a;
            padding:10px;
            border:2px solid #00ffcc;
            border-radius:8px;
            box-shadow:0 0 10px #00ffcc;
            ">
            Total Visitors: {total_visitors}<br>
            Last Visit: {last_timestamp}
        </div>
        """)
    ).add_to(m)

    return m._repr_html_()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="0.0.0.0", port=port)