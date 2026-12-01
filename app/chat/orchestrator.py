import json
from openai import OpenAI
from app.config import settings
from app.chat.tools import TOOLS
from app.chat.executor import run_tool, now_local
import traceback
from app.chat.state import HISTORY
import uuid

client= OpenAI(base_url=settings.LLM_BASE_URL, api_key=settings.LLM_API_KEY)


def chat(db, user, message: str)->str:
    request_id=uuid.uuid4().hex
    system=(
        f"You are a scheduling assistant. Current date and time: {now_local():%A, %d %B %Y, %H:%M} (India). "
        "1) To add an event, call create_event immediately. Don't ask for extra details like company or location. "
        "If am/pm isn't given, pick the most plausible waking-hours reading and mention your assumption. "
        "Default the duration to 60 minutes. "
        "2) To move, rename or delete an event you need its id. If you don't have the id from a tool result in "
        "this turn, call list_events for the relevant date first. If several events could match, ask the user "
        "which one. Never guess an id. "
        "3) To move or rename, call update_event. "
        "4) To delete, call delete_event, then ask the user to confirm and stop. Only after the user says yes in "
        "a LATER message, call confirm_action. Never call confirm_action in the same turn as delete_event. "
        "5) If a tool reports a conflict, tell the user. Retry with allow_conflict=true only if the user "
        "explicitly says to book it anyway. "
        "6) Use the conversation history to resolve words like 'it' or 'that one'. "
        "7) Always fill in every required argument. Never call a tool with empty arguments. "
        "8) Never claim something was created, changed or deleted unless a tool result confirms it."
    )
    messages=(
        [{'role':"system",'content':system}]
        +list(HISTORY[user.id])+[{"role":"user","content":message}]
    )

    try:
        for _ in range(6):
            resp=client.chat.completions.create(
                model=settings.LLM_MODEL, messages=messages,tools=TOOLS,
            )
            msg=resp.choices[0].message
            if not msg.tool_calls:
                reply=msg.content or "Sorry, I didnt get a response."
                HISTORY[user.id].append({"role":"user","content":message})
                HISTORY[user.id].append({"role":"assistant","content":reply})
                return reply
            messages.append({
                "role":"assistant",
                "content":msg.content,
                "tool_calls":[
                    {
                        "id":tc.id,
                        "type":"function",
                        "function":{"name":tc.function.name,"arguments":tc.function.arguments}
                    }
                    for tc in msg.tool_calls
                ]
            })
            for tc in msg.tool_calls:
        
                try:
                    args=json.loads(tc.function.arguments)
                    if not isinstance(args, dict):
                        args={}
                    result=run_tool(tc.function.name, args, db, user,request_id)
    
                except json.JSONDecodeError:
                    result= {"status": "error", 'message':"Malformed tool arguments"}
                messages.append({"role":"tool","tool_call_id":tc.id, "content": json.dumps(result)})
        return "Sorry, I got stuck on that one."
    except Exception:
        traceback.print_exc()
        return " The AI service had a problem. Try again in a moment"