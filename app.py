import os
import secrets
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from mysql.connector import Error as DatabaseError

from db import close_db, connection, execute, rows
from online import enable_online_access

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
app.teardown_appcontext(close_db)


@app.before_request
def protect_forms():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(24)
    if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
        abort(400, "Form expired. Reload the page and try again.")


def field(name, limit):
    value = request.form.get(name, "").strip()
    if not value or len(value) > limit:
        raise ValueError("Enter a valid " + name.replace("_", " ") + ".")
    return value


def number(name, minimum=1):
    value = request.form.get(name, "")
    if not value.isascii() or not value.isdigit() or len(value) > 10:
        raise ValueError("Enter a whole number for " + name.replace("_", " ") + ".")
    value = int(value)
    if not minimum <= value <= 2147483647:
        raise ValueError("Value outside the allowed range for " + name.replace("_", " ") + ".")
    return value


def save_to(endpoint):
    """One commit boundary and one friendly error path for each submitted form."""
    def decorate(action):
        @wraps(action)
        def submit(**kwargs):
            try:
                message = action(**kwargs)
                connection().commit()
                flash(message, "success")
            except (ValueError, DatabaseError) as error:
                if "db" in g:
                    connection().rollback()
                if isinstance(error, ValueError):
                    message = str(error)
                elif error.errno == 1644:
                    message = error.msg
                else:
                    message = {
                        1062: "That phone number or prize name already exists.",
                        1452: "A selected record no longer exists.",
                        1213: "Another transaction was using this record. Please retry.",
                        1205: "This record is busy. Please retry.",
                    }.get(error.errno, "Could not save this entry. Check the values and database connection.")
                flash(message, "danger")
            return redirect(url_for(endpoint), code=303)
        return submit
    return decorate


def players_list():
    return rows("SELECT * FROM Player ORDER BY name")


def staff_list():
    return rows("SELECT staff_id, name, role FROM Staff ORDER BY name")


@app.get("/")
def dashboard():
    stats = rows("""SELECT
        (SELECT COALESCE(SUM(amount_paid),0) FROM Token_Purchase) AS sales,
        (SELECT COUNT(*) FROM Machine WHERE status='active') AS active,
        (SELECT COALESCE(SUM(tickets_won),0) FROM Game_Session
         WHERE play_time >= CURRENT_DATE AND play_time < CURRENT_DATE + INTERVAL 1 DAY) AS issued""")[0]
    activity = rows("""SELECT p.name, a.happened, a.detail FROM (
        SELECT player_id, play_time AS happened, CONCAT('Played ', m.name, ' · +', tickets_won, ' tickets') AS detail
        FROM Game_Session JOIN Machine m USING(machine_id)
        UNION ALL SELECT player_id, purchase_time, CONCAT('Bought ',tokens_bought,' tokens') FROM Token_Purchase
        UNION ALL SELECT player_id, redeemed_at, CONCAT('Redeemed ',quantity,' × ',z.name)
        FROM Redemption JOIN Redemption_Item USING(redemption_id) JOIN Prize z USING(prize_id)
        ) a JOIN Player p USING(player_id) ORDER BY happened DESC, detail, p.player_id LIMIT 12""")
    return render_template("dashboard.html", stats=stats, activity=activity,
                           alerts=rows("SELECT * FROM low_stock_prizes ORDER BY stock_qty,name"))


@app.get("/players")
def players():
    term = request.args.get("q", "").strip()
    match = "%" + term + "%"
    people = rows("SELECT * FROM Player WHERE name LIKE %s OR phone LIKE %s ORDER BY name", (match, match))
    return render_template("players.html", people=people, q=term)


@app.post("/players")
@save_to("players")
def add_player():
    email = request.form.get("email", "").strip() or None
    if email and (len(email) > 254 or "@" not in email):
        raise ValueError("Enter a valid email address.")
    execute("INSERT INTO Player (name,phone,email) VALUES (%s,%s,%s)",
            (field("name", 80), field("phone", 20), email))
    return "Player card created."


@app.get("/players/<int:player_id>")
def player_detail(player_id):
    player = rows("SELECT * FROM Player WHERE player_id=%s", (player_id,))
    if not player:
        abort(404)
    plays = rows("""SELECT play_time, m.name AS machine, score, tickets_won, tokens_charged
        FROM Game_Session JOIN Machine m USING(machine_id) WHERE player_id=%s
        ORDER BY play_time DESC, session_id DESC""", (player_id,))
    receipts = rows("""SELECT r.redemption_id AS receipt, redeemed_at, z.name AS prize, quantity,
        unit_ticket_cost*quantity AS tickets_spent, s.name AS staff
        FROM Redemption r JOIN Redemption_Item USING(redemption_id)
        JOIN Prize z USING(prize_id) JOIN Staff s USING(staff_id)
        WHERE player_id=%s ORDER BY redeemed_at DESC, receipt DESC""", (player_id,))
    return render_template("player_detail.html", player=player[0], plays=plays, receipts=receipts)


@app.get("/buy-tokens")
def buy_tokens():
    return render_template("buy_tokens.html", people=players_list(), staff=staff_list())


@app.post("/buy-tokens")
@save_to("buy_tokens")
def purchase():
    amount = number("amount_paid")
    if amount > 99999999:
        raise ValueError("Amount exceeds the purchase limit.")
    execute("CALL buy_tokens(%s,%s,%s)", (number("player_id"), number("staff_id"), amount))
    return f"Card topped up with {amount // 10} tokens."


@app.get("/play")
def play():
    return render_template("play.html", people=players_list(), machines=rows("SELECT * FROM Machine ORDER BY name"))


@app.post("/play")
@save_to("play")
def record_play():
    score = number("score", 0)
    tickets = score // 10 + (50 if score >= 1000 else 0)
    execute("INSERT INTO Game_Session (player_id,machine_id,score,tickets_won) VALUES (%s,%s,%s,%s)",
            (number("player_id"), number("machine_id"), score, tickets))
    return f"Play recorded. {tickets} tickets added to the card."


@app.get("/prizes")
def prizes():
    return render_template("prizes.html", prizes=rows("SELECT * FROM Prize ORDER BY ticket_cost,name"))


@app.post("/prizes")
@save_to("prizes")
def save_prize():
    values = (field("name", 80), field("category", 40), number("ticket_cost"), number("stock_qty", 0))
    if request.form.get("prize_id"):
        execute("UPDATE Prize SET name=%s,category=%s,ticket_cost=%s,stock_qty=%s WHERE prize_id=%s",
                (*values, number("prize_id")))
    else:
        execute("INSERT INTO Prize (name,category,ticket_cost,stock_qty) VALUES (%s,%s,%s,%s)", values)
    return "Prize inventory saved."


@app.get("/redeem")
def redeem():
    return render_template("redeem.html", people=players_list(), staff=staff_list(),
                           prizes=rows("SELECT * FROM Prize ORDER BY name"))


@app.post("/redeem")
@save_to("redeem")
def claim():
    execute("CALL redeem_prize(%s,%s,%s,%s)",
            (number("player_id"), number("staff_id"), number("prize_id"), number("quantity")))
    return "Redemption complete. Tickets and stock updated."


@app.get("/machines")
def machines():
    logs = rows("""SELECT l.*, m.name AS machine, s.name AS staff FROM Maintenance_Log l
        JOIN Machine m USING(machine_id) JOIN Staff s USING(staff_id)
        ORDER BY resolved, log_date DESC, log_id DESC""")
    return render_template("machines.html", machines=rows("SELECT * FROM Machine ORDER BY name"),
                           logs=logs, staff=staff_list())


@app.post("/machines/<int:machine_id>/status")
@save_to("machines")
def set_status(machine_id):
    status = field("status", 16)
    if status not in ("active", "maintenance"):
        raise ValueError("Choose a valid machine status.")
    execute("UPDATE Machine SET status=%s WHERE machine_id=%s", (status, machine_id))
    return "Machine status updated."


@app.post("/machines/log")
@save_to("machines")
def log_issue():
    machine = number("machine_id")
    execute("UPDATE Machine SET status='maintenance' WHERE machine_id=%s", (machine,))
    execute("INSERT INTO Maintenance_Log (machine_id,staff_id,issue) VALUES (%s,%s,%s)",
            (machine, number("staff_id"), field("issue", 255)))
    return "Issue logged. Machine placed in maintenance."


@app.post("/machines/log/<int:log_id>/resolve")
@save_to("machines")
def resolve(log_id):
    execute("UPDATE Maintenance_Log SET resolved=TRUE WHERE log_id=%s", (log_id,))
    return "Issue resolved. The floor operator can now review the machine status."


@app.get("/reports")
def reports():
    return render_template("reports.html",
        leaders=rows("SELECT name,total_tickets FROM leaderboard ORDER BY total_tickets DESC,player_id LIMIT 10"),
        revenue=rows("SELECT name,plays,revenue_rs FROM machine_revenue ORDER BY revenue_rs DESC,name"),
        low=rows("SELECT name,stock_qty FROM low_stock_prizes ORDER BY stock_qty,name"),
        popular=rows("SELECT name,units_redeemed FROM popular_prizes ORDER BY units_redeemed DESC,name"),
        waiting=rows("""SELECT player_id,name,total_tickets FROM Player p WHERE NOT EXISTS
            (SELECT 1 FROM Redemption r WHERE r.player_id=p.player_id) ORDER BY name"""))


if os.getenv("VERCEL") == "1" or os.getenv("ARCADE_HOSTED") == "1":
    enable_online_access(app)

if __name__ == "__main__":
    app.run()
