from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("admin_auth.admin_login"))
        if not getattr(current_user, "is_admin", False):
            abort(403)
        return view_func(*args, **kwargs)
    return wrapped


def format_rupiah(value):
    try:
        value = int(value)
    except (TypeError, ValueError):
        return value
    return "Rp{:,}".format(value).replace(",", ".")


def log_admin_action(action, target=None):
    """Write an entry to the admin activity log for auditability."""
    from flask import request
    from flask_login import current_user
    from extensions import db
    from models import AdminActivityLog

    try:
        entry = AdminActivityLog(
            admin_id=current_user.id if current_user.is_authenticated else None,
            action=action,
            target=target,
            ip_address=request.headers.get("X-Forwarded-For", request.remote_addr),
        )
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()
