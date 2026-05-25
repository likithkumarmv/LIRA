"""
Telegram Messages Router
--------------------------
Serves the frontend Telegram Inbound Stream panel with recent messages.
"""

import json
import asyncio
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from config.supabase_client import supabase
from datetime import datetime, timezone

router = APIRouter()


@router.get("/messages")
async def get_telegram_messages(limit: int = 50):
    """Returns recent inbound Telegram messages for the dashboard feed."""
    try:
        res = supabase.table("telegram_messages") \
            .select("*") \
            .order("created_at", desc=True) \
            .limit(limit) \
            .execute()
        return res.data if res.data else []
    except Exception as e:
        # Table may not exist yet — return empty gracefully
        print(f"[Telegram Router] Error fetching messages: {e}")
        return []


async def telegram_stream_generator(request: Request):
    """SSE generator for real-time Telegram message streaming."""
    last_timestamp = datetime.now(timezone.utc).isoformat()
    while True:
        if await request.is_disconnected():
            break
        try:
            res = supabase.table("telegram_messages") \
                .select("*") \
                .gt("created_at", last_timestamp) \
                .order("created_at", desc=False) \
                .execute()

            if res.data:
                for msg in res.data:
                    yield f"data: {json.dumps(msg)}\n\n"
                    last_timestamp = msg.get("created_at", last_timestamp)
        except Exception as e:
            print(f"[Telegram Router] SSE error: {e}")

        await asyncio.sleep(2.0)


@router.get("/messages/stream")
async def stream_telegram_messages(request: Request):
    """SSE endpoint for real-time Telegram inbound stream."""
    return StreamingResponse(telegram_stream_generator(request), media_type="text/event-stream")
