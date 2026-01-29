from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime

# Base product schema
class ProductResponse(BaseModel):
    id: int
    model: str
    name: str
    category: str
    url: Optional[str] = None
    
    specification: Optional[Dict[str, Any]] = None
    foto: Optional[List[str]] = []
    
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True