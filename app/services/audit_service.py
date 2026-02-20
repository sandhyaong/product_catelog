from datetime import datetime
from app.db.database import db

async def log_action(user_email, action, entity, entity_id, changes=None):
    await db.audit_logs.insert_one({
        "user_email": user_email,
        "action": action,
        "entity": entity,
        "entity_id": entity_id,
        "changes": changes,
        "timestamp": datetime.utcnow()
    })