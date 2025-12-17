import time
from collections import defaultdict, deque
from flask import Flask, request, redirect, jsonify

# =====================
# CONFIG
# =====================
WINDOW_SECONDS = 5
MAX_REQUESTS = 20
BLOCK_DURATION = 5

# =====================
# STATE
# =====================
request_times = defaultdict(lambda: deque())
blocked_until = defaultdict(float)

app = Flask(__name__)

# =====================
# HELPERS
# =====================
def get_ip():
    return request.remote_addr

def is_blocked(ip):
    now = time.time()
    if now < blocked_until[ip]:
        return True

    if blocked_until[ip] != 0:
        blocked_until[ip] = 0
        request_times[ip].clear()

    return False

def record_request(ip, count=1):
    now = time.time()
    for _ in range(count):
        request_times[ip].append(now)

    while request_times[ip] and now - request_times[ip][0] > WINDOW_SECONDS:
        request_times[ip].popleft()

def should_block(ip):
    return len(request_times[ip]) > MAX_REQUESTS

def apply_block(ip):
    blocked_until[ip] = time.time() + BLOCK_DURATION

# =====================
# STATS ENDPOINT (READ-ONLY)
# =====================
@app.route("/stats")
def stats():
    ip = get_ip()
    return jsonify({
        "count": len(request_times[ip]),
        "max": MAX_REQUESTS
    })

# =====================
# MAIN ROUTE
# =====================
@app.route("/")
def index():
    ip = get_ip()
    now = time.time()

    # BLOCKED PAGE
    if is_blocked(ip):
        remaining = max(0, int(blocked_until[ip] - now))
        return f"""
    <html>
    <head>
    <style>
        body {{
            font-family: Arial;
            background: #f8d7da;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
        }}
        .card {{
            background: white;
            padding: 30px;
            border-radius: 8px;
            text-align: center;
            box-shadow: 0 4px 10px rgba(0,0,0,0.1);
        }}
        .timer {{
            font-size: 22px;
            font-weight: bold;
        }}
    </style>
    </head>
    <body>
        <div class="card">
            <h2 style="color:#c82333;">Abnormal Activity Detected</h2>
            <p>Retry in <span class="timer" id="t">{remaining}</span> seconds</p>
        </div>

        <script>
            let t = {remaining};
            const timer = document.getElementById("t");

            // Update countdown
            const interval = setInterval(function() {{
                if (t > 0) {{
                    t--;
                    timer.innerText = t;
                }}
            }}, 1000);

            // Guaranteed reload
            setTimeout(function() {{
                clearInterval(interval);
                location.reload();
            }}, {remaining} * 1000);
        </script>
    </body>
    </html>
    """


    # RECORD REQUEST
    if request.args.get("attack") == "1":
        record_request(ip, count=25)
    else:
        record_request(ip)

    if should_block(ip):
        apply_block(ip)
        return redirect("/")

    # NORMAL PAGE WITH METER
    return """
    <html>
    <head>
    <style>
        body {
            font-family: Arial;
            background: #f4f6f8;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
        }
        .card {
            background: white;
            padding: 30px;
            border-radius: 8px;
            width: 420px;
            text-align: center;
        }
        .bar-container {
            background: #e0e0e0;
            border-radius: 20px;
            overflow: hidden;
            margin: 20px 0;
        }
        .bar {
            height: 20px;
            width: 0%;
            background: #28a745;
            transition: width 0.3s;
        }
        button {
            padding: 10px 18px;
            font-size: 15px;
            background: #007bff;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
        }
    </style>
    </head>
    <body>
        <div class="card">
            <h2>Behavior-Based Access Control</h2>
            <p>Traffic Intensity</p>

            <div class="bar-container">
                <div class="bar" id="bar"></div>
            </div>

            <p id="label">Normal</p>

            <button onclick="location.href='/?attack=1'">
                Trigger Abnormal Behavior
            </button>
        </div>

        <script>
            function updateMeter() {
                fetch('/stats')
                    .then(r => r.json())
                    .then(d => {
                        let percent = Math.min(100, (d.count / d.max) * 100);
                        const bar = document.getElementById('bar');
                        bar.style.width = percent + '%';

                        if (percent < 70) {
                            bar.style.background = '#28a745';
                            document.getElementById('label').innerText = 'Normal';
                        } else if (percent < 100) {
                            bar.style.background = '#ffc107';
                            document.getElementById('label').innerText = 'Suspicious';
                        } else {
                            bar.style.background = '#dc3545';
                            document.getElementById('label').innerText = 'Critical';
                        }
                    });
            }

            setInterval(updateMeter, 500);
        </script>
    </body>
    </html>
    """

# =====================
# MAIN
# =====================
if __name__ == "__main__":
    app.run(port=5000, debug=False)
