"""Integration check against a freshly seeded, disposable database ending in _verify."""
import os
import unittest
from uuid import uuid4

from app import app
from db import rows


@unittest.skipUnless(os.getenv("DB_NAME", "").endswith("_verify"), "requires a disposable *_verify database")
class VivaTest(unittest.TestCase):
    def test_counter_workflow(self):
        app.config["TESTING"] = True
        client = app.test_client()
        for path in ("/", "/players", "/players/1", "/buy-tokens", "/play", "/prizes",
                     "/redeem", "/machines", "/reports"):
            self.assertEqual(client.get(path).status_code, 200, path)
        with client.session_transaction() as state:
            csrf = state["csrf"]

        def submit(path, data, message):
            response = client.post(path, data={**data, "csrf": csrf}, follow_redirects=True)
            self.assertEqual(response.status_code, 200)
            self.assertIn(message, response.get_data(as_text=True))

        def row(sql, args=()):
            with app.app_context():
                return rows(sql, args)[0]

        phone = uuid4().hex[:18]
        submit("/players", {"name": "Viva Test", "phone": phone}, "Player card created")
        submit("/players", {"name": "Duplicate", "phone": phone}, "already exists")
        player = row("SELECT player_id FROM Player WHERE phone=%s", (phone,))["player_id"]
        self.assertIn(phone, client.get("/players", query_string={"q": phone}).get_data(as_text=True))
        def balances():
            return row("SELECT card_balance,total_tickets FROM Player WHERE player_id=%s", (player,))

        play = {"player_id": player, "machine_id": 1, "score": 1000}
        purchase = {"player_id": player, "staff_id": 1, "amount_paid": 100}
        submit("/play", play, "Insufficient tokens")
        submit("/buy-tokens", {**purchase, "amount_paid": 11}, "multiple of Rs 10")
        submit("/buy-tokens", purchase, "10 tokens")
        submit("/play", {**play, "machine_id": 8}, "under maintenance")
        submit("/play", play, "150 tickets added")
        self.assertEqual(balances(), {"card_balance": 7, "total_tickets": 150})

        claim = {"player_id": player, "staff_id": 1, "prize_id": 1, "quantity": 2}
        submit("/redeem", claim, "Redemption complete")
        submit("/redeem", {**claim, "prize_id": 15}, "Insufficient stock")
        submit("/redeem", {**claim, "quantity": 100}, "Insufficient tickets")
        self.assertEqual(balances(), {"card_balance": 7, "total_tickets": 130})
        self.assertEqual(row("SELECT COUNT(*) AS n FROM Redemption WHERE player_id=%s", (player,))["n"], 1)
        self.assertIn("Orbit Sticker", client.get(f"/players/{player}").get_data(as_text=True))

        prize = {"name": "Test " + phone, "category": "Test", "ticket_cost": 10, "stock_qty": 4}
        submit("/prizes", prize, "inventory saved")
        prize_id = row("SELECT prize_id FROM Prize WHERE name=%s", (prize["name"],))["prize_id"]
        submit("/prizes", {**prize, "prize_id": prize_id, "stock_qty": 6}, "inventory saved")
        self.assertEqual(row("SELECT stock_qty FROM Prize WHERE prize_id=%s", (prize_id,))["stock_qty"], 6)
        submit("/machines/log", {"machine_id": 2, "staff_id": 3, "issue": phone}, "placed in maintenance")
        log = row("SELECT log_id FROM Maintenance_Log WHERE issue=%s", (phone,))["log_id"]
        submit(f"/machines/log/{log}/resolve", {}, "Issue resolved")
        submit("/machines/2/status", {"status": "active"}, "status updated")
        self.assertEqual(client.post("/play", data=play).status_code, 400)
