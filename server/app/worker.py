"""Single bounded worker; durable PostgreSQL queue, no Redis/Celery."""
import logging
import signal
import time
from datetime import timedelta
from sqlalchemy import select, delete, or_, and_
from .db import Session, Job, Match, Report, now
from .retention import purge_inactive
from .config import settings
from .services import calculate, store_report, s3, PermanentFailure
from . import summary as summaries

log=logging.getLogger('worker')
stopping=False

def run_once():
    with Session() as db:
        job=db.scalar(select(Job).where(or_(and_(Job.status=='pending',Job.available_at<=now()),and_(Job.status=='processing',Job.lease_until<now()))).order_by(Job.available_at).with_for_update(skip_locked=True).limit(1))
        if not job: return False
        model=Match if job.kind=='match' else Report
        obj=db.get(model,job.target_id) if job.kind!='delete_object' else None
        if job.status=='processing' and job.attempts>=settings.job_max_attempts:
            # Lease expired after the last attempt: the worker died mid-job (e.g. OOM). Stop retrying.
            job.status='failed'; job.failure_code='lease_expired'; job.finished_at=now()
            if obj: obj.status='failed'; obj.failure_code='lease_expired'
            db.commit(); return True
        job.status='processing'; job.attempts+=1; job.lease_until=now()+timedelta(minutes=settings.job_lease_minutes)
        job_id=job.id; kind=job.kind; target_id=job.target_id; payload=job.payload
        if obj: obj.status='processing'
        db.commit()
    result=None; error=None; permanent=False
    try:
        if kind=='match':
            if obj: result=calculate(obj.snapshot)
        elif kind=='report':
            text=None
            with Session() as db:
                match=db.get(Match,obj.match_id) if obj else None
                if obj and match:
                    try: text=summaries.ensure(db,match,obj.locale)
                    except Exception: log.warning('report %s: summary unavailable, using template',target_id)
            if obj and match: result=store_report(obj,match,text)
        elif kind=='delete_object': s3().delete_object(Bucket=settings.s3_bucket,Key=payload['key'])
        else: raise PermanentFailure('unknown_job')
    except PermanentFailure as exc: error=str(exc); permanent=True
    except Exception:
        # Do not log upstream bodies, credentials, or birth data.
        error='temporary_processing_failure'
    with Session() as db:
        job=db.get(Job,job_id)
        obj=db.get(model,target_id) if kind!='delete_object' else None
        if not job or (kind!='delete_object' and not obj):
            if kind=='report' and result:
                db.add(Job(kind='delete_object',target_id=target_id,payload={'key':result[0]})); db.commit()
            return True
        if error:
            failed=permanent or job.attempts>=settings.job_max_attempts
            job.status='failed' if failed else 'pending'; job.failure_code=error
            job.available_at=now()+timedelta(seconds=10*2**job.attempts)
            if failed: job.finished_at=now()
            # Only identifiers and reason codes: never birth data, names, or upstream bodies.
            log.warning('job %s (%s) attempt %s failed: %s%s',job_id,kind,job.attempts,error,' (final)' if failed else '')
            if obj: obj.status='failed' if failed else 'pending'; obj.failure_code=error
        else:
            job.status='done'; job.finished_at=now()
            if obj:
                obj.status='ready'; obj.failure_code=None
                if kind=='match': obj.facts=result
                else: obj.object_key,obj.checksum=result
        db.commit()
    return True

def purge_finished():
    """Delete inactive guests, then old finished job rows."""
    with Session() as db:
        while purge_inactive(db): pass
        db.execute(delete(Job).where(Job.status.in_(('done','failed')),Job.finished_at<now()-timedelta(days=settings.job_retention_days)))
        db.commit()

def reconcile_report_objects():
    """Queue removal of old S3 PDFs with no live report row.

    A one-day grace period protects a PDF uploaded just before its DB commit.
    This is safer than age-based S3 expiry, which would break active reports.
    """
    if not settings.s3_bucket: return 0
    cutoff=now()-timedelta(days=1)
    with Session() as db:
        live=set(db.scalars(select(Report.object_key).where(Report.object_key.is_not(None))))
        queued={j.payload.get('key') for j in db.scalars(select(Job).where(Job.kind=='delete_object',Job.status.in_(('pending','processing'))))}
        count=0
        pages=s3().get_paginator('list_objects_v2').paginate(Bucket=settings.s3_bucket,Prefix='reports/')
        for page in pages:
            for item in page.get('Contents',[]):
                key=item['Key']
                if key.endswith('.pdf') and key not in live and key not in queued and item['LastModified']<cutoff:
                    db.add(Job(kind='delete_object',target_id='orphan',payload={'key':key}))
                    queued.add(key); count+=1
                    if count>=100:
                        db.commit(); return count
        db.commit(); return count

def stop(*_):
    global stopping
    stopping=True

def main():
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(name)s %(message)s')
    signal.signal(signal.SIGTERM,stop); signal.signal(signal.SIGINT,stop)
    last_purge=0.0
    last_reconcile=0.0
    while not stopping:
        if time.monotonic()-last_purge>3600: purge_finished(); last_purge=time.monotonic()
        if time.monotonic()-last_reconcile>86400:
            try: reconcile_report_objects()
            except Exception: log.warning('report object reconciliation failed')
            last_reconcile=time.monotonic()
        if run_once(): continue
        time.sleep(settings.worker_poll_seconds)
if __name__=='__main__': main()
