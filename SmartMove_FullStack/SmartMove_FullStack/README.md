# SmartMove – Full-Stack Live Bus Tracking

A learning/demo full-stack project using Flask, Flask-SocketIO, SQLite, browser GPS and Leaflet/OpenStreetMap.

## Requirements
- Python 3.10+
- Internet connection for map tiles and Socket.IO client CDN
- Driver and passenger phones/browsers with location permission

## Run on Windows
1. Extract this ZIP.
2. Open the extracted `SmartMove_FullStack` folder in VS Code.
3. Open Terminal: **Terminal → New Terminal**.
4. Create and activate a virtual environment (optional but recommended):

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

5. Install packages:

   ```powershell
   py -m pip install -r requirements.txt
   ```

6. Start the server:

   ```powershell
   py app.py
   ```

7. Open `http://127.0.0.1:5000` for passengers.
8. Open `http://127.0.0.1:5000/operator` for the driver/operator.

## Test with two phones
For a same-Wi-Fi demonstration, run the server on your laptop and find its local IPv4 address using `ipconfig`. Open `http://LAPTOP-IP:5000` on both phones. Windows Firewall may ask permission. Phone GPS generally requires HTTPS or localhost; plain local HTTP may be blocked. For reliable phone testing, deploy the app to an HTTPS host.

## Demo flow
1. On Operator page, choose SM-101 and start live tracking.
2. Grant location permission.
3. On Passenger page, click “Use my current location”.
4. Watch the bus marker and ETA list update as GPS updates arrive.

## Important limitations
- This is a prototype, not a production transit dispatch system.
- The ETA currently uses straight-line distance × 1.35 divided by reported/assumed speed. It does **not** follow road geometry, bus stops, traffic or timetable constraints. Treat it as a rough estimate, not an accurate arrival promise.
- Browser geolocation tracking works while the page is active. Mobile operating systems may suspend GPS updates in the background or when the screen is locked.
- Do not use this demo for emergency or safety-critical transport decisions.
- Before public deployment: use HTTPS, authentication and role-based access, secure secrets, rate limiting, database backups, consent/privacy policy, route geometry and road-network routing, and a managed background GPS solution.
- SQLite is suitable for a local demo. Use PostgreSQL or a managed database for deployment. Use Redis/message queue if scaling Socket.IO across multiple server workers.
- The starter seeds two sample buses and four Chennai stops. Stops are sample data; the current ETA endpoint measures to the passenger's GPS coordinate, not a selected stop.

## Deploying
The existing Neocities static hosting cannot run Flask. Host this Flask app on a Python-capable service and point your domain/frontend to that backend, or serve both frontend and backend from the same host. Ensure the deployment supports WebSockets and HTTPS.
