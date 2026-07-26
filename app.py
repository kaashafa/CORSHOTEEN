import os
import click
from pathlib import Path
from dotenv import load_dotenv

# Load variables from .env into the environment BEFORE Config reads them.
# Without this, `python app.py` (unlike `flask run`) will not see DATABASE_URL,
# MIDTRANS_*, SECRET_KEY, etc. from your .env file.
# Using an explicit path (next to this app.py file) avoids any ambiguity
# about the current working directory when the app is started.
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=_env_path)

if os.environ.get("DATABASE_URL"):
    print(f"[startup] .env loaded from {_env_path} — DATABASE_URL detected (using external DB).")
else:
    print(f"[startup] .env NOT found or DATABASE_URL empty (looked in {_env_path}) — "
          f"falling back to local SQLite.")

_mt_server_key = os.environ.get("MIDTRANS_SERVER_KEY", "")
_mt_is_prod = os.environ.get("MIDTRANS_IS_PRODUCTION", "false").lower() == "true"
if _mt_server_key:
    _masked = _mt_server_key[:14] + "..." if len(_mt_server_key) > 14 else _mt_server_key
    print(f"[startup] Midtrans server key loaded: {_masked} | IS_PRODUCTION={_mt_is_prod}")
    # Note: not all Midtrans accounts prefix sandbox keys with "SB-" — use the
    # key exactly as shown in your dashboard, don't add/remove prefixes manually.
    if _mt_is_prod and _mt_server_key.startswith("SB-"):
        print("[startup] WARNING: IS_PRODUCTION=true but key starts with 'SB-' — this combination usually fails.")
else:
    print("[startup] WARNING: MIDTRANS_SERVER_KEY is empty — payment will not work.")

from flask import Flask, render_template

from config import config_map
from extensions import db, login_manager, csrf, limiter
from helpers import format_rupiah


def create_app(config_name=None):
    app = Flask(__name__)
    config_name = config_name or os.environ.get("FLASK_ENV", "development")
    app.config.from_object(config_map.get(config_name, config_map["default"]))

    # --- Init extensions ---
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # --- Jinja filters ---
    app.jinja_env.filters["rupiah"] = format_rupiah

    # --- User loader ---
    from models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # --- Blueprints ---
    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.account import account_bp
    from routes.cart import cart_bp
    from routes.checkout import checkout_bp
    from routes.reviews import reviews_bp
    from routes.admin_auth import admin_auth_bp
    from routes.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(checkout_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(admin_auth_bp, url_prefix="/admin")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # Midtrans notification webhook must NOT be CSRF-checked (server to server call)
    csrf.exempt(checkout_bp)

    # --- Context processor: expose store info + cart count everywhere ---
    @app.context_processor
    def inject_globals():
        from flask_login import current_user
        from models import CartItem, Artist

        cart_count = 0
        if current_user.is_authenticated:
            cart_count = sum(
                ci.quantity for ci in CartItem.query.filter_by(user_id=current_user.id).all()
            )
        artists_nav = Artist.query.order_by(Artist.name).all()
        return dict(
            store_name=app.config["STORE_NAME"],
            cart_count=cart_count,
            nav_artists=artists_nav,
        )

    # --- Error handlers ---
    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/500.html", message="Akses ditolak (403)."), 403

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html", message="Terjadi kesalahan pada server."), 500

    # --- Security headers ---
    @app.after_request
    def set_secure_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    # --- CLI: create/promote an admin user without touching the DB by hand ---
    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    @click.option("--name", default="Admin")
    def create_admin(email, password, name):
        """Create (or promote) an admin user: flask create-admin"""
        user = User.query.filter_by(email=email).first()
        if user:
            user.is_admin = True
            user.set_password(password)
            click.echo(f"Existing user {email} promoted to admin & password updated.")
        else:
            user = User(name=name, email=email, is_admin=True)
            user.set_password(password)
            db.session.add(user)
            click.echo(f"Admin user {email} created.")
        db.session.commit()

    @app.cli.command("init-db")
    def init_db():
        """Create all tables (for local SQLite testing only; on filess.io use database/schema.sql)."""
        db.create_all()
        click.echo("Database tables created.")

    return app


app = create_app()

if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_ENV", "development") != "production"
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=debug_mode)