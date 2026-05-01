"""
models.py — SQLAlchemy ORM models for Dorak
Matches the queue_management_db schema exactly.
"""

from sqlalchemy import (
    Column, BigInteger, String, Boolean, Text, Integer,
    SmallInteger, Date, DateTime, Time, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class User(Base):
    __tablename__ = "users"

    user_id       = Column(BigInteger, primary_key=True, autoincrement=True)
    full_name     = Column(String(150), nullable=False)
    national_id   = Column(String(20), nullable=False, unique=True)
    email         = Column(String(255), nullable=False, unique=True)
    phone_number  = Column(String(20), unique=True)
    password_hash = Column(Text, nullable=False)
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, server_default=func.now())
    updated_at    = Column(DateTime, server_default=func.now(), onupdate=func.now())

    tickets  = relationship("QueueTicket", back_populates="user")
    employee = relationship("Employee", back_populates="user", uselist=False)


class Role(Base):
    __tablename__ = "roles"

    role_id     = Column(BigInteger, primary_key=True, autoincrement=True)
    role_name   = Column(String(50), nullable=False, unique=True)
    description = Column(Text)


class Branch(Base):
    __tablename__ = "branches"

    branch_id    = Column(BigInteger, primary_key=True, autoincrement=True)
    branch_name  = Column(String(150), nullable=False, unique=True)
    city         = Column(String(100), nullable=False)
    address_line = Column(String(255), nullable=False)
    phone_number = Column(String(20))
    opens_at     = Column(Time)
    closes_at    = Column(Time)
    is_active    = Column(Boolean, default=True)
    created_at   = Column(DateTime, server_default=func.now())

    branch_services = relationship("BranchService", back_populates="branch")
    employees       = relationship("Employee", back_populates="branch")


class Service(Base):
    __tablename__ = "services"

    service_id                  = Column(BigInteger, primary_key=True, autoincrement=True)
    service_name                = Column(String(150), nullable=False, unique=True)
    required_documents          = Column(Text)
    estimated_duration_minutes  = Column(Integer)
    is_active                   = Column(Boolean, default=True)
    created_at                  = Column(DateTime, server_default=func.now())

    branch_services = relationship("BranchService", back_populates="service")


class BranchService(Base):
    __tablename__ = "branch_services"
    __table_args__ = (UniqueConstraint("branch_id", "service_id"),)

    branch_service_id = Column(BigInteger, primary_key=True, autoincrement=True)
    branch_id         = Column(BigInteger, ForeignKey("branches.branch_id", ondelete="CASCADE"))
    service_id        = Column(BigInteger, ForeignKey("services.service_id", ondelete="CASCADE"))
    daily_capacity    = Column(Integer)
    is_active         = Column(Boolean, default=True)
    created_at        = Column(DateTime, server_default=func.now())

    branch  = relationship("Branch", back_populates="branch_services")
    service = relationship("Service", back_populates="branch_services")
    tickets = relationship("QueueTicket", back_populates="branch_service")


class Employee(Base):
    __tablename__ = "employees"

    employee_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id     = Column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"), unique=True)
    branch_id   = Column(BigInteger, ForeignKey("branches.branch_id", ondelete="RESTRICT"))
    job_title   = Column(String(100), nullable=False)
    hire_date   = Column(Date)
    is_active   = Column(Boolean, default=True)
    created_at  = Column(DateTime, server_default=func.now())

    user   = relationship("User", back_populates="employee")
    branch = relationship("Branch", back_populates="employees")


class QueueTicket(Base):
    __tablename__ = "queue_tickets"
    __table_args__ = (UniqueConstraint("branch_service_id", "queue_date", "queue_number"),)

    ticket_id         = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id           = Column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"))
    branch_service_id = Column(BigInteger, ForeignKey("branch_services.branch_service_id", ondelete="RESTRICT"))
    queue_date        = Column(Date, server_default=func.current_date())
    queue_number      = Column(Integer, nullable=False)
    booking_time      = Column(DateTime, server_default=func.now())
    scheduled_time    = Column(DateTime)
    status            = Column(String(20), default="WAITING")
    priority_level    = Column(SmallInteger, default=0)
    notes             = Column(Text)

    user           = relationship("User", back_populates="tickets")
    branch_service = relationship("BranchService", back_populates="tickets")
    notifications  = relationship("Notification", back_populates="ticket")


class Notification(Base):
    __tablename__ = "notifications"

    notification_id   = Column(BigInteger, primary_key=True, autoincrement=True)
    ticket_id         = Column(BigInteger, ForeignKey("queue_tickets.ticket_id", ondelete="CASCADE"))
    notification_type = Column(String(50), nullable=False)
    channel           = Column(String(20), nullable=False)   # SMS | EMAIL | APP
    message_content   = Column(Text, nullable=False)
    is_read           = Column(Boolean, default=False)
    sent_at           = Column(DateTime, server_default=func.now())

    ticket = relationship("QueueTicket", back_populates="notifications")
