import hashlib

from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField
from wtforms.validators import DataRequired, Length

from extensions import db
from models import CartItem, Order, OrderItem, OrderTracking

checkout_bp = Blueprint("checkout", __name__, url_prefix="/checkout")

SHIPPING_FEE_FLAT = 20000  # flat ongkir placeholder in IDR, adjust as needed


class ShippingForm(FlaskForm):
    shipping_name = StringField("Nama Penerima", validators=[DataRequired(), Length(max=160)])
    shipping_phone = StringField("No. HP", validators=[DataRequired(), Length(max=30)])
    shipping_address = StringField("Alamat Lengkap", validators=[DataRequired(), Length(max=255)])
    shipping_city = StringField("Kota", validators=[DataRequired(), Length(max=100)])
    shipping_postal_code = StringField("Kode Pos", validators=[DataRequired(), Length(max=20)])


def _get_midtrans_snap_client():
    import midtransclient
    return midtransclient.Snap(
        is_production=current_app.config["MIDTRANS_IS_PRODUCTION"],
        server_key=current_app.config["MIDTRANS_SERVER_KEY"],
        client_key=current_app.config["MIDTRANS_CLIENT_KEY"],
    )


def _get_midtrans_core_client():
    import midtransclient
    return midtransclient.CoreApi(
        is_production=current_app.config["MIDTRANS_IS_PRODUCTION"],
        server_key=current_app.config["MIDTRANS_SERVER_KEY"],
        client_key=current_app.config["MIDTRANS_CLIENT_KEY"],
    )


def _apply_transaction_status(order, transaction_status, fraud_status=None, transaction_id=None):
    """
    Shared logic to translate a Midtrans transaction_status into our internal
    order status, used by BOTH the webhook (/checkout/notification) and the
    active status-check endpoint (/checkout/sync-status/<order_number>).

    Returns True if the order status actually changed.
    """
    if transaction_id:
        order.midtrans_transaction_id = transaction_id
    order.midtrans_transaction_status = transaction_status

    new_status = None
    note = None
    if transaction_status == "capture":
        if fraud_status in (None, "accept"):
            new_status = "paid"
            note = "Pembayaran berhasil diverifikasi (capture)."
    elif transaction_status == "settlement":
        new_status = "paid"
        note = "Pembayaran berhasil diterima (settlement)."
    elif transaction_status in ("cancel", "deny", "expire"):
        new_status = "cancelled"
        note = f"Pembayaran dibatalkan/gagal ({transaction_status})."
    elif transaction_status == "pending":
        new_status = "pending_payment"
        note = "Menunggu pembayaran dari pelanggan."

    changed = bool(new_status and new_status != order.status)
    if changed:
        order.status = new_status
        db.session.add(OrderTracking(order_id=order.id, status=new_status, note=note))
    return changed


@checkout_bp.route("", methods=["GET", "POST"])
@login_required
def checkout():
    items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not items:
        flash("Keranjang kamu masih kosong.", "warning")
        return redirect(url_for("main.catalog"))

    for item in items:
        if item.quantity > item.product.stock:
            flash(f"Stok {item.product.name} tidak mencukupi.", "danger")
            return redirect(url_for("cart.view_cart"))

    form = ShippingForm(
        shipping_name=current_user.name,
        shipping_phone=current_user.phone,
        shipping_address=current_user.address,
        shipping_city=current_user.city,
        shipping_postal_code=current_user.postal_code,
    )

    subtotal = sum(item.subtotal for item in items)
    total = subtotal + SHIPPING_FEE_FLAT

    if form.validate_on_submit():
        order = Order(
            user_id=current_user.id,
            status="pending_payment",
            subtotal_amount=subtotal,
            shipping_fee=SHIPPING_FEE_FLAT,
            total_amount=total,
            shipping_name=form.shipping_name.data.strip(),
            shipping_phone=form.shipping_phone.data.strip(),
            shipping_address=form.shipping_address.data.strip(),
            shipping_city=form.shipping_city.data.strip(),
            shipping_postal_code=form.shipping_postal_code.data.strip(),
        )
        db.session.add(order)
        db.session.flush()  # get order.id before commit

        for item in items:
            db.session.add(OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                product_name_snapshot=item.product.name,
                price_snapshot=item.product.price,
                quantity=item.quantity,
            ))
            item.product.stock = max(0, item.product.stock - item.quantity)

        db.session.add(OrderTracking(order_id=order.id, status="pending_payment", note="Pesanan dibuat, menunggu pembayaran."))

        # Clear the cart
        for item in items:
            db.session.delete(item)

        db.session.commit()

        # --- Create Midtrans Snap transaction ---
        try:
            snap = _get_midtrans_snap_client()
            item_details = [
                {
                    "id": str(oi.product_id or oi.id),
                    "price": oi.price_snapshot,
                    "quantity": oi.quantity,
                    "name": oi.product_name_snapshot[:50],
                }
                for oi in order.items
            ]
            item_details.append({
                "id": "shipping",
                "price": SHIPPING_FEE_FLAT,
                "quantity": 1,
                "name": "Biaya Pengiriman",
            })

            param = {
                "transaction_details": {
                    "order_id": order.order_number,
                    "gross_amount": order.total_amount,
                },
                "item_details": item_details,
                "customer_details": {
                    "first_name": order.shipping_name,
                    "phone": order.shipping_phone,
                    "email": current_user.email,
                    "shipping_address": {
                        "first_name": order.shipping_name,
                        "phone": order.shipping_phone,
                        "address": order.shipping_address,
                        "city": order.shipping_city,
                        "postal_code": order.shipping_postal_code,
                        "country_code": "IDN",
                    },
                },
            }
            snap_response = snap.create_transaction(param)
            order.midtrans_snap_token = snap_response.get("token")
            db.session.commit()
        except Exception as exc:  # noqa: BLE001
            current_app.logger.exception("Midtrans snap creation failed: %s", exc)
            flash(
                "Pesanan berhasil dibuat, namun gagal terhubung ke gateway pembayaran. "
                "Silakan coba bayar lagi dari halaman pesanan.",
                "warning",
            )

        return redirect(url_for("checkout.pay", order_number=order.order_number))

    return render_template("checkout.html", form=form, items=items, subtotal=subtotal,
                           shipping_fee=SHIPPING_FEE_FLAT, total=total)


@checkout_bp.route("/pay/<order_number>")
@login_required
def pay(order_number):
    order = Order.query.filter_by(order_number=order_number, user_id=current_user.id).first_or_404()
    return render_template(
        "order_success.html",
        order=order,
        midtrans_client_key=current_app.config["MIDTRANS_CLIENT_KEY"],
        midtrans_is_production=current_app.config["MIDTRANS_IS_PRODUCTION"],
    )


@checkout_bp.route("/retry/<order_number>", methods=["POST"])
@login_required
def retry_payment(order_number):
    order = Order.query.filter_by(order_number=order_number, user_id=current_user.id).first_or_404()
    if order.status != "pending_payment":
        flash("Pesanan ini sudah tidak dapat dibayar ulang.", "info")
        return redirect(url_for("account.order_detail", order_number=order.order_number))
    try:
        snap = _get_midtrans_snap_client()
        param = {
            "transaction_details": {
                "order_id": f"{order.order_number}-{order.id}-retry",
                "gross_amount": order.total_amount,
            },
            "customer_details": {"first_name": order.shipping_name, "email": current_user.email},
        }
        snap_response = snap.create_transaction(param)
        order.midtrans_snap_token = snap_response.get("token")
        db.session.commit()
    except Exception as exc:  # noqa: BLE001
        current_app.logger.exception("Midtrans retry failed: %s", exc)
        flash("Gagal menghubungi gateway pembayaran, coba lagi nanti.", "danger")
    return redirect(url_for("checkout.pay", order_number=order.order_number))


@checkout_bp.route("/notification", methods=["POST"])
def midtrans_notification():
    """
    Server-to-server webhook from Midtrans. Must NOT require CSRF (exempted in app.py)
    and must verify the signature_key before trusting the payload.

    NOTE: Midtrans can only reach this endpoint if it is publicly accessible
    (e.g. your deployed Vercel URL, or a tunnel like ngrok during local dev).
    It will NOT be able to reach http://127.0.0.1:5000 on your own machine —
    use the "Cek Status Pembayaran" button / /checkout/sync-status endpoint
    below as a fallback for local testing.
    """
    payload = request.get_json(silent=True) or {}

    order_id = payload.get("order_id", "")
    status_code = str(payload.get("status_code", ""))
    gross_amount = payload.get("gross_amount", "")
    signature_key = payload.get("signature_key", "")
    transaction_status = payload.get("transaction_status", "")
    fraud_status = payload.get("fraud_status", "")
    transaction_id = payload.get("transaction_id", "")

    server_key = current_app.config["MIDTRANS_SERVER_KEY"]
    expected_signature = hashlib.sha512(
        f"{order_id}{status_code}{gross_amount}{server_key}".encode("utf-8")
    ).hexdigest()

    if not signature_key or signature_key != expected_signature:
        current_app.logger.warning("Midtrans notification with invalid signature for order %s", order_id)
        return jsonify({"message": "invalid signature"}), 403

    # order_number may have a "-retry" suffix appended by retry_payment(); normalize
    base_order_number = order_id.split("-retry")[0]
    order = Order.query.filter_by(order_number=base_order_number).first()
    if not order:
        return jsonify({"message": "order not found"}), 404

    _apply_transaction_status(order, transaction_status, fraud_status, transaction_id)
    db.session.commit()
    return jsonify({"message": "ok"}), 200


@checkout_bp.route("/sync-status/<order_number>", methods=["POST"])
@login_required
def sync_status(order_number):
    """
    Actively asks Midtrans for the current transaction status and updates the
    order accordingly. This is a "pull" fallback that works even when the
    Midtrans webhook can't reach your server (e.g. local dev on localhost).
    Called automatically right after a successful Snap payment, and also
    available as a manual "Cek Status Pembayaran" button on the order page.
    """
    order = Order.query.filter_by(order_number=order_number, user_id=current_user.id).first_or_404()

    if order.status not in ("pending_payment",):
        # Already resolved, nothing to sync.
        return jsonify({"status": order.status, "status_label": order.status_label})

    try:
        core = _get_midtrans_core_client()
        # If this order was paid via a "-retry" transaction, Midtrans stored it
        # under that suffixed order_id, so try both.
        status_response = None
        for candidate_id in (order.order_number, f"{order.order_number}-{order.id}-retry"):
            try:
                status_response = core.transactions.status(candidate_id)
                break
            except Exception:
                continue

        if status_response:
            transaction_status = status_response.get("transaction_status")
            fraud_status = status_response.get("fraud_status")
            transaction_id = status_response.get("transaction_id")
            _apply_transaction_status(order, transaction_status, fraud_status, transaction_id)
            db.session.commit()
        else:
            current_app.logger.info("No Midtrans transaction found yet for order %s", order.order_number)
    except Exception as exc:  # noqa: BLE001
        current_app.logger.exception("Midtrans status sync failed for %s: %s", order.order_number, exc)

    return jsonify({"status": order.status, "status_label": order.status_label})
