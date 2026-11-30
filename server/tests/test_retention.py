from datetime import timedelta
from sqlalchemy import select
from app import main, worker
from app.db import User, Person, Match, Comparison, Report, Job, now
from app.retention import purge_inactive
from conftest import token, person
from app.config import settings

def test_refresh_renews_activity_and_expired_guest_is_purged(client, database):
    h = token(client)
    p1 = person(client, h, 'A')
    p2 = person(client, h, 'B')
    p3 = person(client, h, 'C')
    result = client.post('/v1/comparisons', headers=h, json={
        'person1_id': p1['id'], 'person2_ids': [p2['id'], p3['id']],
    }).json()
    with database.factory() as db:
        guest = db.scalar(select(User))
        guest.last_active_at = now() - timedelta(days=119)
        db.commit()
    assert client.post('/v1/guest-sessions/refresh', headers=h).status_code == 200
    with database.factory() as db:
        assert purge_inactive(db) == 0
        guest = db.scalar(select(User))
        guest.last_active_at = now() - timedelta(days=121)
        report = Report(owner_id=guest.id, match_id=result['results'][0]['id'],
                        locale='en', status='ready', object_key='reports/test/report.pdf')
        db.add(report); db.commit()
    with database.factory() as db:
        assert purge_inactive(db) == 1
        assert db.scalars(select(User)).all() == []
        assert db.scalars(select(Person)).all() == []
        assert db.scalars(select(Match)).all() == []
        assert db.scalars(select(Comparison)).all() == []
        assert db.scalars(select(Report)).all() == []
        jobs = db.scalars(select(Job)).all()
        assert len(jobs) == 1 and jobs[0].kind == 'delete_object'
        assert jobs[0].payload['key'] == 'reports/test/report.pdf'
    assert client.get('/v1/people', headers=h).status_code == 401

def test_explicit_delete_queues_report_cleanup(client, database):
    h = token(client)
    p1 = person(client, h, 'A')
    p2 = person(client, h, 'B')
    match = client.post('/v1/matches', headers=h, json={
        'person1_id': p1['id'], 'person2_id': p2['id'],
    }).json()
    with database.factory() as db:
        guest = db.scalar(select(User))
        db.add(Report(owner_id=guest.id, match_id=match['id'], locale='en',
                      status='ready', object_key='reports/test/explicit.pdf'))
        db.commit()
    assert client.delete('/v1/me', headers=h).status_code == 204
    with database.factory() as db:
        assert db.scalars(select(User)).all() == []
        assert [j.payload['key'] for j in db.scalars(select(Job))] == ['reports/test/explicit.pdf']

def test_orphan_reconciliation_preserves_active_and_recent_reports(database, monkeypatch):
    class FakeS3:
        def get_paginator(self, _): return self
        def paginate(self, **_):
            yield {'Contents': [
                {'Key':'reports/old.pdf','LastModified':now()-timedelta(days=2)},
                {'Key':'reports/recent.pdf','LastModified':now()},
                {'Key':'reports/live.pdf','LastModified':now()-timedelta(days=2)},
            ]}
    monkeypatch.setattr(settings, 's3_bucket', 'test-bucket')
    monkeypatch.setattr(worker, 's3', lambda: FakeS3())
    with database.factory() as db:
        guest=User(); db.add(guest); db.flush()
        match=Match(owner_id=guest.id,cache_key='test-key',snapshot={'people':[],'settings':{}})
        db.add(match); db.flush()
        db.add(Report(owner_id=guest.id,match_id=match.id,locale='en',object_key='reports/live.pdf'))
        db.commit()
    assert worker.reconcile_report_objects()==1
    assert worker.reconcile_report_objects()==0
    with database.factory() as db:
        assert [j.payload['key'] for j in db.scalars(select(Job))]==['reports/old.pdf']
