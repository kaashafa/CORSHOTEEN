from datetime import datetime, timedelta

from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField
from wtforms.validators import DataRequired, Email, Length, EqualTo

from extensions import db, limiter
from models import User, CartItem

auth_bp = Blueprint("auth", __name__)

MAX_FAILED_ATTEMPTS = 5
LOCK_DURATION_MINUTES = 15


class RegisterForm(FlaskForm):
    name = StringField("Nama Lengkap", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=180)])
    password = PasswordField("Kata Sandi", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField(
        "Konfirmasi Kata Sandi", validators=[DataRequired(), EqualTo("password", message="Kata sandi tidak sama.")]
    )


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Kata Sandi", validators=[DataRequired()])


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = RegisterForm()
    if form.validate_on_submit():
        existing = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if existing:
            flash("Email sudah terdaftar. Silakan masuk.", "warning")
            return redirect(url_for("auth.login"))

        user = User(name=form.name.data.strip(), email=form.email.data.lower().strip())
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        flash("Akun berhasil dibuat! Silakan masuk.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        user = User.query.filter_by(email=email).first()

        if user and user.locked_until and user.locked_until > datetime.utcnow():
            flash("Akun sementara dikunci karena terlalu banyak percobaan gagal. Coba lagi nanti.", "danger")
            return render_template("auth/login.html", form=form)

        if user and user.check_password(form.password.data):
            user.failed_login_attempts = 0
            user.locked_until = None
            db.session.commit()
            login_user(user, remember=True)
            session.permanent = True

            # merge guest cart (if any) is not needed since cart requires login,
            # but we keep this hook in case a session-cart feature is added later.
            flash(f"Selamat datang kembali, {user.name}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.home"))
        else:
            if user:
                user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
                if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                    user.locked_until = datetime.utcnow() + timedelta(minutes=LOCK_DURATION_MINUTES)
                    flash("Terlalu banyak percobaan gagal. Akun dikunci sementara 15 menit.", "danger")
                else:
                    flash("Email atau kata sandi salah.", "danger")
                db.session.commit()
            else:
                flash("Email atau kata sandi salah.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Kamu telah keluar.", "info")
    return redirect(url_for("main.home"))
