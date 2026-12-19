import secrets
import string
from flask import Blueprint, jsonify, request
from db import get_connection
from auth import current_user_id

teams_bp = Blueprint("teams", __name__)


def not_logged_in():
    return jsonify(error="Please log in first"), 401


@teams_bp.get("/team")
def get_team():
    user_id = current_user_id()
    if user_id is None:
        return not_logged_in()

    mydb = get_connection()
    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT team_id FROM users WHERE user_id = %s", (user_id,))
    user = cursor.fetchone()

    if user is None or user["team_id"] is None:
        mydb.close()
        return jsonify(in_team=False)

    cursor.execute("SELECT name, code FROM teams WHERE team_id = %s", (user["team_id"],))
    team = cursor.fetchone()
    cursor.execute("SELECT user_id, email, points FROM users WHERE team_id = %s ORDER BY points DESC", (user["team_id"],))
    rows = cursor.fetchall()
    mydb.close()

    members = []
    total = 0
    for r in rows:
        total += r["points"]
        name = "You" if r["user_id"] == user_id else r["email"].split("@")[0]
        members.append({"name": name, "points": r["points"]})

    return jsonify(in_team=True, name=team["name"], code=team["code"], total=total, members=members)


@teams_bp.post("/team/create")
def create_team():
    user_id = current_user_id()
    if user_id is None:
        return not_logged_in()

    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if name == "" or len(name) > 100:
        return jsonify(error="Enter a team name of 1 to 100 characters"), 400

    mydb = get_connection()
    cursor = mydb.cursor(dictionary=True)

    while True:
        code = "".join([secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6)])
        cursor.execute("SELECT team_id FROM teams WHERE code = %s", (code,))
        if cursor.fetchone() is None:
            break

    cursor.execute("INSERT INTO teams (name, code) VALUES (%s, %s)", (name, code))
    team_id = cursor.lastrowid
    cursor.execute("UPDATE users SET team_id = %s WHERE user_id = %s", (team_id, user_id))
    mydb.commit()
    mydb.close()

    return jsonify(message="Team created", code=code), 201


@teams_bp.post("/team/join")
def join_team():
    user_id = current_user_id()
    if user_id is None:
        return not_logged_in()

    data = request.get_json(silent=True) or {}
    code = str(data.get("code", "")).strip().upper()

    mydb = get_connection()
    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT team_id FROM teams WHERE code = %s", (code,))
    team = cursor.fetchone()

    if team is None:
        mydb.close()
        return jsonify(error="No team found with that code"), 404

    cursor.execute("UPDATE users SET team_id = %s WHERE user_id = %s", (team["team_id"], user_id))
    mydb.commit()
    mydb.close()

    return jsonify(message="Joined team")


@teams_bp.post("/team/leave")
def leave_team():
    user_id = current_user_id()
    if user_id is None:
        return not_logged_in()

    mydb = get_connection()
    cursor = mydb.cursor()
    cursor.execute("UPDATE users SET team_id = NULL WHERE user_id = %s", (user_id,))
    mydb.commit()
    mydb.close()

    return jsonify(message="Left team")
