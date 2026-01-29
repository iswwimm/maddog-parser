from sqlalchemy import Column, Integer, String, DateTime, JSON, Text
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()

# --- QUEUE ---
class QueueStatus:
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class ScrapeQueue(Base):
    __tablename__ = 'scrape_queue'
    url = Column(String(500), primary_key=True)
    category = Column(String(255))
    status = Column(String(50), default=QueueStatus.PENDING, index=True)
    attempts = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

# --- PRODUCTS (No prices) ---
class Product(Base):
    __tablename__ = 'products'

    id = Column(Integer, primary_key=True, index=True)
    model = Column(String(255), unique=True, index=True)
    name = Column(String(255))
    category = Column(String(255))
    url = Column(String(500))
    
    specification = Column(JSON) 
    foto = Column(JSON)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())