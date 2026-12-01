TOOLS=[
    {
        "type": "function",
        "function":{
            "name": "create_event",
            "description": "Create a calendar event for the user.",
            "parameters":{
                "type": "object",
                "properties":{
                "title": {"type": "string", 'description':"Event title e.g. 'Interview"},
                "date": {'type':'string', "description": "The date exactly as the user said it,e.g. 'tomorrow', 'next friday'"},
                "time": {"type":"string","description":"24-hour HH:MM, e.g. '12:00'"},
                "duration_minutes":{"type":"integer", "description":"Defaults to 60 if user didn't say"},
                'allow_conflict':{ 'type':'boolean','description': 'true only if the user explicitly ssaid to book it despite a conflict '}
            },
            "required":["title","date","time"],

            },
        },
    },
    {
        "type":"function",
        "function":{
            "name": "list_events",
            "description":"List the user's events on a given day,including their ids.",
            "parameters":{
                "type":"object",
                "properties":{
                    "date":{"type":"string","description":"The date as the user said it, e.g. 'today','tomorrow'"},

                },
                "required":["date"],
            },
        },
    },
    {
        'type':'function',
        'function':{
            'name': 'update_event',
            'description':'Move or rename an existing event. Needs the event id from list_events.',
            'parameters':{
                'type':'object',
                'properties': {
                     "event_id": {"type": "integer"},
                    "title": {"type": "string", "description": "New title, only if renaming"},
                    "date": {"type": "string", "description": "New date as the user said it, only if moving"},
                    "time": {"type": "string", "description": "New 24-hour HH:MM, only if moving"},
                    "duration_minutes": {"type": "integer"},
                    "allow_conflict": {"type": "boolean", "description": "true only if the user explicitly said to do it despite a conflict"},
                },
            },
        },
    },
    {
        "type":'function',
        'function':{
            'name': 'delete_event',
            "description":'Stage the deletion of an event. Does NOT delete: the user must confirm in a later message',
            'parameters':{
                'type': "object",
                'properties':{
                    'event_id':{'type':'integer'},
                },
                'required':["event_id"],
            },
        },
    },
    {
        "type": "function",
        'function':{
            'name':'confirm_action',
            'description': 'Run the staged deletion. Only call after the user said yes in a message that came after the confirmation question',
            'parameters':{
                'type': 'object',
                'properties':{},
            },
        },
    },
]