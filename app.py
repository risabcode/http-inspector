from flask import Flask, render_template, request, redirect, url_for, abort
import json

from db.database import get_db
from services.http_client import send_request
from services.curl_generator import generate_curl

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    result = None

    if request.method == "POST":
        target = request.form["target"].strip()
        port = int(request.form["port"])
        method = request.form["method"]
        headers_raw = request.form["headers"]
        body = request.form["body"]

        protocol = "https" if port == 443 else "http"
        url = f"{protocol}://{target}:{port}"

        # Parse headers
        headers = {}
        for line in headers_raw.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip()] = v.strip()

        # Send request
        response, error, time_ms = send_request(method, url, headers, body)

        if response:
            status = response.status_code
            resp_headers = dict(response.headers)
            resp_body = response.text
        else:
            status = 0
            resp_headers = {}
            resp_body = error

        # Save to DB
        db = get_db()
        cur = db.cursor()
        cur.execute("""
            INSERT INTO request_logs (
                target_ip, port, method, url,
                request_headers, request_body,
                response_status, response_headers,
                response_body, response_time_ms
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            target,
            port,
            method,
            url,
            json.dumps(headers, indent=2),
            body,
            status,
            json.dumps(resp_headers, indent=2),
            resp_body,
            time_ms
        ))
        db.commit()
        log_id = cur.lastrowid
        cur.close()
        db.close()

        result = {
            "status": status,
            "body": resp_body,
            "curl": generate_curl(method, url, headers, body),
            "log_id": log_id
        }

    return render_template("index.html", result=result)


@app.route("/dashboard")
def dashboard():
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("""
        SELECT id, target_ip, port, method, url,
               response_status, response_time_ms, created_at
        FROM request_logs
        ORDER BY created_at DESC
    """)
    logs = cur.fetchall()
    cur.close()
    db.close()

    return render_template("dashboard.html", logs=logs)


@app.route("/logs/<int:log_id>")
def log_detail(log_id):
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM request_logs WHERE id = %s", (log_id,))
    log = cur.fetchone()
    cur.close()
    db.close()

    if not log:
        abort(404)

    return render_template("log_detail.html", log=log)


@app.route("/replay/<int:log_id>")
def replay(log_id):
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM request_logs WHERE id = %s", (log_id,))
    log = cur.fetchone()
    cur.close()
    db.close()

    if not log:
        abort(404)

    headers = json.loads(log["request_headers"])

    send_request(
        log["method"],
        log["url"],
        headers,
        log["request_body"]
    )

    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
