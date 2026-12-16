# Authors: Taniyah Hicks, Rachel Claire, Hadassah Mwazemba
from flask import (
    Flask,
    url_for,
    request,
    render_template,
    redirect,
    session,
    flash,
    send_from_directory,
    jsonify,
)
import db
import pymysql
from pwd_context import verify_password
import sys, os, random
import magic
import secrets
from werkzeug.utils import secure_filename

app = Flask(__name__)

app.secret_key = secrets.token_hex(32)

# Error handling for bad requests
app.config["TRAP_BAD_REQUEST_ERRORS"] = True

# File uploads directory on team server
app.config["UPLOADS"] = "/students/squest/uploads/"
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # max file size of 5MB
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
ALLOWED_MIME_TYPES = {"image/png", "image/jpeg", "image/gif"}


# helper function to check if the uploaded file is in the allowed extensions
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/", methods=["POST", "GET"])
def login():
    if request.method == "GET":
        if session.get("user"):
            # log out user
            session.pop("user")
        return render_template("login.html")

    login = request.form
    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        # find user, check if exists
        user = db.login_user(login["email"], conn)

        if user:
            # check password
            valid, update = verify_password(login["password"], user["password"])
            if valid:
                session["user"] = db.find_user(user["uid"], conn)
                return redirect(url_for("main"))

            message = "Incorrect login. Please try again"
            return render_template("login.html", message=message)

        # no user with that email found
        message = "Incorrect login. Please try again"
        return render_template("login.html", message=message)


@app.route("/main")
def main():
    """Main page, queries events from current month"""
    user = session.get("user")
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        events = db.month_events(conn)
        return render_template("main.html", events=events)


@app.route("/new-user", methods=["POST", "GET"])
def new_user():
    """Create new user"""
    if request.method == "GET":
        return render_template(
            "new_user.html",
            user={"name": "", "email": "", "class": "", "dob": "", "bio": ""},
        )
    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        user = request.form
        uid = db.insert_user(user, conn)

        # check if uid is none, meaning duplicate email
        if uid:
            session["user"] = db.find_user(uid, conn)
            return redirect(url_for("user", uid=uid))

        message = "Username already taken, please change"
        return render_template("new_user.html", user=user, message=message)


def upload_file(eid, conn):
    """helper function to upload files to the server if a user chooses to upload a file when creating a new event"""
    if "attachment" not in request.files:
        # return none and proceed normally with the upload process
        return None

    try:
        attachment = request.files["attachment"]
        filename = attachment.filename

        if filename == "":
            return None

        # Check the extension of file
        if not allowed_file(filename):
            flash(
                "Invalid file extension. Allowed extensions are: png, jpg, jpeg, gif."
            )
            return redirect(url_for("event", eid=eid, edit="true"))

        # Sanitize the filename
        ext = filename.split(".")[-1].lower()
        sanitized_filename = secure_filename(f"{eid}.{ext}")

        # Inspect the file content
        header_bytes = attachment.read(2048)
        mime_type = magic.from_buffer(header_bytes, mime=True)
        attachment.seek(0)  # Reset file pointer to the beginning after reading

        if mime_type not in ALLOWED_MIME_TYPES:
            flash(
                "Invalid file type. Allowed types are: image/png, image/jpeg, image/gif."
            )
            return redirect(url_for("event", eid=eid, edit="true"))

        # Save the file in the directory
        pathname = os.path.join(app.config["UPLOADS"], sanitized_filename)
        # remove the file if it already exists to during uploading a new file for the same event
        if os.path.exists(pathname):
            os.remove(pathname)
        attachment.save(pathname)
        os.chmod(pathname, 0o644)

        # Insert the filename into the database
        db.insert_picfile(eid, sanitized_filename, conn)
        flash("File uploaded successfully!")
        return None  # to show successful upload and proceed with the rest of the event creation
    except Exception as e:
        print(f"Error uploading file: {e}")
        flash("An error occurred while uploading the file.")
        return redirect(url_for("event", eid=eid, edit="true"))


@app.route("/new-event", methods=["POST", "GET"])
def new_event():
    """New event with file upload feature"""
    user = session.get("user")
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        if request.method == "GET":
            return render_template("new_event.html")

        event = request.form
        eid = db.insert_event(event, session["user"]["uid"], conn)

        # calling the upload file functioon to handle the file upload if a file is attached
        upload_result = upload_file(eid, conn)
        if upload_result is not None:
            return upload_result  # flashes the error message and redirects to the event form if there was an error
        return redirect(url_for("event", eid=eid))


# helper function route to get the attached file from the database
@app.route("/pic/<int:eid>")
def pic(eid):
    """New event with file upload feature"""
    user = session.get("user")
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        event = db.find_event(eid, conn)
        # check if event exists
        if event and event["attachment"]:
            return send_from_directory(
                app.config["UPLOADS"], event["attachment"], max_age=0
            )
    return "No attachment found for this event.", 404


@app.route("/event/<eid>", methods=["POST", "GET"])
def event(eid):
    """Event Page which displays event details, RSVP form and comments/responses"""
    user = session.get("user")
    # check if logged in
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        event = db.find_event(eid, conn)

        if request.method == "GET":
            if event:

                comments = db.find_comments(eid, conn) or []
                event["event_type"] = [
                    tag.strip().capitalize()
                    for tag in (event["event_type"] or "").split(",")
                ]
                filename = event["attachment"]
                return render_template(
                    "event.html", event=event, comments=comments, filename=filename
                )

            # if someone messes with the url and the eid does not exist
            return redirect(url_for("main"))

        # Post delete an event
        if request.form.get("action") == "delete":
            # Cannot delete event that user did not create
            if event["uid"] == user["uid"]:
                db.delete_event(eid, conn)
                return redirect(url_for("main"))

        # Post update to event
        if event["uid"] == user["uid"]:
            # Cannot edit event that user did not create
            db.update_event(eid, request.form, conn)
            upload_err = upload_file(eid, conn)
            if upload_err is not None:
                return upload_err
            return redirect(url_for("event", eid=eid))

        # User is not the creator of the event and cannot delete/update
        return redirect(url_for("event", eid=eid))


@app.route("/comment/<cid>", methods=["PUT", "DELETE"])
def comment(cid):
    """Update or delete comment via AJAX
    
    The front end sends PUT or DELETE requests. The back end
    checks authentication and ownership before updating or
    deleting the comment in the database.
    """

    user = session.get("user")
    # check if user is logged in
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        comment = db.find_comment(cid, conn)
        # check if commenter is the user logged in
        if comment["uid"] == user["uid"]:

            # update a comment
            if request.method == "PUT":
                comment = request.form["comment"]
                db.update_comment(cid, comment, conn)
                return jsonify({"success": True})

            # delete a comment and its responses
            elif request.method == "DELETE":
                db.delete_comment(cid, conn)
                return jsonify({"success": True})

        # if user is not the author of the comment redirect to the event page
        return redirect(url_for("event", eid=comment["eid"]))


@app.route("/comments", methods=["POST"])
def comments():
    """Add a comment via AJAX
    
    The front end sends the comment text and event ID.
    The back end inserts the comment into the database and
    returns its new ID as JSON.
    """
    user = session.get("user")
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        comment = request.form
        cid = db.insert_comment(user["uid"], comment["eid"], comment["comment"], conn)
        return (
            jsonify(
                {
                    "success": True,
                    "cid": cid,
                }
            ),
            201,
        )


@app.route("/response/<rid>", methods=["PUT", "DELETE"])
def response(rid):
    """Update or delete response via AJAX
    
    The front end sends PUT or DELETE requests. The back end
    checks authentication and ownership before updating or
    deleting the response in the database.
    """
    user = session.get("user")
    # check if user is logged in
    if not user:
        flash("Please login")
        return redirect(url_for("login"))
    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        response = db.find_response(rid, conn)
        # check if author of response is logged in user
        if response["uid"] == user["uid"]:

            # update response
            if request.method == "PUT":
                new_response = request.form["response"]
                db.update_response(rid, new_response, conn)
                return jsonify({"success": True})

            # delete response
            elif request.method == "DELETE":
                db.delete_response(rid, conn)
                return jsonify({"success": True})

        # if user is not the author of the response redirect to the event page
        return redirect(url_for("event", eid=response["eid"]))


@app.route("/responses", methods=["POST"])
def responses():
    """Add new response
    
    The front end sends the response text, event ID and comment ID.
    The back end inserts the response into the database and
    returns its new ID as JSON.
    """
    user = session.get("user")
    # check if user is logged in
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        response = request.form
        rid = db.insert_response(
            user["uid"], response["eid"], response["cid"], response["response"], conn
        )
        return (
            jsonify(
                {
                    "success": True,
                    "rid": rid,
                }
            ),
            201,
        )


@app.route("/user/<uid>", methods=["POST", "GET"])
def user(uid):
    """
    User endpoint; Used to view other profiles and edit/delete profile if the appropriate user is logged in
    """

    user = session.get("user")
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        user = db.find_user(uid, conn)

        if request.method == "POST":
            # Cannot edit user that user did not create
            if int(uid) == session["user"]["uid"]:

                # Delete profile
                if request.form.get("action") == "delete":
                    db.delete_user(uid, conn)
                    session.clear()
                    return redirect(url_for("login"))

                # Update profile
                user = request.form
                session["user"] = db.update_user(uid, user, conn)
                return redirect(url_for("user", uid=uid))

            # Page re-rendered if profile is not the logged in user
            return render_template("user.html", user=user)

        elif request.method == "GET":
            return render_template("user.html", user=user)


# search function


@app.route("/search")
def search():
    """
    Allows users to search for an event or person.
    """
    user = session.get("user")
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    search_text = request.args.get("search", "").strip()
    search_type = request.args.get("type", "events")

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        pattern = f"%{search_text}%" if search_text else ""

        # Get the month's events
        month_events = db.month_events(conn)

        # Search for users
        if search_type == "users":

            users = db.search_users(pattern, conn)

            # No user found
            if len(users) == 0:
                flash("No users found.")
                return render_template("main.html", events=month_events)

            # Redirect to single user page
            if len(users) == 1:
                uid = users[0]["uid"]
                return redirect(url_for("user", uid=uid))

            # Display users that match query
            # NOTE: Events shown are the events from current month
            return render_template("main.html", events=month_events, users=users)

        # Searching for events, no user results
        events = db.search_events(pattern, conn)

        # No events found
        if len(events) == 0:
            flash("No events found.")
            return render_template("main.html", events=events)

        # Redirect to event page if there is only one match
        if len(events) == 1:
            eid = events[0]["eid"]
            return redirect(url_for("event", eid=eid))

        # Display events that match query
        return render_template("main.html", events=events)


@app.route("/filter")
def filter():
    """Users can filter events by price, event type, or city."""

    user = session.get("user")
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    city = request.args.get("city", "").strip()
    price = request.args.get("price", "")
    event_type = request.args.get("event_type", "")

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:

        # Search and filter events
        events = db.filter_events(city, price, event_type, conn)

        # Display matching events
        return render_template(
            "main.html", events=events, city=city, price=price, selected_type=event_type
        )


@app.route("/rsvp", methods=["POST", "GET"])
def rsvp():
    """
    Displays all of the events a user has rsvped to, sorted by
    'yes', 'maybe', 'no'.
    """
    user = session.get("user")
    if not user:
        flash("Please login")
        return redirect(url_for("login"))
    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:
        uid = user["uid"]
        events = db.find_rsvp_events(uid, conn)
        return render_template("rsvp.html", events=events)


@app.route("/rsvp/<eid>/", methods=["POST"])
def rsvp_event(eid):
    """
    Allows users to RSVP to an event
    """
    user = session.get("user")
    if not user:
        flash("Please login")
        return redirect(url_for("login"))

    with pymysql.connect(read_default_file="~/.my.cnf", database="squest_db") as conn:

        # Ensure event exists
        event = db.find_event(eid, conn)
        if not event:
            return redirect(url_for("main"))

        uid = user["uid"]
        if event["uid"] == uid:
            # Cannot rsvp to an event you've created
            return redirect(url_for("event", eid=eid))

        # validate form input
        value = request.form.get("status")
        options = {"yes", "no", "maybe"}
        if value not in options:
            return redirect(url_for("event", eid=eid))

        # uses on duplicate key to either insert or update
        db.insert_rsvp(value, uid, eid, conn)

        return redirect(url_for("rsvp"))


if __name__ == "__main__":
    import os

    uid = os.getuid()
    app.debug = True
    app.run("0.0.0.0", uid)
