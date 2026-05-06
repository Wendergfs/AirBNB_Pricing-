from sqlalchemy.orm import Session

from app.models.domain import NotificationDB, NotificationSeverity, UserDB


def create_notification(
    db: Session,
    *,
    user_id: int,
    title: str,
    message: str,
    severity: NotificationSeverity = NotificationSeverity.info,
    category: str = "general",
    payload: dict | None = None,
) -> NotificationDB:
    notification = NotificationDB(
        user_id=user_id,
        title=title,
        message=message,
        severity=severity,
        category=category,
        payload=payload or {},
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


def list_notifications(db: Session, user: UserDB, limit: int = 6) -> list[NotificationDB]:
    return (
        db.query(NotificationDB)
        .filter(NotificationDB.user_id == user.id)
        .order_by(NotificationDB.created_at.desc())
        .limit(limit)
        .all()
    )


def mark_notification_read(db: Session, user: UserDB, notification_id: int) -> NotificationDB | None:
    notification = (
        db.query(NotificationDB)
        .filter(NotificationDB.user_id == user.id, NotificationDB.id == notification_id)
        .first()
    )
    if notification is None:
        return None
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification


def mark_all_notifications_read(db: Session, user: UserDB) -> int:
    notifications = (
        db.query(NotificationDB)
        .filter(NotificationDB.user_id == user.id, NotificationDB.is_read.is_(False))
        .all()
    )
    for notification in notifications:
        notification.is_read = True
    db.commit()
    return len(notifications)
