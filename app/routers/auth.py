from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlmodel import Session, select

from app.core.database import get_db
from app.core.security import verify_password, create_access_token
from app.core.config import settings
from app.models.user import User
from app.schemas.auth_schema import Token

router = APIRouter(tags=["Authentication"])

@router.post("/login", response_model=Token)
async def login_universal(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Universal Login Endpoint.
    Handles both 'application/json' and 'application/x-www-form-urlencoded'.
    """
    content_type = request.headers.get("content-type", "")
    username: str = ""
    password: str = ""

    try:
        if "application/json" in content_type:
            payload = await request.json()
            username = payload.get("username")
            password = payload.get("password")

        elif "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
            form = await request.form()
            username = form.get("username")
            password = form.get("password")
        
        else:
            raise HTTPException(status_code=400, detail="Invalid Content-Type")

    except Exception:
        raise HTTPException(status_code=400, detail="Could not parse request body")

    statement = select(User).where(User.username == username)
    user = db.exec(statement).first()

    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(hours=settings.ACCESS_TOKEN_EXPIRE_HOURS)
    access_token = create_access_token(
        subject=user.username, 
        expires_delta=access_token_expires
    )
    
    return Token(access_token=access_token, token_type="bearer")