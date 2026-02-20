from fastapi import APIRouter, Depends, HTTPException
from app.db.database import db
from app.schemas.user_schema import UserCreate, UserLogin
from app.core.security import hash_password, verify_password, create_access_token
from app.middleware.auth_middleware import require_roles

router = APIRouter()

@router.post("/register")
async def register(user: UserCreate):
    existing = await db.users.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=400, detail="User already exists")

    hashed = hash_password(user.password)

    await db.users.insert_one({
        "email": user.email,
        "password": hashed,
        "role": user.role,
        "is_active": True
    })

    return {"message": "User created"}

@router.post("/login")
async def login(user: UserLogin):
    db_user = await db.users.find_one({"email": user.email})
    if not db_user:
        raise HTTPException(status_code=400, detail="Invalid credentials")

    if not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=400, detail="Invalid credentials")

    token = create_access_token({"sub": user.email, "role": db_user["role"]})

    return {"access_token": token, "token_type": "bearer"}

@router.get("/test-admin")
async def test_admin(user=Depends(require_roles("admin"))):
    return {"message": "Admin Access Granted"}