from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "bank_secret_key"


# ---------------- DATABASE CONNECTION ----------------
def get_db():
    conn = sqlite3.connect("bank.db")
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- CREATE TABLES ----------------
conn = get_db()
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
id INTEGER PRIMARY KEY AUTOINCREMENT,
username TEXT UNIQUE,
password TEXT,
balance REAL DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions(
id INTEGER PRIMARY KEY AUTOINCREMENT,
username TEXT,
type TEXT,
amount REAL,
details TEXT,
date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()


# ---------------- HOME ----------------
@app.route("/")
def home():
    return redirect("/login")


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET","POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users(username,password,balance) VALUES(?,?,?)",
                (username,password,0)
            )

            conn.commit()

            return redirect("/login")

        except:
            return "Username already exists"

    return render_template("register.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username,password)
        )

        user = cursor.fetchone()

        if user:
            session["user"] = username
            return redirect("/dashboard")

        else:
            return "Invalid login"

    return render_template("login.html")


# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/login")

    username = session["user"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT balance FROM users WHERE username=?",
        (username,)
    )

    balance = cursor.fetchone()["balance"]

    cursor.execute(
        "SELECT * FROM transactions WHERE username=? ORDER BY date DESC",
        (username,)
    )

    transactions = cursor.fetchall()

    # -------- CHART DATA --------
    cursor.execute("""
        SELECT type, SUM(amount) as total
        FROM transactions
        WHERE username=?
        GROUP BY type
    """,(username,))

    rows = cursor.fetchall()

    deposit = withdraw = transfer = 0

    for r in rows:

        if r["type"] == "DEPOSIT":
            deposit = r["total"]

        elif r["type"] == "WITHDRAW":
            withdraw = r["total"]

        elif r["type"] == "TRANSFER":
            transfer = r["total"]

    return render_template(
        "dashboard.html",
        user=username,
        balance=balance,
        transactions=transactions,
        deposit=deposit,
        withdraw=withdraw,
        transfer=transfer
    )


# ---------------- DEPOSIT ----------------
@app.route("/deposit", methods=["POST"])
def deposit():

    amount = float(request.form["amount"])
    username = session["user"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE users SET balance = balance + ? WHERE username=?",
        (amount,username)
    )

    cursor.execute(
        "INSERT INTO transactions(username,type,amount,details) VALUES(?,?,?,?)",
        (username,"DEPOSIT",amount,"Self Deposit")
    )

    conn.commit()

    return redirect("/dashboard")


# ---------------- WITHDRAW ----------------
@app.route("/withdraw", methods=["POST"])
def withdraw():

    amount = float(request.form["amount"])
    username = session["user"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT balance FROM users WHERE username=?",
        (username,)
    )

    balance = cursor.fetchone()["balance"]

    if amount > balance:
        return "Insufficient Balance"

    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE username=?",
        (amount,username)
    )

    cursor.execute(
        "INSERT INTO transactions(username,type,amount,details) VALUES(?,?,?,?)",
        (username,"WITHDRAW",amount,"Cash Withdrawal")
    )

    conn.commit()

    return redirect("/dashboard")


# ---------------- TRANSFER ----------------
@app.route("/transfer", methods=["POST"])
def transfer():

    receiver = request.form["receiver"]
    amount = float(request.form["amount"])
    sender = session["user"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT balance FROM users WHERE username=?",
        (sender,)
    )

    balance = cursor.fetchone()["balance"]

    if amount > balance:
        return "Insufficient Balance"

    cursor.execute(
        "SELECT * FROM users WHERE username=?",
        (receiver,)
    )

    if cursor.fetchone() is None:
        return "Receiver does not exist"

    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE username=?",
        (amount,sender)
    )

    cursor.execute(
        "UPDATE users SET balance = balance + ? WHERE username=?",
        (amount,receiver)
    )

    cursor.execute(
        "INSERT INTO transactions(username,type,amount,details) VALUES(?,?,?,?)",
        (sender,"TRANSFER",amount,"Sent to " + receiver)
    )

    cursor.execute(
        "INSERT INTO transactions(username,type,amount,details) VALUES(?,?,?,?)",
        (receiver,"TRANSFER",amount,"Received from " + sender)
    )

    conn.commit()

    return redirect("/dashboard")


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.pop("user",None)
    return redirect("/login")


# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)
