from flask import Flask, request, jsonify, session, send_from_directory
from db import (
    init_db,
    authenticate_user,
    get_leaderboard,
    delete_user,
    list_users,
)

app = Flask(__name__, static_folder=".")
app.secret_key = "change_this_secret_key"

init_db()


@app.route("/")
def index():
    return send_from_directory(".", "web.html")


@app.route("/web.css")
def css():
    return send_from_directory(".", "web.css")


@app.route("/api/whoami")
def whoami():
    return jsonify({
        "user": session.get("user"),
        "admin": session.get("admin", False),
    })


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"ok": False, "error": "Username and password required"}), 400

    user = authenticate_user(username, password)
    if not user:
        return jsonify({"ok": False, "error": "Wrong username or password"}), 401

    session["user"] = user["username"]
    session["admin"] = user["is_admin"]

    return jsonify({
        "ok": True,
        "user": user["username"],
        "admin": user["is_admin"],
    })


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.pop("user", None)
    session.pop("admin", None)
    return jsonify({"ok": True})


@app.route("/api/leaderboard")
def api_leaderboard():
    if "user" not in session:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    return jsonify({
        "ok": True,
        "rows": get_leaderboard(),
        "admin": session.get("admin", False),
    })


@app.route("/api/delete_user", methods=["POST"])
def api_delete_user():
    if not session.get("admin"):
        return jsonify({"ok": False, "error": "Admin only"}), 403

    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()

    if not username:
        return jsonify({"ok": False, "error": "Username required"}), 400

    if username == "admin":
        return jsonify({"ok": False, "error": "Cannot delete admin"}), 400

    delete_user(username)
    return jsonify({"ok": True})


@app.route("/api/users")
def api_users():
    if not session.get("admin"):
        return jsonify({"ok": False, "error": "Admin only"}), 403

    return jsonify({
        "ok": True,
        "rows": list_users(),
    })


if __name__ == "__main__":
    app.run(debug=True)