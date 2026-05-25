from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from config.supabase_client import supabase

router = APIRouter()

class RoleUpdateRequest(BaseModel):
    user_id: str
    role: str

@router.post("")
@router.post("/")
async def update_user_role(req: RoleUpdateRequest):
    if req.role not in ['OPERATOR', 'FIELD_RESPONDER', 'AGENCY_ADMIN']:
        raise HTTPException(status_code=400, detail="Invalid role. Must be OPERATOR, FIELD_RESPONDER, or AGENCY_ADMIN")
    
    try:
        # Save to database
        res = supabase.table("user_roles").insert({
            "user_id": req.user_id,
            "role": req.role
        }).execute()
        
        if not res.data:
            raise HTTPException(status_code=500, detail="Failed to record role change in database")
            
        return {"status": "success", "recorded": res.data[0]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/audit")
async def get_role_audit_logs():
    try:
        res = supabase.table("user_roles") \
            .select("*") \
            .order("created_at", desc=True) \
            .limit(100) \
            .execute()
        return res.data if res.data else []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
