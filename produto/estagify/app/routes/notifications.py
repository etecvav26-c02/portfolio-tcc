"""
app/routes/notifications.py — Notificações internas do usuário
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models import Notification

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.get("/")
@jwt_required()
def list_notifications():
    """Lista notificações do usuário autenticado."""
    user_id = get_jwt_identity()
    only_unread = request.args.get("unread", "false").lower() == "true"
    page = int(request.args.get("page", 1))

    query = Notification.query.filter_by(user_id=user_id)
    if only_unread:
        query = query.filter_by(is_read=False)

    pagination = query.order_by(Notification.created_at.desc()).paginate(
        page=page, per_page=30, error_out=False)

    unread_count = Notification.query.filter_by(
        user_id=user_id, is_read=False).count()

    return jsonify({
        "notifications": [n.to_dict() for n in pagination.items],
        "total": pagination.total,
        "unread_count": unread_count,
    }), 200


@notifications_bp.post("/<string:notif_id>/read")
@jwt_required()
def mark_read(notif_id):
    """Marca uma notificação como lida."""
    user_id = get_jwt_identity()
    notif = Notification.query.filter_by(id=notif_id, user_id=user_id).first_or_404()
    notif.is_read = True
    db.session.commit()
    return jsonify({"message": "Marcado como lido."}), 200


@notifications_bp.post("/read-all")
@jwt_required()
def mark_all_read():
    """Marca todas as notificações como lidas."""
    user_id = get_jwt_identity()
    Notification.query.filter_by(user_id=user_id, is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify({"message": "Todas marcadas como lidas."}), 200
