from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import CartItem, Product

cart_bp = Blueprint("cart", __name__, url_prefix="/cart")


@cart_bp.route("/")
@login_required
def view_cart():
    items = (
        CartItem.query.filter_by(user_id=current_user.id)
        .join(Product)
        .order_by(CartItem.added_at.desc())
        .all()
    )
    total = sum(item.subtotal for item in items)
    return render_template("cart.html", items=items, total=total)


@cart_bp.route("/add", methods=["POST"])
@login_required
def add_to_cart():
    product_id = request.form.get("product_id", type=int)
    quantity = max(1, request.form.get("quantity", 1, type=int))
    product = Product.query.get_or_404(product_id)

    if not product.in_stock:
        flash("Maaf, produk ini sedang habis stok.", "warning")
        return redirect(request.referrer or url_for("main.catalog"))

    existing = CartItem.query.filter_by(user_id=current_user.id, product_id=product.id).first()
    if existing:
        existing.quantity = min(existing.quantity + quantity, product.stock)
    else:
        existing = CartItem(user_id=current_user.id, product_id=product.id, quantity=min(quantity, product.stock))
        db.session.add(existing)

    db.session.commit()
    flash(f"{product.name} ditambahkan ke keranjang.", "success")
    return redirect(request.referrer or url_for("cart.view_cart"))


@cart_bp.route("/update", methods=["POST"])
@login_required
def update_cart():
    item_id = request.form.get("item_id", type=int)
    quantity = request.form.get("quantity", type=int)
    item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()

    if quantity is None or quantity < 1:
        db.session.delete(item)
        flash("Item dihapus dari keranjang.", "info")
    else:
        item.quantity = min(quantity, item.product.stock)
        flash("Keranjang diperbarui.", "success")

    db.session.commit()
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/remove", methods=["POST"])
@login_required
def remove_from_cart():
    item_id = request.form.get("item_id", type=int)
    item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    flash("Item dihapus dari keranjang.", "info")
    return redirect(url_for("cart.view_cart"))
