from pydantic import BaseModel
from typing import List, Optional, Any

class PlayerSchema(BaseModel):
    name: str
    role: str
    alive: bool
    personality: str

class MessageSchema(BaseModel):
    sender: str
    content: str
    type: str  # SPEECH, THOUGHT, SYSTEM
    role: str = "assistant"

class GameStateSchema(BaseModel):
    day: int
    phase: str
    players: List[PlayerSchema]

class WSMessage(BaseModel):
    type: str
    data: Any
