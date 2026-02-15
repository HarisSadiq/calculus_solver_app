from sqlalchemy import Column, Integer, String, TIMESTAMP, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    
    full_name = Column(String, nullable=False) 
    username = Column(String(100),unique=True)
    email = Column(String(200), unique=True)
    password_hash = Column(String)
    reset_token = Column(String, nullable=True)  # stores the unique reset token
    reset_token_expiry = Column(TIMESTAMP, nullable=True, default=None)  # token expiry time
    profile_picture = Column(Text, nullable=True)  # Base64 encoded profile picture
    
    # Relationship to history
    history = relationship("History", back_populates="user", cascade="all, delete-orphan")

class History(Base):
    __tablename__ = "history"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    latex = Column(Text, nullable=True)  # Original LaTeX from OCR
    cleaned_question = Column(Text, nullable=True)  # Cleaned question
    question_type = Column(String(50), nullable=True)  # integral, derivative, limit
    solution = Column(Text, nullable=True)  # Final solution
    steps = Column(Text, nullable=True)  # Step-by-step solution
    steps_list = Column(Text, nullable=True)  # JSON string of steps list
    created_at = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    # Relationship to user
    user = relationship("User", back_populates="history")