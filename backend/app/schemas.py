"""Pydantic schemas for request/response validation."""

from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional


# === Auth ===

class UserCreate(BaseModel):
    email: str
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    email: str
    created_at: datetime


# === Projects ===

class ProjectCreate(BaseModel):
    title: str


class ProjectOut(BaseModel):
    id: str
    title: str
    document_filename: Optional[str] = None
    has_document: bool = False
    entities_json: Optional[dict] = None
    created_at: datetime


# === Simulations ===

class AudienceConfig(BaseModel):
    age_min: int = 18
    age_max: int = 65
    region: str = "Россия"  # e.g., "Москва", "СНГ", "Global"
    income_level: str = "mixed"  # low, medium, high, mixed
    language: str = "ru"  # ru, en
    custom_context: Optional[str] = None  # e.g., "tech-savvy early adopters"


class SimulationConfig(BaseModel):
    max_agents: int = 30
    max_rounds: int = 10
    silent_ratio: float = 0.3
    agent_temperature: float = 0.8
    audience: Optional[AudienceConfig] = None


class SimulationStart(BaseModel):
    config: Optional[SimulationConfig] = None


class InjectRequest(BaseModel):
    message: str
    additional_rounds: int = 3


class SimulationOut(BaseModel):
    id: str
    project_id: str
    status: str
    config: Optional[dict] = None
    total_rounds: int
    early_stopped: bool
    token_usage: int
    cost_usd: float
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class SimulationStatus(BaseModel):
    id: str
    status: str
    total_rounds: int
    progress_message: str = ""


# === Agents ===

class AgentOut(BaseModel):
    id: str
    name: str
    role: str
    personality: Optional[str] = None
    background: Optional[str] = None
    communication_style: Optional[str] = None
    initial_stance: Optional[str] = None
    is_llm_driven: bool


# === Actions ===

class ActionOut(BaseModel):
    id: str
    agent_id: str
    agent_name: str = ""
    round_num: int
    action_type: str
    content: Optional[str] = None
    target_agent_id: Optional[str] = None
    sentiment: Optional[str] = None


# === Reports ===

class ReportOut(BaseModel):
    id: str
    simulation_id: str
    markdown: str
    risk_score: Optional[float] = None
    sentiment_avg: Optional[float] = None
    virality_score: Optional[float] = None
    controversy_score: Optional[float] = None
    key_findings: Optional[list] = None
    recommendations: Optional[list] = None
    created_at: datetime
