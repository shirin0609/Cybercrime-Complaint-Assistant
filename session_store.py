from typing import Dict
from states import BotState

Session = Dict[str, object]

sessions: Dict[str, Session] = {}

def create_session() -> Session:
    return {
        "state": BotState.START,   # FSM entry point
        "data": {},                # all structured data goes here
        "fields": {},              # extracted fields
        "completed_fields": set(), # tracking completeness
        "status": "in_progress"    # optional, fine to keep
    }


def get_session(user_id: str) -> Session:
    if user_id not in sessions:
        sessions[user_id] = create_session()
    return sessions[user_id]

def save_session(user_id: str, session: Session):
    sessions[user_id] = session

