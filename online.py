"""Protect the hosted console using the same signing key across Vercel workers."""
import os
import secrets
from datetime import timedelta

from flask import abort, redirect, render_template, request, session, url_for


def enable_online_access(app):
    code = os.getenv("ARCADE_ACCESS_CODE", "")
    if len(code) < 24 or not code.isascii():
        raise RuntimeError("Set ARCADE_ACCESS_CODE to a random, 24+ character ASCII value in .env.")

    if len(app.secret_key) < 32:
        raise RuntimeError("Configure a strong SECRET_KEY for hosted sessions.")
    app.config.update(
        SESSION_COOKIE_NAME="__Host-arcade",
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        MAX_CONTENT_LENGTH=65536,
    )

    @app.before_request
    def require_operator():
        if request.endpoint in ("login", "static") or session.get("operator"):
            return
        if request.method == "POST":
            abort(403)
        return redirect(url_for("login"))

    @app.after_request
    def private_response(response):
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            supplied = request.form.get("code", "").encode()
            if not secrets.compare_digest(supplied, code.encode()):
                return render_template("login.html", invalid=True), 401
            if not os.getenv("DB_HOST"):
                return render_template("login.html", unavailable=True), 503
            session.clear()
            session.permanent = True
            session["operator"] = True
            return redirect(url_for("dashboard"), code=303)
        return render_template("login.html")

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"), code=303)
