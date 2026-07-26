from flask import Blueprint, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import Product, Review

reviews_bp = Blueprint("reviews", __name__)


@reviews_bp.route("/product/<slug>/review", methods=["POST"])
@login_required
def add_review(slug):
    product = Product.query.filter_by(slug=slug).first_or_404()
    rating = request.form.get("rating", type=int)
    comment = request.form.get("comment", "").strip()

    if not rating or rating < 1 or rating > 5:
        flash("Rating harus antara 1 sampai 5.", "warning")
        return redirect(url_for("main.product_detail", slug=slug))

    existing = Review.query.filter_by(product_id=product.id, user_id=current_user.id).first()
    if existing:
        existing.rating = rating
        existing.comment = comment
        flash("Ulasan kamu berhasil diperbarui.", "success")
    else:
        db.session.add(Review(product_id=product.id, user_id=current_user.id, rating=rating, comment=comment))
        flash("Terima kasih atas ulasanmu!", "success")

    db.session.commit()
    return redirect(url_for("main.product_detail", slug=slug))
