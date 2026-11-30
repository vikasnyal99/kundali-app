"""Delete a guest and all owned data, leaving durable S3 cleanup jobs."""
from datetime import timedelta
from sqlalchemy import delete, select
from .db import User, Person, Match, Comparison, Report, Job, now
from .config import settings

def erase_guest(db, guest):
    reports = list(db.scalars(select(Report).where(Report.owner_id == guest.id)))
    report_ids = [r.id for r in reports]
    match_ids = list(db.scalars(select(Match.id).where(Match.owner_id == guest.id)))
    # Cancel work before removing its target. A report already being rendered is handled
    # by the worker's missing-target branch, which queues deletion of its new object.
    if report_ids:
        db.execute(delete(Job).where(Job.target_id.in_(report_ids), Job.kind == 'report'))
    if match_ids:
        db.execute(delete(Job).where(Job.target_id.in_(match_ids), Job.kind == 'match'))
    for report in reports:
        if report.object_key:
            db.add(Job(kind='delete_object', target_id=report.id, payload={'key': report.object_key}))
    db.execute(delete(Report).where(Report.owner_id == guest.id))
    db.execute(delete(Comparison).where(Comparison.owner_id == guest.id))
    db.execute(delete(Match).where(Match.owner_id == guest.id))
    db.execute(delete(Person).where(Person.owner_id == guest.id))
    db.delete(guest)

def purge_inactive(db, *, limit=100):
    cutoff = now() - timedelta(days=settings.guest_retention_days)
    guests = list(db.scalars(
        select(User).where(User.last_active_at < cutoff)
        .order_by(User.last_active_at).limit(limit).with_for_update(skip_locked=True)
    ))
    for guest in guests:
        erase_guest(db, guest)
    db.commit()
    return len(guests)
