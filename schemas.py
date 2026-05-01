"""
schemas.py — Pydantic v1 compatible models for Dorak API
"""

from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import date, datetime, time


class UserCreate(BaseModel):
    full_name:    str = Field(..., min_length=2, max_length=150)
    national_id:  str = Field(..., min_length=5, max_length=20)
    email:        EmailStr
    phone_number: Optional[str] = None
    password:     str = Field(..., min_length=8)

class UserOut(BaseModel):
    user_id:      int
    full_name:    str
    email:        str
    phone_number: Optional[str]
    is_active:    bool
    created_at:   datetime
    class Config:
        orm_mode = True

class UserLogin(BaseModel):
    email:    EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type:   str

class BranchCreate(BaseModel):
    branch_name:  str = Field(..., min_length=2, max_length=150)
    city:         str
    address_line: str
    phone_number: Optional[str] = None
    opens_at:     Optional[time] = None
    closes_at:    Optional[time] = None

class BranchOut(BaseModel):
    branch_id:    int
    branch_name:  str
    city:         str
    address_line: str
    phone_number: Optional[str]
    opens_at:     Optional[time]
    closes_at:    Optional[time]
    is_active:    bool
    class Config:
        orm_mode = True

class ServiceCreate(BaseModel):
    service_name:               str = Field(..., min_length=2, max_length=150)
    required_documents:         Optional[str] = None
    estimated_duration_minutes: Optional[int] = None

class ServiceOut(BaseModel):
    service_id:                 int
    service_name:               str
    required_documents:         Optional[str]
    estimated_duration_minutes: Optional[int]
    is_active:                  bool
    class Config:
        orm_mode = True

class BranchServiceCreate(BaseModel):
    branch_id:      int
    service_id:     int
    daily_capacity: Optional[int] = None

class BranchServiceOut(BaseModel):
    branch_service_id: int
    branch_id:         int
    service_id:        int
    daily_capacity:    Optional[int]
    is_active:         bool
    class Config:
        orm_mode = True

class TicketCreate(BaseModel):
    branch_service_id: int
    queue_date:        Optional[date]     = None
    scheduled_time:    Optional[datetime] = None
    priority_level:    Optional[int]      = 0
    notes:             Optional[str]      = None

class TicketStatusUpdate(BaseModel):
    status: str
    @validator("status")
    def valid_status(cls, v):
        allowed = {"WAITING", "IN_SERVICE", "COMPLETED", "CANCELLED", "NO_SHOW"}
        if v not in allowed:
            raise ValueError(f"Status must be one of {allowed}")
        return v

class TicketOut(BaseModel):
    ticket_id:         int
    user_id:           int
    branch_service_id: int
    queue_date:        date
    queue_number:      int
    booking_time:      datetime
    scheduled_time:    Optional[datetime]
    status:            str
    priority_level:    int
    notes:             Optional[str]
    class Config:
        orm_mode = True

class NotificationOut(BaseModel):
    notification_id:   int
    ticket_id:         int
    notification_type: str
    channel:           str
    message_content:   str
    is_read:           bool
    sent_at:           datetime
    class Config:
        orm_mode = True

class EmployeeCreate(BaseModel):
    user_id:   int
    branch_id: int
    job_title: str = Field(..., min_length=2, max_length=100)
    hire_date: Optional[date] = None

class EmployeeOut(BaseModel):
    employee_id: int
    user_id:     int
    branch_id:   int
    job_title:   str
    hire_date:   Optional[date]
    is_active:   bool
    class Config:
        orm_mode = True

class DashboardStats(BaseModel):
    total_visitors_today: int
    currently_waiting:    int
    avg_wait_minutes:     int
    no_shows_today:       int

class QueueEntry(BaseModel):
    ticket_id:              int
    queue_number:           int
    position:               int
    estimated_wait_minutes: int
    status:                 str

class QueueStatus(BaseModel):
    now_serving_ticket_id:    Optional[int]
    now_serving_queue_number: Optional[int]
    total_waiting:            int
    queue:                    List[QueueEntry]
