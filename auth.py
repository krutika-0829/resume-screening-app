from fastapi import Header, HTTPException
import os 
from dotenv import load_dotenv
from supabase import create_client



load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_ROLE_KEY")
)

async def get_current_user(authorization: str = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or malformed Authorization header")

    token = authorization.replace("Bearer ", "", 1)

    try:
        response = supabase.auth.get_user(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = response.user
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return user.id