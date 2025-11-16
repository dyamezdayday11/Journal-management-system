from flask import Flask, render_template, request, redirect, session, url_for, abort
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret123"

DATABASE = "database.db"

# ---------- DATABASE SETUP ----------
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # USERS TABLE
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            avatar TEXT
        )
    ''')

    # JOURNALS TABLE
    cur.execute('''
        CREATE TABLE IF NOT EXISTS journals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT,
            title TEXT,
            content TEXT,
            visibility TEXT,
            likes INTEGER DEFAULT 0,
            created_at TEXT,
            FOREIGN KEY(user) REFERENCES users(username)
        )
    ''')

    # COMMENTS TABLE
    cur.execute('''
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            journal_id INTEGER,
            username TEXT,
            comment TEXT,
            FOREIGN KEY(journal_id) REFERENCES journals(id),
            FOREIGN KEY(username) REFERENCES users(username)
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# ---------- HOME ----------
@app.route("/")
def index():
    return render_template("index.html")

# ---------- SIGNUP ----------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        avatar = "avatar1.png"  # default

        conn = get_db_connection()
        try:
            conn.execute("INSERT INTO users (username, password, avatar) VALUES (?, ?, ?)",
                         (username, password, avatar))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return "Username already exists"
        conn.close()
        return redirect("/login")
    return render_template("signup.html")

# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and user["password"] == password:
            session["user"] = username
            return redirect("/")
        return "Invalid credentials"

    return render_template("login.html")

# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")

# ---------- WRITE JOURNAL ----------
@app.route("/journal", methods=["GET", "POST"])
def journal():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        visibility = request.form["visibility"]
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = get_db_connection()
        conn.execute("INSERT INTO journals (user, title, content, visibility, created_at) VALUES (?, ?, ?, ?, ?)",
                     (session["user"], title, content, visibility, created_at))
        conn.commit()
        conn.close()
        return redirect("/view")

    return render_template("journal.html")

# ---------- VIEW JOURNALS ----------
@app.route("/view", methods=["GET", "POST"])
def view():
    if "user" not in session and request.method == "POST":
        return redirect("/login")

    conn = get_db_connection()

    # Fetch visible journals
    if "user" in session:
        user = session["user"]
        journals = conn.execute(
            "SELECT * FROM journals WHERE visibility='public' OR user=? ORDER BY created_at DESC", (user,)
        ).fetchall()
    else:
        journals = conn.execute(
            "SELECT * FROM journals WHERE visibility='public' ORDER BY created_at DESC"
        ).fetchall()

    # Handle new comment
    if request.method == "POST":
        journal_id = int(request.form["journal_id"])
        comment_text = request.form["comment"]
        username = session["user"]
        conn.execute(
            "INSERT INTO comments (journal_id, username, comment) VALUES (?, ?, ?)",
            (journal_id, username, comment_text)
        )
        conn.commit()
        return redirect("/view")

    # Fetch all comments
    comment_rows = conn.execute("SELECT * FROM comments").fetchall()

    # Fetch all users for avatars
    user_rows = conn.execute("SELECT * FROM users").fetchall()
    conn.close()

    users = {u["username"]: u for u in user_rows}

    # Organize comments by journal
    comments_dict = {}
    for c in comment_rows:
        jid = c["journal_id"]
        if jid not in comments_dict:
            comments_dict[jid] = []
        comments_dict[jid].append({
            "username": c["username"],
            "comment": c["comment"]
        })

    return render_template(
        "view.html",
        journals=journals,
        comments=comments_dict,
        users=users
    )

# ---------- LIKE JOURNAL ----------
@app.route("/like/<int:id>", methods=["POST"])
def like_journal(id):
    conn = get_db_connection()
    journal = conn.execute("SELECT likes FROM journals WHERE id=?", (id,)).fetchone()
    if not journal:
        conn.close()
        abort(404)

    new_likes = journal["likes"] + 1
    conn.execute("UPDATE journals SET likes=? WHERE id=?", (new_likes, id))
    conn.commit()
    conn.close()
    return redirect("/view")

# ---------- DELETE JOURNAL ----------
@app.route("/delete/<int:id>", methods=["POST"])
def delete_journal(id):
    if "user" not in session:
        return redirect("/login")

    conn = get_db_connection()
    conn.execute("DELETE FROM journals WHERE id=? AND user=?", (id, session["user"]))
    conn.commit()
    conn.close()
    return redirect("/view")

# ---------- PROFILE ----------
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user" not in session:
        return redirect("/login")
    username = session["user"]

    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    user_journals = conn.execute("SELECT * FROM journals WHERE user=?", (username,)).fetchall()
    conn.close()

    if request.method == "POST":
        selected_avatar = request.form.get("avatar")
        conn = get_db_connection()
        conn.execute("UPDATE users SET avatar=? WHERE username=?", (selected_avatar, username))
        conn.commit()
        conn.close()
        user = dict(user)
        user["avatar"] = selected_avatar

    return render_template("profile.html", user=user, journals=user_journals)

# ---------- ABOUT & CONTACT ----------
@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")

if __name__ == "__main__":
    app.run(debug=True)
