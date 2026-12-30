
from flask import Flask, render_template, request,Response
from flask_socketio import SocketIO, join_room, emit

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

waiting_user = None
user_rooms = {}
user_partners = {}


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/sitemap.xml")
def sitemap():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
        <url>
            <loc>https://randomchat-mxxa.onrender.com/</loc>
        </url>
    </urlset>"""

    return Response(xml, mimetype="application/xml")


@app.route("/robots.txt")
def robots():
    text = """User-agent: *
Allow: /

Sitemap: https://randomchat-mxxa.onrender.com/sitemap.xml"""

    return Response(text, mimetype="text/plain")


def find_partner(sid):

    global waiting_user

    if waiting_user is None:

        waiting_user = sid
        socketio.emit("waiting", to=sid)

    else:

        partner = waiting_user
        waiting_user = None

        if partner not in user_rooms:

            room = partner + "_" + sid

            join_room(room, sid=sid)
            join_room(room, sid=partner)

            user_rooms[sid] = room
            user_rooms[partner] = room

            user_partners[sid] = partner
            user_partners[partner] = sid

            socketio.emit("matched", to=sid)
            socketio.emit("matched", to=partner)

        else:
            find_partner(sid)


def leave_chat(sid):

    global waiting_user

    if waiting_user == sid:
        waiting_user = None

    partner = user_partners.pop(sid, None)
    room = user_rooms.pop(sid, None)

    if partner:

        user_partners.pop(partner, None)
        user_rooms.pop(partner, None)

        socketio.emit("partner_left", to=partner)


@socketio.on("find_stranger")
def handle_find():

    sid = request.sid
    find_partner(sid)


@socketio.on("next_stranger")
def handle_next():

    sid = request.sid

    leave_chat(sid)
    find_partner(sid)


@socketio.on("chat_message")
def handle_message(data):

    sid = request.sid
    room = user_rooms.get(sid)

    if room:

        socketio.emit("chat_message", {
            "username": data["username"],
            "message": data["message"],
            "sender": sid
        }, room=room)

@socketio.on("next_stranger_stop")
def handle_stop():
    leave_chat(request.sid) 

@socketio.on("disconnect")
def handle_disconnect():

    leave_chat(request.sid)


if __name__ == "__main__":
    socketio.run(app, debug=True, host="0.0.0.0")
