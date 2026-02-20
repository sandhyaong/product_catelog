from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict

class AuditLog(BaseModel):
    user_email: str
    action: str
    entity: str
    entity_id: str
    changes: Optional[Dict]
    timestamp: datetime