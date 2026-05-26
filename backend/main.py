from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import uvicorn
import asyncio
from datetime import datetime, timezone
from typing import List

# Import Supabase singleton client
from config.supabase_client import supabase

# Import routers from the router modules
from routers.agents import router as agents_router
from routers.incidents import router as incidents_router
from routers.resources import router as resources_router
from routers.broadcasts import router as broadcasts_router
from routers.citizen import router as citizen_router
from routers import vox
from routers import validate
from routers.volunteers import router as volunteers_router
from routers.analytics import router as analytics_router
from routers.role import router as role_router
from routers.load_test import router as load_test_router
from routers.crisis import router as crisis_router
from routers.telegram import router as telegram_router
from routers.live_data import router as live_data_router


from agents.scout import run_scout_cycle
from agents.telegram_bot import run_telegram_bot

app = FastAPI(title="Lira Backend API", version="0.1.0")

# Enable CORS for localhost:3000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(agents_router, prefix="/agents", tags=["Agents"])
app.include_router(incidents_router, prefix="/incidents", tags=["Incidents"])
app.include_router(resources_router, prefix="/resources", tags=["Resources"])
app.include_router(broadcasts_router, prefix="/broadcasts", tags=["Broadcasts"])
app.include_router(citizen_router, prefix="/citizen", tags=["Citizen"])
app.include_router(vox.router, tags=["Vox AI Voice Engine"])
app.include_router(validate.router, tags=["Validate"])
app.include_router(analytics_router, prefix="/analytics", tags=["Analytics"])
app.include_router(volunteers_router, prefix="/volunteers", tags=["Volunteers"])
app.include_router(role_router, prefix="/roles", tags=["Roles"])
app.include_router(load_test_router, prefix="/load", tags=["Load Test"])
app.include_router(load_test_router, tags=["Load Test"])
app.include_router(crisis_router, prefix="/crisis", tags=["Crisis Management AI"])
app.include_router(crisis_router, tags=["Crisis Management AI Root"])
app.include_router(telegram_router, prefix="/telegram", tags=["Telegram Gateway"])
app.include_router(live_data_router, prefix="/api/live", tags=["live-data"])

# 6. WebSocket Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        
    async def broadcast(self, message: dict):
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                self.disconnect(connection)

manager = ConnectionManager()

# Background task to poll Supabase agent_logs and broadcast in real-time
async def realtime_logs_listener():
    last_timestamp = datetime.now(timezone.utc).isoformat()
    while True:
        try:
            if manager.active_connections:
                # Fetch new logs
                res = supabase.table("agent_logs") \
                    .select("*") \
                    .gt("timestamp", last_timestamp) \
                    .order("timestamp", desc=False) \
                    .execute()
                
                if res.data:
                    for log in res.data:
                        await manager.broadcast({"type": "new_log", "log": log})
                        last_timestamp = log.get("timestamp")
        except Exception as e:
            print(f"[WebSocket Server] Polling log error: {e}")
        await asyncio.sleep(1.0)

scheduler = AsyncIOScheduler()

@app.on_event("startup")
def startup_event():
    # Start APScheduler: runs scout every 60s
    scheduler.add_job(run_scout_cycle, 'interval', seconds=60)
    scheduler.start()
    print("Started APScheduler: running scout_agent every 60 seconds.")
    
    # Start WebSocket Realtime Polling Loop
    asyncio.create_task(realtime_logs_listener())
    print("Started WebSocket agent_logs Realtime polling listener.")
    
    # Start Telegram Bot Polling Loop
    asyncio.create_task(run_telegram_bot())
    print("Started Telegram Bot long-polling listener.")

@app.on_event("shutdown")
def shutdown_event():
    scheduler.shutdown()
    print("Shutdown APScheduler.")

@app.get("/")
def read_root():
    return {"status": "ok", "message": "Lira Backend API is running"}

# WebSocket endpoint at /ws/live-feed
@app.websocket("/ws/live-feed")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # On connect: send last 20 logs as history
        history_res = supabase.table("agent_logs") \
            .select("*") \
            .order("timestamp", desc=True) \
            .limit(20) \
            .execute()
            
        logs = history_res.data if history_res.data else []
        # Return in chronological order
        await websocket.send_json({"type": "history", "logs": logs[::-1]})
        
        while True:
            # Keep connection alive, listen to incoming pings if any
            data = await websocket.receive_text()
            # Respond to echo/pings
            await websocket.send_json({"type": "pong", "message": f"Echo: {data}"})
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("[WebSocket Server] Client disconnected gracefully.")
    except Exception as e:
        manager.disconnect(websocket)
        print(f"[WebSocket Server] Client disconnected with error: {e}")
