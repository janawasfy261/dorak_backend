"""
Dorak Queue Management System — FastAPI Backend
Run with: uvicorn main:app --reload
"""

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, date, timedelta
from typing import Optional, List
import os

from database import Base, engine, get_db
from models import User, Branch, Service, BranchService, Employee, QueueTicket, Notification, Role
from schemas import (
    UserCreate, UserOut, UserLogin, Token,
    BranchCreate, BranchOut,
    ServiceCreate, ServiceOut,
    BranchServiceCreate, BranchServiceOut,
    TicketCreate, TicketOut, TicketStatusUpdate,
    NotificationOut,
    EmployeeCreate, EmployeeOut,
    DashboardStats, QueueStatus
)

# ─── Config ──────────────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "dorak-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8  # 8 hours

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# ─── App ─────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Dorak Queue Management API",
    description="Backend API for Dorak — Egypt's smart queue management system",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)


# ─── Helpers ─────────────────────────────────────────────────────────────────
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    payload = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    payload.update({"exp": expire})
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            raise credentials_exc
    except JWTError:
        raise credentials_exc
    user = db.query(User).filter(User.user_id == user_id, User.is_active == True).first()
    if not user:
        raise credentials_exc
    return user


# ════════════════════════════════════════════════════════════════════════════
#  AUTH
# ════════════════════════════════════════════════════════════════════════════
@app.post("/auth/register", response_model=UserOut, status_code=201, tags=["Auth"])
def register(payload: UserCreate, db: Session = Depends(get_db)):
    """Register a new citizen user."""
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(400, "Email already registered")
    if db.query(User).filter(User.national_id == payload.national_id).first():
        raise HTTPException(400, "National ID already registered")

    user = User(
        full_name=payload.full_name,
        national_id=payload.national_id,
        email=payload.email,
        phone_number=payload.phone_number,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/auth/login", response_model=Token, tags=["Auth"])
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login with email + password. Returns a JWT bearer token."""
    user = db.query(User).filter(User.email == form.username, User.is_active == True).first()
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    token = create_access_token({"sub": str(user.user_id), "email": user.email})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/auth/me", response_model=UserOut, tags=["Auth"])
def me(current_user: User = Depends(get_current_user)):
    """Return logged-in user profile."""
    return current_user


# ════════════════════════════════════════════════════════════════════════════
#  BRANCHES
# ════════════════════════════════════════════════════════════════════════════
@app.get("/branches", response_model=List[BranchOut], tags=["Branches"])
def list_branches(db: Session = Depends(get_db)):
    """List all active branches."""
    return db.query(Branch).filter(Branch.is_active == True).all()


@app.get("/branches/{branch_id}", response_model=BranchOut, tags=["Branches"])
def get_branch(branch_id: int, db: Session = Depends(get_db)):
    branch = db.query(Branch).filter(Branch.branch_id == branch_id).first()
    if not branch:
        raise HTTPException(404, "Branch not found")
    return branch


@app.post("/branches", response_model=BranchOut, status_code=201, tags=["Branches"])
def create_branch(payload: BranchCreate, db: Session = Depends(get_db),
                  _: User = Depends(get_current_user)):
    branch = Branch(**payload.dict())
    db.add(branch)
    db.commit()
    db.refresh(branch)
    return branch


# ════════════════════════════════════════════════════════════════════════════
#  SERVICES
# ════════════════════════════════════════════════════════════════════════════
@app.get("/services", response_model=List[ServiceOut], tags=["Services"])
def list_services(db: Session = Depends(get_db)):
    return db.query(Service).filter(Service.is_active == True).all()


@app.get("/services/{service_id}", response_model=ServiceOut, tags=["Services"])
def get_service(service_id: int, db: Session = Depends(get_db)):
    svc = db.query(Service).filter(Service.service_id == service_id).first()
    if not svc:
        raise HTTPException(404, "Service not found")
    return svc


@app.post("/services", response_model=ServiceOut, status_code=201, tags=["Services"])
def create_service(payload: ServiceCreate, db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    svc = Service(**payload.dict())
    db.add(svc)
    db.commit()
    db.refresh(svc)
    return svc


# ════════════════════════════════════════════════════════════════════════════
#  BRANCH-SERVICES  (which services are offered at which branch)
# ════════════════════════════════════════════════════════════════════════════
@app.get("/branch-services", response_model=List[BranchServiceOut], tags=["Branch Services"])
def list_branch_services(branch_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(BranchService).filter(BranchService.is_active == True)
    if branch_id:
        q = q.filter(BranchService.branch_id == branch_id)
    return q.all()


@app.post("/branch-services", response_model=BranchServiceOut, status_code=201, tags=["Branch Services"])
def add_branch_service(payload: BranchServiceCreate, db: Session = Depends(get_db),
                       _: User = Depends(get_current_user)):
    bs = BranchService(**payload.dict())
    db.add(bs)
    db.commit()
    db.refresh(bs)
    return bs


# ════════════════════════════════════════════════════════════════════════════
#  QUEUE TICKETS  ← core of the app
# ════════════════════════════════════════════════════════════════════════════
def _next_queue_number(db: Session, branch_service_id: int, queue_date: date) -> int:
    """Auto-increment queue number per branch-service per day."""
    last = (
        db.query(QueueTicket)
        .filter(
            QueueTicket.branch_service_id == branch_service_id,
            QueueTicket.queue_date == queue_date,
        )
        .order_by(QueueTicket.queue_number.desc())
        .first()
    )
    return (last.queue_number + 1) if last else 1


@app.post("/tickets", response_model=TicketOut, status_code=201, tags=["Queue Tickets"])
def book_ticket(payload: TicketCreate, db: Session = Depends(get_db),
                current_user: User = Depends(get_current_user)):
    """Book a queue ticket for a branch-service."""
    bs = db.query(BranchService).filter(
        BranchService.branch_service_id == payload.branch_service_id,
        BranchService.is_active == True
    ).first()
    if not bs:
        raise HTTPException(404, "Branch-Service combination not found or inactive")

    q_date = payload.queue_date or date.today()
    q_num = _next_queue_number(db, payload.branch_service_id, q_date)

    ticket = QueueTicket(
        user_id=current_user.user_id,
        branch_service_id=payload.branch_service_id,
        queue_date=q_date,
        queue_number=q_num,
        scheduled_time=payload.scheduled_time,
        priority_level=payload.priority_level or 0,
        notes=payload.notes,
        status="WAITING",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    # Auto-create a confirmation notification
    notif = Notification(
        ticket_id=ticket.ticket_id,
        notification_type="CONFIRMATION",
        channel="APP",
        message_content=f"Your queue number is #{q_num}. Please arrive on time.",
    )
    db.add(notif)
    db.commit()

    return ticket


@app.get("/tickets/my", response_model=List[TicketOut], tags=["Queue Tickets"])
def my_tickets(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get all tickets for the logged-in user."""
    return (
        db.query(QueueTicket)
        .filter(QueueTicket.user_id == current_user.user_id)
        .order_by(QueueTicket.booking_time.desc())
        .all()
    )


@app.get("/tickets/{ticket_id}", response_model=TicketOut, tags=["Queue Tickets"])
def get_ticket(ticket_id: int, db: Session = Depends(get_db),
               current_user: User = Depends(get_current_user)):
    ticket = db.query(QueueTicket).filter(QueueTicket.ticket_id == ticket_id).first()
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    if ticket.user_id != current_user.user_id:
        raise HTTPException(403, "Not your ticket")
    return ticket


@app.patch("/tickets/{ticket_id}/status", response_model=TicketOut, tags=["Queue Tickets"])
def update_ticket_status(ticket_id: int, payload: TicketStatusUpdate,
                         db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """Update ticket status (for employees/admins)."""
    ticket = db.query(QueueTicket).filter(QueueTicket.ticket_id == ticket_id).first()
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    ticket.status = payload.status
    db.commit()
    db.refresh(ticket)
    return ticket


@app.delete("/tickets/{ticket_id}", status_code=204, tags=["Queue Tickets"])
def cancel_ticket(ticket_id: int, db: Session = Depends(get_db),
                  current_user: User = Depends(get_current_user)):
    """Cancel (soft-delete) a ticket."""
    ticket = db.query(QueueTicket).filter(
        QueueTicket.ticket_id == ticket_id,
        QueueTicket.user_id == current_user.user_id,
    ).first()
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    if ticket.status not in ("WAITING",):
        raise HTTPException(400, f"Cannot cancel a ticket with status '{ticket.status}'")
    ticket.status = "CANCELLED"
    db.commit()


# ════════════════════════════════════════════════════════════════════════════
#  LIVE QUEUE STATUS  (used by the "Live Queue Line" page)
# ════════════════════════════════════════════════════════════════════════════
@app.get("/queue/live", response_model=QueueStatus, tags=["Live Queue"])
def live_queue(branch_service_id: int, db: Session = Depends(get_db)):
    """
    Returns today's live queue for a branch-service:
    - ticket currently being served
    - ordered waiting list with position & estimated wait
    """
    today = date.today()
    tickets = (
        db.query(QueueTicket)
        .filter(
            QueueTicket.branch_service_id == branch_service_id,
            QueueTicket.queue_date == today,
            QueueTicket.status.in_(["WAITING", "IN_SERVICE"]),
        )
        .order_by(QueueTicket.priority_level.desc(), QueueTicket.queue_number.asc())
        .all()
    )

    bs = db.query(BranchService).filter(
        BranchService.branch_service_id == branch_service_id
    ).first()
    avg_minutes = bs.service.estimated_duration_minutes if bs and bs.service else 5

    now_serving = next((t for t in tickets if t.status == "IN_SERVICE"), None)
    waiting = [t for t in tickets if t.status == "WAITING"]

    queue_list = []
    for pos, t in enumerate(waiting, start=1):
        queue_list.append({
            "ticket_id": t.ticket_id,
            "queue_number": t.queue_number,
            "position": pos,
            "estimated_wait_minutes": pos * avg_minutes,
            "status": t.status,
        })

    return {
        "now_serving_ticket_id": now_serving.ticket_id if now_serving else None,
        "now_serving_queue_number": now_serving.queue_number if now_serving else None,
        "total_waiting": len(waiting),
        "queue": queue_list,
    }


# ════════════════════════════════════════════════════════════════════════════
#  DASHBOARD STATS  (used by the "Dashboard" page)
# ════════════════════════════════════════════════════════════════════════════
@app.get("/dashboard/stats", response_model=DashboardStats, tags=["Dashboard"])
def dashboard_stats(branch_id: Optional[int] = None, db: Session = Depends(get_db),
                    _: User = Depends(get_current_user)):
    """Aggregated stats for the ops dashboard."""
    today = date.today()

    q = db.query(QueueTicket).filter(QueueTicket.queue_date == today)
    if branch_id:
        q = q.join(BranchService).filter(BranchService.branch_id == branch_id)

    all_today = q.all()
    total_visitors = len(all_today)
    waiting = sum(1 for t in all_today if t.status == "WAITING")
    no_shows = sum(1 for t in all_today if t.status == "NO_SHOW")

    # Avg wait = completed tickets only (simple estimate)
    completed = [t for t in all_today if t.status == "COMPLETED"]
    avg_wait = 14  # placeholder — replace with real timing column if you add one

    return {
        "total_visitors_today": total_visitors,
        "currently_waiting": waiting,
        "avg_wait_minutes": avg_wait,
        "no_shows_today": no_shows,
    }


# ════════════════════════════════════════════════════════════════════════════
#  NOTIFICATIONS
# ════════════════════════════════════════════════════════════════════════════
@app.get("/notifications/my", response_model=List[NotificationOut], tags=["Notifications"])
def my_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get all notifications for the current user's tickets."""
    notifs = (
        db.query(Notification)
        .join(QueueTicket)
        .filter(QueueTicket.user_id == current_user.user_id)
        .order_by(Notification.sent_at.desc())
        .all()
    )
    return notifs


@app.patch("/notifications/{notif_id}/read", tags=["Notifications"])
def mark_read(notif_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    n = db.query(Notification).filter(Notification.notification_id == notif_id).first()
    if not n:
        raise HTTPException(404, "Notification not found")
    n.is_read = True
    db.commit()
    return {"detail": "Marked as read"}


# ════════════════════════════════════════════════════════════════════════════
#  EMPLOYEES
# ════════════════════════════════════════════════════════════════════════════
@app.get("/employees", response_model=List[EmployeeOut], tags=["Employees"])
def list_employees(branch_id: Optional[int] = None, db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    q = db.query(Employee).filter(Employee.is_active == True)
    if branch_id:
        q = q.filter(Employee.branch_id == branch_id)
    return q.all()


@app.post("/employees", response_model=EmployeeOut, status_code=201, tags=["Employees"])
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db),
                    _: User = Depends(get_current_user)):
    emp = Employee(**payload.dict())
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return emp


# ─── Health check ─────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "app": "Dorak Queue Management API", "version": "1.0.0"}
