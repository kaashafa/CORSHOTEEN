from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField
from wtforms.validators import DataRequired, Length, Optional, EqualTo

from extensions import db
from models import Order

account_bp = Blueprint("account", __name__, url_prefix="/account")


class ProfileForm(FlaskForm):
    name = StringField("Nama Lengkap", validators=[DataRequired(), Length(min=2, max=120)])
    phone = StringField("No. HP", validators=[Optional(), Length(max=30)])
    address = StringField("Alamat", validators=[Optional(), Length(max=255)])
    city = StringField("Kota", validators=[Optional(), Length(max=100)])
    postal_code = StringField("Kode Pos", validators=[Optional(), Length(max=20)])
    new_password = PasswordField("Kata Sandi Baru (opsional)", validators=[Optional(), Length(min=8, max=128)])
    confirm_new_password = PasswordField(
        "Konfirmasi Kata Sandi Baru",
        validators=[Optional(), EqualTo("new_password", message="Kata sandi baru tidak sama.")],
    )


@account_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        current_user.phone = form.phone.data
        current_user.address = form.address.data
        current_user.city = form.city.data
        current_user.postal_code = form.postal_code.data
        if form.new_password.data:
            current_user.set_password(form.new_password.data)
        db.session.commit()
        flash("Profil berhasil diperbarui.", "success")
        return redirect(url_for("account.profile"))
    return render_template("account/profile.html", form=form)


@account_bp.route("/orders")
@login_required
def orders():
    page = request.args.get("page", 1, type=int)
    pagination = (
        Order.query.filter_by(user_id=current_user.id)
        .order_by(Order.created_at.desc())
        .paginate(page=page, per_page=10, error_out=False)
    )
    return render_template("account/orders.html", pagination=pagination, orders=pagination.items)


@account_bp.route("/orders/<order_number>")
@login_required
def order_detail(order_number):
    order = Order.query.filter_by(order_number=order_number, user_id=current_user.id).first_or_404()
    return render_template("account/order_detail.html", order=order)
