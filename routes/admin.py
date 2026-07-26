from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from models import Order, OrderTracking, Product, Artist, Category, Review, User, ORDER_STATUSES, STATUS_LABELS, AdminActivityLog
from helpers import admin_required, log_admin_action

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard")
@login_required
@admin_required
def dashboard():
    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status="pending_payment").count()
    paid_orders = Order.query.filter(Order.status.in_(["paid", "processing", "shipped", "completed"])).count()
    revenue = (
        db.session.query(func.coalesce(func.sum(Order.total_amount), 0))
        .filter(Order.status.in_(["paid", "processing", "shipped", "completed"]))
        .scalar()
    )
    total_products = Product.query.count()
    total_customers = User.query.filter_by(is_admin=False).count()

    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(8).all()

    top_products = (
        db.session.query(Product, func.count(Review.id).label("rc"))
        .outerjoin(Review)
        .group_by(Product.id)
        .order_by(Product.is_featured.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "admin/dashboard.html",
        total_orders=total_orders,
        pending_orders=pending_orders,
        paid_orders=paid_orders,
        revenue=revenue,
        total_products=total_products,
        total_customers=total_customers,
        recent_orders=recent_orders,
        top_products=[p for p, _ in top_products],
    )


@admin_bp.route("/orders")
@login_required
@admin_required
def orders():
    page = request.args.get("page", 1, type=int)
    status = request.args.get("status", "")
    q = request.args.get("q", "").strip()

    query = Order.query
    if status:
        query = query.filter_by(status=status)
    if q:
        query = query.filter(Order.order_number.ilike(f"%{q}%"))

    pagination = query.order_by(Order.created_at.desc()).paginate(page=page, per_page=15, error_out=False)

    return render_template(
        "admin/orders.html",
        pagination=pagination,
        orders=pagination.items,
        statuses=ORDER_STATUSES,
        status_labels=STATUS_LABELS,
        current_status=status,
        q=q,
    )


@admin_bp.route("/orders/<int:order_id>")
@login_required
@admin_required
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template("admin/order_detail.html", order=order, statuses=ORDER_STATUSES, status_labels=STATUS_LABELS)


@admin_bp.route("/orders/<int:order_id>/update-status", methods=["POST"])
@login_required
@admin_required
def update_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get("status")
    note = request.form.get("note", "").strip()

    if new_status not in ORDER_STATUSES:
        flash("Status tidak valid.", "danger")
        return redirect(url_for("admin.order_detail", order_id=order.id))

    order.status = new_status
    db.session.add(OrderTracking(order_id=order.id, status=new_status, note=note or STATUS_LABELS.get(new_status)))
    db.session.commit()

    log_admin_action("update_order_status", target=f"{order.order_number} -> {new_status}")
    flash(f"Status pesanan {order.order_number} diperbarui menjadi '{STATUS_LABELS.get(new_status)}'.", "success")
    return redirect(url_for("admin.order_detail", order_id=order.id))


@admin_bp.route("/products")
@login_required
@admin_required
def products():
    all_products = Product.query.order_by(Product.created_at.desc()).all()
    artists = Artist.query.all()
    categories = Category.query.all()
    return render_template("admin/products.html", products=all_products, artists=artists, categories=categories)


@admin_bp.route("/products/<int:product_id>/stock", methods=["POST"])
@login_required
@admin_required
def update_stock(product_id):
    product = Product.query.get_or_404(product_id)
    stock = request.form.get("stock", type=int)
    price = request.form.get("price", type=int)
    image_url = request.form.get("image_url", "").strip()
    is_featured = request.form.get("is_featured") == "on"

    if stock is not None:
        product.stock = max(0, stock)
    if price is not None:
        product.price = max(0, price)
    product.image_url = image_url or None
    product.is_featured = is_featured

    db.session.commit()
    log_admin_action("update_product", target=product.sku)
    flash(f"Produk '{product.name}' diperbarui.", "success")
    return redirect(url_for("admin.products"))


@admin_bp.route("/activity-log")
@login_required
@admin_required
def activity_log():
    page = request.args.get("page", 1, type=int)
    pagination = AdminActivityLog.query.order_by(AdminActivityLog.created_at.desc()).paginate(
        page=page, per_page=25, error_out=False
    )
    return render_template("admin/activity_log.html", pagination=pagination, logs=pagination.items)
