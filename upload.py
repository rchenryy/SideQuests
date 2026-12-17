# Authors: Taniyah Hicks, Rachel Claire, Hadassah Mwazemba
"""
Contains the helper functions that are used to upload files
"""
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
    current_app
)
import db
import os
import magic
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
ALLOWED_MIME_TYPES = {"image/png", "image/jpeg", "image/gif"}


def allowed_file(filename):
    """function to check if the uploaded file is in the allowed extensions """
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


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
        pathname = os.path.join(current_app.config["UPLOADS"], sanitized_filename)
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

