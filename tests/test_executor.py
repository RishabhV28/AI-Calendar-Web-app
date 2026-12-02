from datetime import timedelta
from app.models.user import User
from app.chat.executor import run_tool, resolve,now_local
from app.services import event_service

NOON={"title":'interview','date':'tomorrow','time':'12:00'}

def make_event(db,user):
    run_tool("create_event",NOON,db,user,'setup')
    return event_service.get_events(db,user.id)[0]

def test_resolve_tomorrow_noon():
    result=resolve("tomorrow","12:00")
    assert result.date()==(now_local()+timedelta(days=1)).date()
    assert (result.hour,result.minute)==(12,0)

def test_create_event(db,user):
    result=run_tool("create_event",NOON,db,user,'r1')
    assert result['status']=="created"
    assert len(event_service.get_events(db,user.id))==1

def test_missing_fields_return_error(db,user):
    result=run_tool("create_event",{},db,user,'r1')
    assert result['status']=='error'
    assert event_service.get_events(db,user.id)==[]

def test_conflict_blocks_double_booking(db,user):
    run_tool('create_event',NOON,db,user,'r1')
    result=run_tool("create_event",NOON,db,user,'r2')
    assert result['status']=='conflict'
    assert len(event_service.get_events(db,user.id))==1

def test_conflict_override_allows_booking(db,user):
    run_tool("create_event",NOON,db,user,"r1")
    result=run_tool('create_event',{**NOON,'allow_conflict':True},db,user,'r2')
    assert result["status"]=="created"
    assert len(event_service.get_events(db,user.id))==2

def test_back_to_back_events_do_not_conflict(db, user):
    run_tool("create_event", NOON, db, user, "r1")
    result = run_tool("create_event", {**NOON, "time": "13:00"}, db, user, "r2")
    assert result["status"] == "created"

def test_update_moves_event(db, user):
    event = make_event(db, user)
    result = run_tool("update_event", {"event_id": event.id, "time": "15:00"}, db, user, "r1")
    assert result["status"] == "updated"
    assert "T15:00" in result["start"]

def test_delete_only_stages(db, user):
    event = make_event(db, user)
    result = run_tool("delete_event", {"event_id": event.id}, db, user, "r1")
    assert result["status"] == "needs_confirmation"
    assert len(event_service.get_events(db, user.id)) == 1

def test_confirm_in_same_request_is_rejected(db, user):
    event = make_event(db, user)
    run_tool("delete_event", {"event_id": event.id}, db, user, "r1")
    result = run_tool("confirm_action", {}, db, user, "r1")  # same request id
    assert result["status"] == "error"
    assert len(event_service.get_events(db, user.id)) == 1

def test_confirm_in_later_request_deletes(db, user):
    event = make_event(db, user)
    run_tool("delete_event", {"event_id": event.id}, db, user, "r1")
    result = run_tool("confirm_action", {}, db, user, "r2")  # a later request
    assert result["status"] == "deleted"
    assert event_service.get_events(db, user.id) == []

def test_confirm_without_pending_action(db, user):
    result = run_tool("confirm_action", {}, db, user, "r1")
    assert result["status"] == "error"

def test_cannot_touch_another_users_event(db, user):
    other = User(google_id="other", email="o@example.com", name="Other")
    db.add(other)
    db.commit()
    db.refresh(other)
    event = make_event(db, user)
    result = run_tool("delete_event", {"event_id": event.id}, db, other, "r1")
    assert result["status"] == "error"
    assert len(event_service.get_events(db, user.id)) == 1