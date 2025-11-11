from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime


class PredictResponse(BaseModel):
    name: str
    email: str
    placement_percentage: float
    missing_skills: List[str]


class AddRecordRequest(BaseModel):
    name: str
    email: str
    placement_percentage: float
    missing_skills: Optional[List[str]] = []


class StudentOut(BaseModel):
    name: str
    email: str
    placement_percentage: float
    missing_skills: List[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class AdminStats(BaseModel):
    avg_placement_rate: float
    total_students: int
    common_missing_skills: List[str]


