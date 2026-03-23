"""SQLAlchemy ORM models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text,
    JSON, Enum as SAEnum
)
from sqlalchemy.orm import DeclarativeBase, relationship
import enum


class Base(DeclarativeBase):
    pass


class SimulationStatus(str, enum.Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    GENERATING_PERSONAS = "generating_personas"
    SIMULATING = "simulating"
    ANALYZING = "analyzing"
    GENERATING_REPORT = "generating_report"
    COMPLETED = "completed"
    FAILED = "failed"


class ActionType(str, enum.Enum):
    POST = "post"
    REPLY = "reply"
    REPOST = "repost"
    LIKE = "like"
    OBSERVE = "observe"  # rule-based silent agent


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    projects = relationship("Project", back_populates="user", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    document_text = Column(Text, nullable=True)
    document_filename = Column(String, nullable=True)
    entities_json = Column(JSON, nullable=True)  # extracted entities + relations
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="projects")
    simulations = relationship("Simulation", back_populates="project", cascade="all, delete-orphan")


class Simulation(Base):
    __tablename__ = "simulations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    status = Column(String, default=SimulationStatus.PENDING)
    config = Column(JSON, nullable=True)  # SimConfig as JSON
    total_rounds = Column(Integer, default=0)
    early_stopped = Column(Boolean, default=False)
    token_usage = Column(Integer, default=0)
    cost_usd = Column(Float, default=0.0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime(timezone=True), nullable=True)

    project = relationship("Project", back_populates="simulations")
    agents = relationship("Agent", back_populates="simulation", cascade="all, delete-orphan")
    actions = relationship("Action", back_populates="simulation", cascade="all, delete-orphan")
    report = relationship("Report", back_populates="simulation", uselist=False, cascade="all, delete-orphan")


class Agent(Base):
    __tablename__ = "agents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    simulation_id = Column(String, ForeignKey("simulations.id"), nullable=False)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    personality = Column(String, nullable=True)
    background = Column(Text, nullable=True)
    communication_style = Column(String, nullable=True)
    initial_stance = Column(String, nullable=True)
    decision_model = Column(String, nullable=True)
    is_llm_driven = Column(Boolean, default=True)  # False = rule-based "silent"

    simulation = relationship("Simulation", back_populates="agents")
    actions = relationship("Action", back_populates="agent", cascade="all, delete-orphan")


class Action(Base):
    __tablename__ = "actions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    simulation_id = Column(String, ForeignKey("simulations.id"), nullable=False)
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False)
    round_num = Column(Integer, nullable=False)
    action_type = Column(String, nullable=False)  # post/reply/repost/like/observe
    content = Column(Text, nullable=True)
    target_agent_id = Column(String, nullable=True)  # who they're replying to
    sentiment = Column(String, nullable=True)  # positive/negative/neutral
    tokens_used = Column(Integer, default=0)

    simulation = relationship("Simulation", back_populates="actions")
    agent = relationship("Agent", back_populates="actions")


class Report(Base):
    __tablename__ = "reports"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    simulation_id = Column(String, ForeignKey("simulations.id"), nullable=False, unique=True)
    markdown = Column(Text, nullable=False)
    risk_score = Column(Float, nullable=True)
    sentiment_avg = Column(Float, nullable=True)
    virality_score = Column(Float, nullable=True)
    controversy_score = Column(Float, nullable=True)
    key_findings = Column(JSON, nullable=True)
    recommendations = Column(JSON, nullable=True)
    tokens_used = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    simulation = relationship("Simulation", back_populates="report")
