from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from math import radians, sin, cos, sqrt, atan2
from config.supabase_client import supabase

router = APIRouter()

class UpdateCapacityRequest(BaseModel):
    available: int

# Haversine distance calculator in Python
def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # Earth radius in km
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c

# GET /resources
@router.get("/")
@router.get("/api/resources")
async def get_resources():
    try:
        res = supabase.table("resources").select("*").execute()
        return res.data if res.data else []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# GET /resources/nearest
@router.get("/nearest")
@router.get("/api/resources/nearest")
async def get_nearest_resource(lat: float, lng: float, type: str):
    try:
        res = supabase.table("resources") \
            .select("*") \
            .eq("type", type.lower()) \
            .execute()
        all_resources = res.data if res.data else []
        
        if not all_resources:
            raise HTTPException(status_code=404, detail=f"No resources found of type: {type}")
            
        nearest_resource = None
        min_distance = float("inf")
        
        for r in all_resources:
            r_lat = r.get("lat")
            r_lng = r.get("lng")
            if r_lat is not None and r_lng is not None:
                dist = haversine(lat, lng, r_lat, r_lng)
                if dist < min_distance:
                    min_distance = dist
                    nearest_resource = r
                    
        if not nearest_resource:
            raise HTTPException(status_code=404, detail="Coordinates are empty or unparsable for resources")
            
        result = dict(nearest_resource)
        result["distance_km"] = round(min_distance, 2)
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# PATCH /resources/{id}
@router.patch("/{id}")
@router.patch("/api/resources/{id}")
async def update_resource_capacity(id: str, req: UpdateCapacityRequest):
    try:
        res = supabase.table("resources") \
            .update({"available": req.available}) \
            .eq("id", id) \
            .execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Resource node not found")
        return res.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
