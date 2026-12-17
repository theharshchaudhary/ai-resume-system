from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    file_path = Column(String(255), nullable=False)
    parsed_data = Column(JSON, nullable=True)
    upload_timestamp = Column(DateTime, server_default=func.now())
    user = relationship("User", backref="resumes")

class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    leadership_score = Column(Float, default=0.0)
    problem_solving_score = Column(Float, default=0.0)
    communication_score = Column(Float, default=0.0)
    adaptability_score = Column(Float, default=0.0)
    technical_depth_score = Column(Float, default=0.0)
    composite_score = Column(Float, default=0.0)
    behavioral_summary = Column(Text, nullable=True)
    critique_high = Column(Text, nullable=True)
    critique_medium = Column(Text, nullable=True)
    critique_low = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    resume = relationship("Resume", backref="results")