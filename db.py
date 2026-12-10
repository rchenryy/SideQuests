#
import pymysql
from pwd_context import hash_password


def insert_user(user, conn):
    """Use user dict to insert into user table, as well has hash the password 
    Return uid and redirect to login.html
    """
    hashed = hash_password(user["password"])

    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        try:
            curs.execute(
                """INSERT INTO user(name, class, bio, dob, email, password)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [
                    user["name"],
                    user["class"],
                    user["bio"],
                    user["dob"],
                    user["email"],
                    hashed,
                ],
            )
            conn.commit()
            uid = curs.lastrowid
            return uid
        except pymysql.err.IntegrityError as err:
            details = err.args
            print("error", details)
            if details[0] == pymysql.constants.ER.DUP_ENTRY:
                print(f"duplicate key for username {user['email']}")
            else:
                print("some other error!")
            # return None on any error
            return None


def insert_event(event, uid, conn):
    """Use event dict to insert into event table, return eid in order to redirect to event.html"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        price = event.get("price", 0) or 0
        attachment = event.get("attachment")
        event_type = ",".join(event.getlist("event_type"))
        curs.execute(
            """INSERT INTO event(uid, event_name, event_type, city, 
               date, meeting_point, description, attachment, price)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            [
                uid,
                event["event_name"],
                event_type,
                event["city"],
                event["date"],
                event["meeting_point"],
                event["description"],
                attachment,
                price,
            ],
        )
        conn.commit()
        eid = curs.lastrowid
        return eid


def insert_comment(uid, eid, comment, conn):
    """Use comment dict to insert a comment into the comment table, return cid in order to
    redirect to event.html"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """INSERT INTO comment(uid, eid, comment)
               VALUES (%s, %s, %s)""",
            [uid, eid, comment],
        )
        conn.commit()
        cid = curs.lastrowid
        return cid


def insert_response(uid, eid, cid, response, conn):
    """Use response dict to insert a response into the response table, return rid in order to
    redirect to event.html"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """INSERT INTO response(uid, eid, cid, response)
               VALUES (%s, %s, %s, %s)""",
            [uid, eid, cid, response],
        )
        conn.commit()
        rid = curs.lastrowid
        return rid


def insert_rsvp(rsvp, conn):
    """Use rsvp dict to insert a response into the rsvp table, return status of the rsvp"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """INSERT INTO rsvp(uid, eid, status)
               VALUES (%s, %s, %s)""",
            [rsvp["uid"], rsvp["eid"], rsvp["status"]],
        )
        conn.commit()


def login_user(email, conn):
    """Use email to find user in user table, return a user dict with uid and password for login purposes"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT uid, password
                FROM user
                WHERE email = %s;""",
            [email],
        )
        user = curs.fetchone()
        return user


def find_user(uid, conn):
    """Use uid to find user in user table, return a user dict with user information"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT uid, name, class, bio, dob, email
                FROM user
                WHERE uid = %s;""",
            [uid],
        )
        user = curs.fetchone()
        return user


def find_event(eid, conn):
    """Use the eid to find event in event table, return an event dict with event information"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT eid, uid, name, event_name, event_type, city, date, meeting_point, description, attachment, price
                FROM event
                INNER JOIN user USING (uid)
                WHERE eid = %s;""",
            [eid],
        )
        event = curs.fetchone()
        return event

def find_comment(cid, conn):
    """Use the cid to find comment in comment table, return a comment dict with comment information"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT cid, uid
            FROM comment
            WHERE cid = %s
            """,
            [cid],
        )
        comment = curs.fetchone()
        return comment

def find_response(rid, conn):
    """Use the rid to find response in response table, return a response dict with response information"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT rid, uid
            FROM response
            WHERE rid = %s
            """,
            [rid],
        )
        comment = curs.fetchone()
        return comment


def find_comments(eid, conn):
    """Use the eid to find comments in comment table, return a list of comment dicts with comment information"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT uid, cid, name, comment
                FROM comment
                INNER JOIN user USING (uid)
                WHERE eid = %s;""",
            [eid],
        )
        comments = curs.fetchall()
        return comments


def find_responses(cid, conn):
    """Use the cid to find multiple responses in response table, return a list of response dicts with response information"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT name, response, uid, rid
                FROM response
                INNER JOIN user USING (uid)
                WHERE cid = %s;""",
            [cid],
        )
        responses = curs.fetchall()
        return responses

def find_rsvps(uid, conn):
    """Use the uid to find all the rsvps of a user from the database, return a list of rsvp dicts with rsvp information"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
            curs.execute(
                """SELECT uid, eid, status
                    FROM rsvp
                    WHERE uid = %s;""",
                [uid],
            )
            rsvps = curs.fetchall()
            return rsvps

def update_rsvp(uid, rsvp, conn):
    """Update a user's RSVP for a specific event and return the updated RSVP."""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """UPDATE rsvp
               SET status = %s
               WHERE uid = %s AND eid = %s;""",
            [rsvp["status"], uid, rsvp["eid"]],
        )
        conn.commit()

        curs.execute(
            """SELECT uid, eid, status
               FROM rsvp
               WHERE uid = %s AND eid = %s;""",
            [uid, rsvp["eid"]],
        )
        return curs.fetchone()

def update_user(uid, user, conn):
    """Use the uid to update the user details and table in the database, return the updated user dict"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """UPDATE user 
                SET name = %s,
                    class = %s,
                    bio = %s,
                    dob = %s
                WHERE uid = %s;""",
            [user["name"], user["class"], user["bio"], user["dob"], uid],
        )
        conn.commit()
        curs.execute(
            """SELECT uid, name, class, bio, dob, email
                FROM user
                WHERE uid = %s;""",
            [uid],
        )
    return curs.fetchone()


def update_event(eid, event, conn):
    """Use the eid to update the event details and table in the database"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        price = event.get("price", 0) or 0
        event_type = ",".join(event.getlist("event_type"))
        curs.execute(
            """UPDATE event 
                SET event_name = %s,
                    event_type = %s,
                    city = %s,
                    date = %s,
                    meeting_point = %s,
                    description = %s,
                    price = %s
                WHERE eid = %s""",
            [
                event["event_name"],
                event_type,
                event["city"],
                event["date"],
                event["meeting_point"],
                event["description"],
                price,
                eid,
            ],
        )
    conn.commit()
    return

def update_comment(cid, response, conn):
    """Use the cid to update the comment details and table in the database"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """UPDATE comment 
                SET comment = %s
                WHERE cid = %s;""",
            [response, cid],
        )
        conn.commit()
        return
    
def update_response(rid, response, conn):
    """Use the rid to update the response details and table in the database"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """UPDATE response 
                SET response = %s
                WHERE rid = %s;""",
            [response, rid],
        )
        conn.commit()
        return

def delete_comment(cid, conn):
    """Use the cid to delete the comment from the comment table"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """DELETE FROM comment 
                WHERE cid = %s;""",
            [cid],
        )
        conn.commit()
        return
    
def delete_response(rid, conn):
    """Use the rid to delete the response from the response table"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """DELETE FROM response 
                WHERE rid = %s;""",
            [rid],
        )
        conn.commit()
        return
    
def search_events(pattern, conn):
    """Search for events in the database by name, return a list of event that were found"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT uid, name, eid, event_name, event_type, city, date, meeting_point, description, attachment, price
                FROM event
                INNER JOIN user USING (uid)
                WHERE event_name LIKE %s;""",
            [pattern],
        )
        events = curs.fetchall()
        return events

def search_users(pattern, conn):
    """Search for user in the database by name, return a list of users that were found"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT uid, name
                FROM user
                WHERE name LIKE %s;""",
            [pattern],
        )
        users = curs.fetchall()
        return users

def month_events(conn):
    """Search for events in the database that are happening the current month, return a list of events that were found"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """SELECT uid, name, eid, event_name, event_type, city, date, meeting_point, description, attachment, price
                FROM event
                INNER JOIN user USING (uid)
                WHERE MONTH(date) = MONTH(CURDATE()) 
                AND YEAR(date) = YEAR(CURDATE());"""
        )
        events = curs.fetchall()
        return events

def insert_picfile(eid, filename, conn):
    """Use eid to store the filename of an uploaded attachment of an event into the event table"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """UPDATE event
               SET attachment = %s
               WHERE eid = %s;""",
            [filename, eid]
        )
        conn.commit()

def delete_event(eid, conn):
    """Use the eid to delete the event from the event table"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """DELETE FROM event 
                WHERE eid = %s""",
            [eid]
        )
    conn.commit()
    return

def delete_user(uid, conn):
    """Use the uid to delete the user from the user table"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """DELETE FROM user 
                WHERE uid = %s""",
            [uid]
        )
    conn.commit()
    return

def find_rsvp_events(uid, conn):
    """Finds events that user RSVPed add organizer's name"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(
            """            
            SELECT 
                event.eid,
                event.event_name, 
                event.event_type,
                event.city,
                event.date,
                event.meeting_point,
                event.description,
                event.price,
                rsvp.status,
                user.name
            FROM event
            INNER JOIN rsvp ON event.eid = rsvp.eid
            INNER JOIN user ON event.uid = user.uid
            WHERE rsvp.uid = %s
            ORDER BY rsvp.status, event.date;
            """, [uid])
        events = curs.fetchall()
        return events

def insert_rsvp(value, uid, eid, conn):
    """Inserts new RSVP"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute('''
                INSERT INTO rsvp (uid, eid, status)
                VALUES (%s, %s, %s)
            ''', [uid, eid, value])
        conn.commit()
        return

def update_rsvp(value, uid, eid, conn):
    """Updates RSVP"""
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute('''
            UPDATE rsvp
            SET status = %s
            WHERE uid = %s AND eid = %s
        ''', [value, uid, eid])
        conn.commit()
        return

def filter_events(search_text, city, price, event_type, conn):
    """
    Find events matching the search text and selected filters
    """
    query = """
    SELECT uid, name, eid, event_name, event_type, city, date, 
    meeting_point, description, attachment, price
    FROM event
    INNER JOIN user USING (uid)
    WHERE 1=1
"""
    params = []

    # Filter by event name
    if search_text:
        query += " AND event_name LIKE %s"
        params.append(f"%{search_text}%")

    # Filter by city
    if city:
        query += " AND city LIKE %s"
        params.append(f"%{city}%")

    # Filter by price
    if price:
        query += " AND price <= %s"
        params.append(float(price))

    # Filter by event type
    if event_type:
        query += " AND FIND_IN_SET(%s, event_type)"
        params.append(event_type)

    query += " ORDER BY date"

    print("SQL Query:", query)
    print("SQL Parameters:", params)
    with conn.cursor(pymysql.cursors.DictCursor) as curs:
        curs.execute(query, params)
        return curs.fetchall()
