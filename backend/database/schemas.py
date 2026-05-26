"""
LIRA Platform Database Schemas & ORM Models
-------------------------------------------
This module defines the PostgreSQL + PostGIS SQL statements, Tortoise-ORM models,
and Pydantic schemas for verification, data integrity, and offline state sync.
"""

from typing import Optional, List, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime
from pydantic import BaseModel, Field
from tortoise.models import Model
from tortoise import fields

# =====================================================================
# 1. SQL DDL STATEMENTS (PostgreSQL + PostGIS)
# =====================================================================
SQL_DDL = """
-- 1. Enable PostGIS extension for spatial queries
CREATE EXTENSION IF NOT EXISTS postgis;

-- 2. Create incidents table with PostGIS geometry coordinates
CREATE TABLE IF NOT EXISTS incidents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL,
    description TEXT,
    severity_score INT CHECK (severity_score >= 1 AND severity_score <= 10),
    status VARCHAR(50) DEFAULT 'active' CHECK (status IN ('active', 'resolved', 'monitoring')),
    nlp_label VARCHAR(50) DEFAULT 'UNVERIFIED' CHECK (nlp_label IN ('VERIFIED', 'SUSPECTED_FAKE', 'UNVERIFIED')),
    coordinates GEOMETRY(Point, 4326),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index for spatial distance queries
CREATE INDEX IF NOT EXISTS idx_incidents_coordinates ON incidents USING GIST(coordinates);

-- 3. Create agent_logs table for AI pipeline audit trail
CREATE TABLE IF NOT EXISTS agent_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_name VARCHAR(50) NOT NULL CHECK (agent_name IN ('Scout', 'Analyst', 'Commander', 'Herald', 'Vox')),
    step_executed VARCHAR(255) NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    metadata_json JSONB,
    incident_id UUID REFERENCES incidents(id) ON DELETE SET NULL
);

-- Index for log lookups by incident
CREATE INDEX IF NOT EXISTS idx_agent_logs_incident ON agent_logs(incident_id);

-- 4. Create tasks table with offline state sync fields
CREATE TABLE IF NOT EXISTS tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id UUID REFERENCES incidents(id) ON DELETE SET NULL,
    volunteer_id UUID, -- References volunteer nodes
    title VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) DEFAULT 'open' CHECK (status IN ('open', 'assigned', 'complete')),
    priority INT DEFAULT 3 CHECK (priority >= 1 AND priority <= 5),
    
    -- Offline state sync attributes
    offline_created BOOLEAN DEFAULT FALSE,
    offline_synced BOOLEAN DEFAULT TRUE,
    last_modified_offline TIMESTAMP WITH TIME ZONE,
    sync_conflict_resolved BOOLEAN DEFAULT TRUE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Index for status filters and volunteer assignment queries
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_volunteer ON tasks(volunteer_id);
"""

# =====================================================================
# 2. TORTOISE-ORM MODEL SCHEMAS
# =====================================================================

class IncidentModel(Model):
    class Meta:
        table = "incidents"

    id = fields.UUIDField(pk=True)
    title = fields.CharField(max_length=255)
    description = fields.TextField(null=True)
    severity_score = fields.IntField(default=5)
    status = fields.CharField(max_length=50, default="active")
    nlp_label = fields.CharField(max_length=50, default="UNVERIFIED")
    
    # Store WKT string e.g. 'POINT(lng lat)' or coordinates
    coordinates = fields.TextField(null=True, description="PostGIS Point Geometry representation")
    
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} (Severity: {self.severity_score})"


class AgentLogModel(Model):
    class Meta:
        table = "agent_logs"

    id = fields.UUIDField(pk=True)
    agent_name = fields.CharField(max_length=50)
    step_executed = fields.CharField(max_length=255)
    timestamp = fields.DatetimeField(auto_now_add=True)
    metadata_json = fields.JSONField(null=True)
    incident = fields.ForeignKeyField("models.IncidentModel", related_name="logs", null=True)

    def __str__(self):
        return f"[{self.agent_name}] - {self.step_executed}"


class TaskModel(Model):
    class Meta:
        table = "tasks"

    id = fields.UUIDField(pk=True)
    incident = fields.ForeignKeyField("models.IncidentModel", related_name="tasks", null=True)
    volunteer_id = fields.UUIDField(null=True)
    title = fields.CharField(max_length=255)
    description = fields.TextField(null=True)
    status = fields.CharField(max_length=50, default="open")
    priority = fields.IntField(default=3)

    # Offline state sync fields
    offline_created = fields.BooleanField(default=False)
    offline_synced = fields.BooleanField(default=True)
    last_modified_offline = fields.DatetimeField(null=True)
    sync_conflict_resolved = fields.BooleanField(default=True)

    created_at = fields.DatetimeField(auto_now_add=True)
    completed_at = fields.DatetimeField(null=True)

    def __str__(self):
        return f"Task: {self.title} ({self.status})"


# =====================================================================
# 3. PYDANTIC VALIDATION MODELS
# =====================================================================

class PydanticBase(BaseModel):
    class Config:
        orm_mode = True
        arbitrary_types_allowed = True

class IncidentBase(PydanticBase):
    title: str = Field(..., max_length=255, description="Incident title description")
    description: Optional[str] = None
    severity_score: int = Field(5, ge=1, le=10, description="Severity score from 1 to 10")
    status: str = Field("active", description="Current status of the incident")
    nlp_label: str = Field("UNVERIFIED", description="VERIFIED/SUSPECTED_FAKE/UNVERIFIED classification")
    coordinates: Optional[str] = Field(None, description="WKT string Representation e.g. POINT(lng lat)")

class IncidentCreate(IncidentBase):
    pass

class IncidentResponse(IncidentBase):
    id: UUID
    created_at: datetime
    updated_at: datetime


class AgentLogBase(PydanticBase):
    agent_name: str = Field(..., description="Agent triggering the audit trail")
    step_executed: str = Field(..., description="Action detail executed by the agent")
    metadata_json: Optional[Dict[str, Any]] = None
    incident_id: Optional[UUID] = None

class AgentLogCreate(AgentLogBase):
    pass

class AgentLogResponse(AgentLogBase):
    id: UUID
    timestamp: datetime


class TaskBase(PydanticBase):
    incident_id: Optional[UUID] = None
    volunteer_id: Optional[UUID] = None
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    status: str = "open"
    priority: int = Field(3, ge=1, le=5)
    
    # Offline fields
    offline_created: bool = False
    offline_synced: bool = True
    last_modified_offline: Optional[datetime] = None
    sync_conflict_resolved: bool = True

class TaskCreate(TaskBase):
    pass

class TaskResponse(TaskBase):
    id: UUID
    created_at: datetime
    completed_at: Optional[datetime] = None
