from datetime import datetime, timedelta

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField
from wtforms.validators import DataRequired, Email

from extensions import db, limiter
from models import User
from helpers import log_admin_action

admin_auth_bp = Blueprint("admin_auth", __name__)

MAX_FAILED_ATTEMPTS = 5
LOCK_DURATION_MINUTES = 15


class AdminLoginForm(FlaskForm):
    email = StringField("Email Admin", validators=[DataRequired(), Email()])
    password = PasswordField("Kata Sandi", validators=[DataRequired()])


@admin_auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def admin_login():
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for("admin.dashboard"))

    form = AdminLoginForm()
    generic_error = "Kredensial admin tidak valid."

    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        user = User.query.filter_by(email=email).first()

        if user and user.locked_until and user.locked_until > datetime.utcnow():
            flash("Akun terkunci sementara karena percobaan gagal berulang. Coba lagi nanti.", "danger")
            return render_template("admin/login.html", form=form)

        valid = user and user.check_password(form.password.data) and user.is_admin

        if valid:
            user.failed_login_attempts = 0
            user.locked_until = None
            db.session.commit()
            login_user(user)
            log_admin_action("admin_login_success", target=user.email)
            return redirect(url_for("admin.dashboard"))
        else:
            if user:
                user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
                if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                    user.locked_until = datetime.utcnow() + timedelta(minutes=LOCK_DURATION_MINUTES)
                db.session.commit()
            log_admin_action("admin_login_failed", target=email)
            flash(generic_error, "danger")

    return render_template("admin/login.html", form=form)


@admin_auth_bp.route("/logout")
@login_required
def admin_logout():
    log_admin_action("admin_logout", target=current_user.email)
    logout_user()
    flash("Berhasil keluar dari panel admin.", "info")
    return redirect(url_for("admin_auth.admin_login"))
