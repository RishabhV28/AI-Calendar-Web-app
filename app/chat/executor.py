from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import dateparser
from app.schemas.event import EventCreate,EventUpdate
from app.services import event_service
from app.chat.state import PENDING

PENDING_TTL=timedelta(minutes=5)

def now_local() -> datetime:
    return datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None)

def resolve(date_text:str,time_text:str="00:00"):
    return dateparser.parse(
        f"{date_text} {time_text}",
        settings={"RELATIVE_BASE": now_local(),"PREFER_DATES_FROM":"future"},
    )

def missing_fields(args:dict,required:tuple)-> list:
    return [k for k in required if not args.get(k)]

def to_int(value):
    try:
        return int(value)
    except (TypeError,ValueError):
        return None

def describe(e)-> dict:
    return {"id":e.id,"title":e.title,"start":e.start_time.isoformat(),'end':e.end_time.isoformat()}

def run_tool(name:str,args:dict, db, user,request_id:str)-> dict:
    print(f"TOOL CALL: {name} {args}")

    if name=="create_event":
        missing=missing_fields(args,("title","date","time"))
        if missing:
            return{
                "status":"error",
                "message":f"Missing required fields: {','.join(missing)}."
                            "Call create_event again with title, date and time"
            }
        start=resolve(args["date"],args["time"])
        if start is None:
            return {"status":"error","message":f"Couldn't understand the date '{args['date']}'"}
        end=start+timedelta(minutes=args.get("duration_minutes") or 60)

        conflicts=event_service.get_events_in_range(db, user.id, start, end)
        if conflicts and not args.get("allow_conflict"):
            return{"status":"conflict", "conflicts":[
                describe(c) for c in conflicts
                
            ]}

        event=event_service.create_event(
            db, EventCreate(title=args["title"], start_time=start, end_time=end),
            user_id=user.id, created_via="chat",
        )
        return {"status": "created", **describe(event)}

    if name=="list_events":
        if not args.get('date'):
            return {"status":"error","message": "Missing required field:date '{args[date]}'"}
        day=resolve(args["date"])
        if day is None:
            return {"status":"error", "message": f"Couldnt understand the date '{args['date']}'"}
        day_start=day.replace(hour=0, minute=0, second=0, microsecond=0)
        events=event_service.get_events_in_range(db,user.id, day_start, day_start+ timedelta(days=1))
        return {"status": "ok", "events": [
           describe(e) for e in events
        ]}

    if name=="update_event":
        event_id=to_int(args.get("event_id"))
        if event_id is None:
            return {"status":'error','message':'event_id is reqd. Call list_event first to find it'}
        event=event_service.get_event(db,event_id,user.id)
        if not event:
            return {'status':'error','message': f'No event with id{event_id}'}

        duration =event.end_time-event.start_time
        new_start=event.start_time
        if args.get("date") or args.get("time"):
            date_text=args.get('date') or event.start_time.strftime('%Y-%m-%d')
            time_text=args.get("time") or event.start_time.strftime("%H:%M")
            new_start=resolve(date_text, time_text)
            if new_start is None:
                return{ "status":"error","message":"Couldnt understand the new date or time"}
        minutes=to_int(args.get("duration_minutes"))
        new_end=new_start+(timedelta(minutes=minutes) if minutes else duration)

        conflicts=[c for c in event_service.get_events_in_range(db, user.id, new_start, new_end) if c.id!=event.id]
        if conflicts and not args.get("allow_conflict"):
            return {'status':"conflict","conflict":[describe(c)for c in conflicts]}

        updated=event_service.update_event(
            db,event.id, user.id,
            EventUpdate(title=args.get("title") or event.title, start_time=new_start, end_time=new_end),       
        )
        return {'status':'updated',**describe(updated)}

    if name == "delete_event":
        event_id = to_int(args.get("event_id"))
        if event_id is None:
            return {"status": "error", "message": "event_id is required. Call list_events first to find it."}
        event = event_service.get_event(db, event_id, user.id)
        if not event:
            return {"status": "error", "message": f"No event with id {event_id}"}
        PENDING[user.id] = {
            "event_id": event.id,
            "event": describe(event),
            "request_id": request_id,
            "created": now_local(),
        }
        return {
            "status": "needs_confirmation",
            "event": describe(event),
            "message": "NOT deleted yet. Ask the user to confirm, then stop and wait for their reply.",
        }

    if name == "confirm_action":
        pending = PENDING.get(user.id)
        if not pending:
            return {"status": "error", "message": "Nothing is waiting for confirmation."}
        if now_local() - pending["created"] > PENDING_TTL:
            PENDING.pop(user.id, None)
            return {"status": "error", "message": "The confirmation expired. Ask the user again."}
        if pending["request_id"] == request_id:
            return {"status": "error", "message": "The user has not confirmed yet. Ask them and wait for their next message."}
        deleted = event_service.delete_event(db, pending["event_id"], user.id)
        PENDING.pop(user.id, None)
        if not deleted:
            return {"status": "error", "message": "That event no longer exists."}
        return {"status": "deleted", "title": pending["event"]["title"]}

    return {"status": "error", "message": f"Unknown tool {name}"}