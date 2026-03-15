from flask import Flask, request, jsonify, session, send_from_directory
import json
import hashlib
import os

app = Flask(__name__, static_folder='.')
app.secret_key = "super_secret_key"

ACCOUNTS_FILE = "accounts.json"


def load_accounts():
    if not os.path.exists(ACCOUNTS_FILE):
        return {"users": {}}

    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_accounts(data):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


@app.route("/")
def index():
    return send_from_directory(".", "web.html")


@app.route("/web.css")
def css():
    return send_from_directory(".", "web.css")


@app.route("/api/login", methods=["POST"])
def login():

    data = request.json
    username = data.get("username")
    password = data.get("password")

    # ADMIN LOGIN
    if username == "admin" and password == "admin":
        session["user"] = "admin"
        session["admin"] = True
        return jsonify({"ok": True, "admin": True})

    accounts = load_accounts()

    if username not in accounts["users"]:
        return jsonify({"ok": False, "error": "User not found"})

    stored_hash = accounts["users"][username]["password_hash"]
    entered_hash = hashlib.sha256(password.encode()).hexdigest()

    if stored_hash == entered_hash:
        session["user"] = username
        session["admin"] = False
        return jsonify({"ok": True, "admin": False})

    return jsonify({"ok": False, "error": "Wrong password"})


@app.route("/api/leaderboard")
def leaderboard():

    if "user" not in session:
        return jsonify({"ok": False, "error": "Not logged in"})

    accounts = load_accounts()

    rows = []

    for name, data in accounts["users"].items():
        rows.append({
            "name": name,
            "kills": data.get("kills", 0)
        })

    rows.sort(key=lambda x: x["kills"], reverse=True)

    return jsonify({
        "ok": True,
        "rows": rows,
        "admin": session.get("admin", False)
    })


@app.route("/api/delete_user", methods=["POST"])
def delete_user():

    if not session.get("admin"):
        return jsonify({"ok": False, "error": "Admin only"})

    username = request.json.get("username")

    accounts = load_accounts()

    if username in accounts["users"]:
        del accounts["users"][username]
        save_accounts(accounts)

    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(debug=True)