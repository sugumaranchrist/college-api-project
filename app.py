from fastapi import FastAPI

app = FastAPI()

@app.get("/files/books")
def read_root():
    return {"message": "the book to show the mark 🚀"}
from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime

app = FastAPI()

# Message model
class Message(BaseModel):
    user: str
    text: str
    time: datetime = None

# Temporary in-memory storage
chat_db = []

@app.get("/files")
def read_root():
    return {"message": "College API Chat Box is running 🚀"}

# Send a message
@app.post("/chat/send")
def send_message(msg: Message):
    msg.time = datetime.now()
    chat_db.append(msg)
    return {"status": "Message sent", "data": msg}

# Get all messages
@app.get("/chat/messages")
def get_messages():
    return chat_db
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base, Session

app = FastAPI()

DATABASE_URL = "sqlite:///./chat.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Model
class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    user = Column(String, index=True)
    text = Column(String)
    time = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

# Pydantic Model
class Message(BaseModel):
    user: str
    text: str

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"message": "College API Chat Box with DB is running 🚀"}

@app.post("/chat/send")
def send_message(msg: Message, db: Session = Depends(get_db)):
    db_msg = ChatMessage(user=msg.user, text=msg.text)
    db.add(db_msg)
    db.commit()
    db.refresh(db_msg)
    return {"status": "Message saved", "data": db_msg}

@app.get("/chat/messages")
def get_messages(db: Session = Depends(get_db)):
    return db.query(ChatMessage).order_by(ChatMessage.time.desc()).all()
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import HTTPException, status

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# User table
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password = Column(String)
    role = Column(String)  # admin / teacher / student

Base.metadata.create_all(bind=engine)

class UserCreate(BaseModel):
    username: str
    password: str
    role: str

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

@app.post("/register")
def register_user(user: UserCreate, db: Session = Depends(get_db)):

    # 1️⃣ Check if username already exists
    existing = db.query(User).filter(User.username == user.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")

    # 2️⃣ Hash the password
    hashed_password = get_password_hash(user.password)

    # 3️⃣ Create user object
    db_user = User(
        username=user.username,
        password=hashed_password,
        role=user.role
    )

    # 4️⃣ Save to DB
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    # 5️⃣ Return response
    return {
        "message": "User registered successfully",
        "username": db_user.username,
        "role": db_user.role
    }


@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return {"message": "Login successful", "user": user.username, "role": user.role}

from pydantic import BaseModel

from sqlalchemy import func

from pydantic import BaseModel

class AttendanceCreate(BaseModel):
    student_id: int
    date: str
    status: str


@app.post("/attendance")
def mark_attendance(att: AttendanceCreate, db: Session = Depends(get_db)):
    db_att = Attendance(**att.dict())
    db.add(db_att)
    db.commit()
    return {"status": "Attendance marked"}


@app.get("/attendance/percentage/{student_id}")
def get_attendance_percentage(student_id: int, db: Session = Depends(get_db)):
    total = db.query(func.count(Attendance.id)).filter(Attendance.student_id == student_id).scalar()
    present = db.query(func.count(Attendance.id)).filter(
        Attendance.student_id == student_id,
        Attendance.status == "Present"
    ).scalar()

    if total == 0:
        return {"student_id": student_id, "percentage": 0}

    percentage = (present / total) * 100
    return {
        "student_id": student_id,
        "total_days": total,
        "present_days": present,
        "attendance_percentage": round(percentage, 2)
    }

class CollegeInfo(Base):
    __tablename__ = "college_info"
    id = Column(Integer, primary_key=True, index=True)
    question = Column(String, unique=True, index=True)
    answer = Column(String)

Base.metadata.create_all(bind=engine)

class CollegeInfoCreate(BaseModel):
    question: str
    answer: str
@app.post("/college/info")
def add_college_info(info: CollegeInfoCreate, db: Session = Depends(get_db)):
    db_info = CollegeInfo(**info.dict())
    db.add(db_info)
    db.commit()
    return {"status": "College info added"}
@app.get("/college/ask/{question}")
def ask_college(question: str, db: Session = Depends(get_db)):
    info = db.query(CollegeInfo).filter(CollegeInfo.question.ilike(f"%{question}%")).first()
    if not info:
        return {"reply": "Sorry, I don't have information about that yet."}
    return {"reply": info.answer}




