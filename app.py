cat > app.py << 'EOF'

from fastapi import FastAPI, Depends, HTTPException, status, Form, Request, UploadFile, File, Body, Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, text, ForeignKey, inspect, func, cast, or_, and_
from sqlalchemy.orm import sessionmaker, Session, declarative_base, relationship
from datetime import datetime, timedelta, timezone
from typing import Optional, Literal
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jose import JWTError, jwt
import os
import logging
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
import re
import bcrypt
from urllib.parse import quote_plus
import random
from pydantic import validator
import shutil
from pathlib import Path
import time
from fastapi.staticfiles import StaticFiles
import openai
import psycopg2
import sys
import traceback
import asyncio
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import xml.etree.ElementTree as ET
from xml.dom import minidom
import json
import firebase_admin
from firebase_admin import credentials, messaging
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import text
import uuid
import stripe

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/home/aitechnotech/michelanglo/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# OpenAI Configuration
openai.api_key = os.getenv("OPENAI_API_KEY", "ENTER YOUR API KEY")

# Create FastAPI app with root path
app = FastAPI(
    title="Michelanglo Auth API",
    description="Authentication API for Michelanglo",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    root_path="/michelanglo"
)

# Remove all file size limits
app.max_request_size = 0  # Unlimited size

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"Received request: {request.method} {request.url.path}")
    try:
        response = await call_next(request)
        logger.info(f"Response status: {response.status_code}")
        return response
    except Exception as e:
        logger.error(f"Error processing request: {str(e)}")
        logger.error(traceback.format_exc())
        raise

@app.get("/", tags=["All Section"])
async def root():
    return {"status": 1, "message": "Welcome to Michelanglo Auth API"}

# Health check endpoint
@app.get("/health", tags=["All Section"])
async def health_check():
    return {"status": 1, "status": "healthy"}

# Database configuration
try:
    logger.info("Attempting to connect to database...")
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "michelanglodatabase")
    db_user = os.getenv("DB_USER", "aitechnotech")
    db_password = os.getenv("DB_PASSWORD", "TECH@#aitechnotech2020")
    
    encoded_password = quote_plus(db_password)
    DATABASE_URL = f"postgresql://{db_user}:{encoded_password}@{db_host}:{db_port}/{db_name}"
    logger.info(f"Database URL: {DATABASE_URL}")

    # Create engine with connection pooling and timeout settings
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_timeout=30,
        pool_recycle=1800,
        echo=True
    )
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base = declarative_base()

    # Test database connection with retry logic
    max_retries = 5
    retry_count = 0
    retry_delay = 5  # seconds

    while retry_count < max_retries:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                logger.info("Successfully connected to the database")
                break
        except Exception as e:
            retry_count += 1
            if retry_count == max_retries:
                logger.error(f"Failed to connect to database after {max_retries} attempts: {str(e)}")
                logger.error(traceback.format_exc())
                raise
            logger.warning(f"Database connection attempt {retry_count} failed, retrying in {retry_delay} seconds...")
            time.sleep(retry_delay)
            retry_delay *= 2  # Exponential backoff

except Exception as e:
    logger.error(f"Database connection error: {str(e)}")
    logger.error(traceback.format_exc())
    raise

# JWT configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "michelanglo_auth_secret_key_2024")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# Password hashing configuration
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

# Database models
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True)
    mobile = Column(String(20), unique=True, index=True, nullable=True)
    password = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    otp = Column(String(6), nullable=True)
    otp_expiration = Column(DateTime, nullable=True)
    country_code = Column(String(10), nullable=True)
    fcm_token = Column(String(255), nullable=True)  # New field for Firebase Cloud Messaging token
    audio_files = relationship("AudioFile", back_populates="user", cascade="all, delete-orphan")
    drafts = relationship("Draft", back_populates="user", cascade="all, delete-orphan")
    finished_stories = relationship("FinishedStory", back_populates="user", cascade="all, delete-orphan")
    profile_photo = Column(String(255), nullable=True)
    scene_creations = relationship("SceneCreation", back_populates="user", cascade="all, delete-orphan")
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")
    support_requests = relationship("SupportRequest", back_populates="user", cascade="all, delete-orphan")

class AudioFile(Base):
    __tablename__ = "audio_files"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    user = relationship("User", back_populates="audio_files")
    transcription = relationship("AudioTranscription", back_populates="audio_file", uselist=False)
    audio_id = Column(String(255), nullable=False)
    finished_stories = relationship("FinishedStory", back_populates="audio_file")  # Removed cascade="all, delete-orphan"
    is_combined = Column(Boolean, default=False)  # New field to identify combined audio files
    expires_at = Column(DateTime, nullable=True)  # New field for expiration time
    scene_creations = relationship("SceneCreation", back_populates="audio_file", cascade="all, delete-orphan")
    original_audio_ids = Column(String(255), nullable=True)  # Store original audio IDs for combined files
    new_title = Column(String(255), nullable=True)  # New field for generated title

class AudioTranscription(Base):
    __tablename__ = "audio_transcriptions"

    id = Column(Integer, primary_key=True, index=True)
    audio_file_id = Column(Integer, ForeignKey("audio_files.id", ondelete="CASCADE"), unique=True)
    transcription = Column(String, nullable=True)
    screenplay = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    audio_file = relationship("AudioFile", back_populates="transcription")

class Draft(Base):
    __tablename__ = "drafts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    title = Column(String(255), nullable=False)
    subtitle = Column(String(255), nullable=True)
    content = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user = relationship("User", back_populates="drafts")

class FinishedStory(Base):
    __tablename__ = "finished_stories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    audio_id = Column(Integer, ForeignKey("audio_files.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    subtitle = Column(String(255), nullable=True)
    transcription = Column(String, nullable=False)
    screenplay = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    user = relationship("User", back_populates="finished_stories")
    audio_file = relationship("AudioFile", back_populates="finished_stories")

# SupportRequest model for storing support messages
class SupportRequest(Base):
    __tablename__ = "support_requests"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False)
    details = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=text('CURRENT_TIMESTAMP'))
    status = Column(String(20), server_default=text("'pending'"))
    user = relationship("User", back_populates="support_requests")

class SceneCreation(Base):
    __tablename__ = "scene_creations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    audio_id = Column(Integer, ForeignKey("audio_files.id", ondelete="CASCADE"))
    title = Column(String(255), nullable=False)
    ai_generated_title = Column(String(255), nullable=False)  # Store AI-generated title
    transcription = Column(String, nullable=False)
    screenplay = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    user = relationship("User", back_populates="scene_creations")
    audio_file = relationship("AudioFile", back_populates="scene_creations")

class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    plan_type = Column(String(50), nullable=False)  # "monthly" or "yearly"
    price = Column(Integer, nullable=False)  # 10 for monthly, 100 for yearly
    status = Column(String(20), nullable=False, default="active")  # active or inactive
    features = Column(String, nullable=False)  # JSON string of features
    start_date = Column(DateTime(timezone=True), default=datetime.utcnow)
    end_date = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    user = relationship("User", back_populates="subscriptions")

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    title = Column(String(255), nullable=False)
    body = Column(String, nullable=False)
    sent_at = Column(DateTime(timezone=True), server_default=text('CURRENT_TIMESTAMP'))
    status = Column(String(20), default="sent")  # pending, sent, failed
    user = relationship("User", backref="notifications")

# Initialize database
def init_db():
    try:
        logger.info("Initializing database...")
        # Create all tables if they don't exist
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        logger.error(traceback.format_exc())
        raise

# Initialize database
try:
    init_db()
except Exception as e:
    logger.error(f"Failed to initialize database: {str(e)}")
    logger.error(traceback.format_exc())
    raise

# Database dependency with error handling and connection pooling
def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {str(e)}")
        logger.error(traceback.format_exc())
        db.rollback()
        raise
    finally:
        db.close()

# Helper functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def mask_email(email: str) -> str:
    local, domain = email.split("@")
    return f"{local[:3]}{'*'*(len(local)-3)}@{domain}"

def mask_phone(phone: str) -> str:
    return f"{'*'*6}{phone[-4:]}"

class UserCreate(BaseModel):
    user_name: str
    email: EmailStr
    password: str

    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

    @validator('user_name')
    def username_validator(cls, v):
        if len(v) < 3:
            raise ValueError('Username must be at least 3 characters long')
        if not v.strip():
            raise ValueError('Username cannot be empty')
        return v.strip()

# In-memory store for pending registrations (for demo; use Redis or DB for production)
pending_registrations = {}

@app.post("/Register", tags=["User Section"])
async def register_user(
    user_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)):
    try:
        logger.info(f"Registration attempt for email: {email}")
        # Validate input data
        user_data = UserCreate(user_name=user_name, email=email, password=password)
        # Check if email already exists in DB
        db = next(get_db())
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            logger.warning(f"Registration attempt with existing email: {email}")
            return {"status": "0", "message": "User Email Already Exists", "result": {}}
        # Always generate a new OTP and overwrite any pending registration
        otp = str(random.randint(100000, 999999))
        otp_expiration = datetime.utcnow() + timedelta(minutes=10)
        pending_registrations[email] = {
            "user_name": user_name,
            "email": email,
            "password": password,
            "otp": otp,
            "otp_expiration": otp_expiration
        }
        body_html = f'''
          <h2 style="color:#232b44;">Verify Your Email</h2>
          <p style="font-size:1.1em;">Thank you for registering with Michelangelo!</p>
          <p style="font-size:1.1em;">Your OTP is:</p>
          <div style="font-size:2em; font-weight:bold; color:#232b44; margin: 16px 0;">{otp}</div>
          <p style="color:#888;">This OTP will expire in 10 minutes.</p>
        '''
        send_email(
            to_email=email,
            subject="Your Michelangelo Email Verification OTP",
            body=body_html
        )
        logger.info(f"OTP sent to {email} for registration")
        return {
            "status": "1",
            "message": "OTP sent to email. Please verify to complete registration.",
            "result": {"email": email}
        }
    except ValueError as ve:
        logger.error(f"Validation error during registration: {str(ve)}")
        return {"status": "0", "message": str(ve), "result": {}}
    except Exception as e:
        logger.error(f"Error during registration: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Internal server error: {str(e)}", "result": {}}

@app.post("/verify-email-otp", tags=["User Section"])
async def verify_email_otp(
    email: str = Form(...),
    otp: str = Form(...),
    db: Session = Depends(get_db)):
    try:
        # Check pending registration
        reg = pending_registrations.get(email)
        if not reg:
            return {"status": "0", "message": "No pending registration for this email or OTP expired.", "result": {}}
        if reg["otp"] != otp:
            return {"status": "0", "message": "Invalid OTP", "result": {}}
        if reg["otp_expiration"] < datetime.utcnow():
            del pending_registrations[email]
            return {"status": "0", "message": "OTP expired. Please register again.", "result": {}}
        # Check if user already exists (race condition check)
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            del pending_registrations[email]
            return {"status": "0", "message": "User already exists.", "result": {}}
        # Hash password
        hashed_password = hash_password(reg["password"])
        # Create user as active
        db_user = User(
            user_name=reg["user_name"],
            email=reg["email"],
            password=hashed_password,
            is_active=True
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        del pending_registrations[email]
        return {
            "status": "1",
            "message": "Email verified and user registered successfully. You can now login.",
            "result": {
                "id": db_user.id,
                "user_name": db_user.user_name,
                "email": db_user.email,
                "created_at": db_user.created_at.isoformat(),
                "is_active": db_user.is_active
            }
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error verifying email OTP: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error verifying OTP: {str(e)}", "result": {}}

@app.post("/Login", tags=["User Section"])
async def login(
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)):
    try:
        # Find user by email
        user = db.query(User).filter(User.email == email).first()
        if not user:
            return {"status": "0", "message": "Invalid email or password", "results": {}}
        # Verify password
        if not verify_password(password, user.password):
            return {"status": "0", "message": "Invalid email or password", "results": {}}
        # Check if user is active (email verified)
        if not user.is_active:
            return {"status": "0", "message": "Email not verified. Please verify your email.", "results": {}}
        # Create access token
        access_token = create_access_token(
            data={"sub": str(user.id)}
        )
        # Prepare user data
        user_data = {
            "id": user.id,
            "user_name": user.user_name,
            "email": user.email,
            "mobile": user.mobile,
            "is_admin": user.is_admin,
            "profile_photo": user.profile_photo,
            "fcm_token": user.fcm_token,  # Added FCM token to response
            "access_token": access_token,
            "token_type": "bearer"
        }
        return {
            "status": "1",
            "message": "Login successful",
            "results": user_data
        }
    except Exception as e:
        logger.error(f"Error during login: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error during login: {str(e)}", "results": {}}

@app.post("/forgot_password", tags=["User Section"])
async def forgot_password(
    email: str = Form(...),
    db: Session = Depends(get_db)):
    try:
        # Validate email format
        identifier = email.strip()
        if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', identifier):
            return {"status": "0", "message": "Invalid email format", "result": {}}
        # Find user
        user = db.query(User).filter(User.email == identifier).first()
        if not user:
            return {"status": "0", "message": "User not found", "result": {}}
        # Generate and save OTP
        otp = str(random.randint(100000, 999999))
        user.otp = otp
        user.otp_expiration = datetime.utcnow() + timedelta(minutes=10)
        try:
            db.commit()
            logger.info(f"Password reset OTP sent via email to {identifier}")
            # Send OTP to email
            body_html = f'''
              <h2 style="color:#232b44;">Reset Your Password</h2>
              <p style="font-size:1.1em;">We received a request to reset your Michelangelo password.</p>
              <p style="font-size:1.1em;">Your OTP is:</p>
              <div style="font-size:2em; font-weight:bold; color:#232b44; margin: 16px 0;">{otp}</div>
              <p style="color:#888;">This OTP will expire in 10 minutes. If you did not request a password reset, you can ignore this email.</p>
            '''
            send_email(
                to_email=identifier,
                subject="Your Michelangelo Password Reset OTP",
                body=body_html
            )
        except Exception as e:
            db.rollback()
            logger.error(f"Database error while saving reset OTP: {str(e)}")
            logger.error(traceback.format_exc())
            raise
        return {
            "status": "1",
            "message": f"OTP sent to {identifier}",
            "result": {
                "otp": otp
            }
        }
    except Exception as e:
        logger.error(f"Error in forgot_password: {str(e)}")
        logger.error(traceback.format_exc())
        db.rollback()
        return {"status": "0", "message": "Internal server error", "result": {}}

@app.post("/verify-forgot-password-otp", tags=["User Section"])
async def verify_forgot_password_otp(
    email: str = Form(...),
    otp: str = Form(...),
    db: Session = Depends(get_db)):
    try:
        identifier = email.strip()
        if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', identifier):
            return {"status": "0", "message": "Invalid email format", "result": {}}
        user = db.query(User).filter(User.email == identifier).first()
        if not user:
            return {"status": "0", "message": "User not found", "result": {}}
        if not user.otp or not user.otp_expiration or user.otp_expiration < datetime.utcnow():
            return {"status": "0", "message": "OTP expired or not found", "result": {}}
        if user.otp != otp:
            return {"status": "0", "message": "Invalid OTP", "result": {}}
        # Generate reset token
        reset_token = create_access_token(
            data={"sub": user.email, "purpose": "password_reset"},
            expires_delta=timedelta(minutes=15)
        )
        # Clear OTP after successful verification
        user.otp = None
        user.otp_expiration = None
        db.commit()
        return {
            "status": "1",
            "message": "OTP Verified. Use reset token to update password.",
            "result": {
                "id": user.id,
                "email": user.email,
                "reset_token": reset_token
            }
        }
    except Exception as e:
        logger.error(f"Error in verify_forgot_password_otp: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": "Internal server error", "result": {}}

@app.post("/reset-password", tags=["User Section"])
async def reset_password(
    reset_token: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)):
    try:
        # Validate password
        if len(new_password) < 8:
            return {"status": "0", "message": "Password must be at least 8 characters long", "result": {}}
            
        if new_password != confirm_password:
            return {"status": "0", "message": "Passwords do not match", "result": {}}
            
        # Verify reset token
        try:
            payload = jwt.decode(reset_token, SECRET_KEY, algorithms=[ALGORITHM])
            if payload.get("purpose") != "password_reset":
                return {"status": "0", "message": "Invalid reset token", "result": {}}
            email = payload.get("sub")
        except JWTError:
            return {"status": "0", "message": "Invalid or expired reset token", "result": {}}
            
        # Find user
        user = db.query(User).filter(User.email == email).first()
        if not user:
            return {"status": "0", "message": "User not found", "result": {}}
            
        # Update password
        user.password = hash_password(new_password)
        db.commit()
        
        logger.info(f"Password reset successful for user: {email}")
        return {
            "status": "1",
            "message": "Password reset successfully",
            "result": {
                "user_id": user.id,
                "email": user.email
            }
        }
        
    except Exception as e:
        logger.error(f"Error in reset_password: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": "Internal server error", "result": {}}

@app.post("/Delete", tags=["User Section"])
def delete_user(
    user_id: int = Form(...),
    db: Session = Depends(get_db)):
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found"}
        db.delete(user)
        db.commit()
        return {"status": "1", "message": f"User with ID {user_id} Deleted Successfully"}
    except Exception as e:
        logger.error(f"Error deleting user: {str(e)}")
        logger.error(traceback.format_exc())
        db.rollback()
        return {"status": "0", "message": "Internal server error"}

# Set the absolute path for audio uploads
AUDIO_UPLOAD_DIR = Path(os.getenv("AUDIO_UPLOAD_DIR", "/home/aitechnotech/michelanglo/uploads/audio_files"))
AUDIO_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# List of supported audio formats
SUPPORTED_AUDIO_FORMATS = [
    'mp3', 'wav', 'm4a', 'ogg', 'aac', 'flac', 'wma', 'aiff', 'alac', 'opus',
    'm4b', 'm4p', 'mp4', 'webm', '3gp', 'amr', 'au', 'mid', 'midi', 'ra', 'rm',
    'wv', 'ape', 'dts', 'ac3', 'dff', 'dsf', 'mka', 'tak', 'tta', 'wv'
]

def generate_title_from_transcription(text: str) -> str:
    try:
        # Take only the first 1000 characters for title generation
        # This is usually enough to understand the context while keeping it manageable
        text_sample = text[:1000]
        
        prompt = f"""Based on the following text, generate a concise and engaging title (maximum 5-7 words).
        The title should be:
        - Short and memorable
        - Reflect the main theme or key event
        - Be suitable for a story or screenplay
        - Not include any special characters or quotes
        
        Text sample:
        {text_sample}
        
        Generate only the title, nothing else:"""

        response = openai.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a creative title generator. Generate short, engaging, and memorable titles for stories and screenplays."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=30
        )
        
        title = response.choices[0].message.content.strip()
        # Clean up the title
        title = title.strip('"\'')  # Remove quotes
        title = re.sub(r'[^\w\s-]', '', title)  # Remove special characters except spaces and hyphens
        title = re.sub(r'\s+', ' ', title)  # Normalize spaces
        title = title.strip()
        
        # Ensure title is not too long (max 255 chars for database)
        if len(title) > 255:
            title = title[:252] + "..."
            
        # If title is empty or too short, return a default
        if not title or len(title) < 3:
            return "Untitled Story"
            
        return title
    except Exception as e:
        logger.error(f"Error generating title: {str(e)}")
        logger.error(traceback.format_exc())
        return "Untitled Story"

@app.post("/upload-and-transcribe", tags=["Audio Section"])
async def upload_and_transcribe(
    user_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        logger.info(f"Upload and transcribe attempt for user {user_id}")
        
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}
        
        # Create upload directory if it doesn't exist
        AUDIO_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        file_extension = file.filename.split('.')[-1].lower()
        
        # Get the next audio_id
        last_audio = db.query(AudioFile).order_by(AudioFile.audio_id.desc()).first()
        next_audio_id = 1 if not last_audio else int(last_audio.audio_id) + 1
        
        # Generate filename with the new audio_id
        filename = f"audio_{next_audio_id}.{file_extension}"
        file_path = AUDIO_UPLOAD_DIR / filename

        # Save the file
        try:
            with open(file_path, "wb") as buffer:
                while chunk := await file.read(8192):
                    buffer.write(chunk)
            logger.info(f"Audio file saved successfully: {file_path}")
        except Exception as e:
            logger.error(f"Error saving audio file: {str(e)}")
            logger.error(traceback.format_exc())
            if file_path.exists():
                file_path.unlink()
            return {"status": "0", "message": "Error saving file", "results": {}}

        # Create audio file record
        try:
            audio_file = AudioFile(
                user_id=user_id,
                file_name=filename,
                file_path=filename,
                audio_id=str(next_audio_id)
            )
            db.add(audio_file)
            db.commit()
            db.refresh(audio_file)
            logger.info(f"Audio file record created in database for user {user_id}")
        except Exception as e:
            logger.error(f"Database error while saving audio file: {str(e)}")
            logger.error(traceback.format_exc())
            if file_path.exists():
                file_path.unlink()
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

        # Transcribe the audio
        try:
            transcript = transcribe_audio(str(file_path))
            logger.info(f"Successfully transcribed audio file {next_audio_id}")
        except Exception as e:
            logger.error(f"Error transcribing audio: {str(e)}")
            logger.error(traceback.format_exc())
            # Clean up the file and database record
            if file_path.exists():
                file_path.unlink()
            db.delete(audio_file)
            db.commit()
            return {"status": "0", "message": f"Error transcribing audio: {str(e)}", "results": {}}

        # Generate new_title from transcription
        try:
            new_title = generate_title_from_transcription(transcript)
        except Exception as e:
            logger.error(f"Error generating new_title: {str(e)}")
            new_title = "Untitled Story"
        # Update audio_file with new_title
        try:
            audio_file.new_title = new_title
            db.commit()
        except Exception as e:
            logger.error(f"Error saving new_title to audio_file: {str(e)}")
            db.rollback()

        # Create transcription record
        try:
            transcription = AudioTranscription(
                audio_file_id=audio_file.id,
                transcription=transcript,
                screenplay=None
            )
            db.add(transcription)
            db.commit()
            logger.info(f"Transcription record created for audio file {next_audio_id}")
        except Exception as e:
            logger.error(f"Database error while saving transcription: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

        # Return simplified success response
        return {
            "status": "1",
            "message": "Audio uploaded and transcribed successfully",
            "results": {
                "audio_id": str(next_audio_id),
                "new_title": new_title
            }
        }

    except Exception as e:
        logger.error(f"Error in upload_and_transcribe: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error processing request: {str(e)}", "results": {}}

@app.post("/get-audio", tags=["Audio Section"])
async def get_audio(
    user_id: int = Form(...),
    request: Request = None,
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get audio files for the user (both regular and combined)
        audio_files = db.query(AudioFile).filter(
            or_(
                AudioFile.user_id == user_id,  # Get files owned by this user
                and_(
                    AudioFile.is_combined == True,  # Also get combined files
                    AudioFile.expires_at > datetime.utcnow()  # That haven't expired
                )
            )
        ).order_by(AudioFile.created_at.desc()).all()
        
        if not audio_files:
            return {"status": "0", "message": "No audio files found for this user", "results": {}}
            
        valid_files = []
        base_url = str(request.base_url).rstrip('/') + "/uploads/audio_files/"
        for audio_file in audio_files:
            file_path = AUDIO_UPLOAD_DIR / audio_file.file_name if not audio_file.is_combined else None
            # Skip file existence check for combined files
            if audio_file.is_combined or (file_path and file_path.exists()):
                # Get transcription data if it exists
                transcription_data = db.query(AudioTranscription).filter(
                    AudioTranscription.audio_file_id == audio_file.id
                ).first()

                # Get any finished stories associated with this audio
                finished_story = db.query(FinishedStory).filter(
                    FinishedStory.audio_id == audio_file.id,
                    FinishedStory.user_id == user_id
                ).order_by(FinishedStory.created_at.desc()).first()

                # Determine the title
                title = None
                
                # First check finished story
                if finished_story:
                    title = finished_story.title
                # If no title exists, generate one from transcription
                elif transcription_data and transcription_data.transcription:
                    try:
                        title = generate_title_from_transcription(transcription_data.transcription)
                    except Exception as e:
                        logger.error(f"Error generating title: {str(e)}")
                        title = "Untitled Story"

                # Get original file URLs for combined audio
                original_urls = None
                if audio_file.is_combined and audio_file.original_audio_ids:
                    original_audio_ids = audio_file.original_audio_ids.split(",")
                    original_files = []
                    processed_ids = set()  # Keep track of processed IDs to avoid duplicates
                    
                    def get_source_files(audio_id):
                        if audio_id in processed_ids:
                            return
                        processed_ids.add(audio_id)
                        
                        audio = db.query(AudioFile).filter(AudioFile.audio_id == audio_id).first()
                        if audio:
                            if audio.is_combined and audio.original_audio_ids:
                                # Recursively get source files for combined audio
                                for src_id in audio.original_audio_ids.split(","):
                                    get_source_files(src_id)
                            else:
                                original_files.append(audio)
                    
                    # Get all source files recursively
                    for orig_id in original_audio_ids:
                        get_source_files(orig_id)
                    
                    original_urls = [base_url + f.file_name for f in original_files if f.file_name]

                # Create base file data
                file_data = {
                    "user_id": user_id,
                    "audio_id": audio_file.audio_id,
                    "file_name": audio_file.file_name,
                    "file_url": (original_urls if audio_file.is_combined else ([base_url + audio_file.file_name] if audio_file.file_name else [])),
                    "created_at": audio_file.created_at.isoformat(),
                    "file_type": "combined" if audio_file.is_combined else audio_file.file_name.split('.')[-1].lower(),
                    "title": title or "Untitled Story",  # Ensure title is never null
                    "is_combined": audio_file.is_combined,  # Add is_combined flag
                    "expires_at": audio_file.expires_at.isoformat() if audio_file.expires_at else None,  # Add expiration time
                    "new_title": audio_file.new_title  # Add new_title field
                }

                # Add transcription and screenplay data if available
                if transcription_data:
                    file_data.update({
                        "transcription": transcription_data.transcription,
                        "screenplay": transcription_data.screenplay,
                        "transcription_updated_at": transcription_data.updated_at.isoformat()
                    })

                # Only add if file_url is not None and not empty
                if file_data["file_url"]:
                    valid_files.append(file_data)
            else:
                # Only delete non-combined files if they don't exist
                if not audio_file.is_combined:
                    db.delete(audio_file)
                
        if not valid_files:
            db.commit()
            return {"status": "0", "message": "No valid audio files found on server", "results": {}}
            
        db.commit()
        logger.info(f"Retrieved {len(valid_files)} audio files for user {user_id}")
        return {
            "status": "1",
            "message": "Audio files retrieved successfully",
            "results": {
                "user_id": user_id,
                "total_files": len(valid_files),
                "files": valid_files
            }
        }
    except Exception as e:
        logger.error(f"Error retrieving audio files: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error retrieving audio files: {str(e)}", "results": {}}

app.mount(
    "/uploads/audio_files",
    StaticFiles(directory=os.getenv("AUDIO_UPLOAD_DIR", "/home/aitechnotech/michelanglo/uploads/audio_files")),
    name="audio_files"
)

# -------------------- Transcription Utilities --------------------
def get_audio_path_from_db(audio_id: int, db: Session) -> str:
    try:
        audio_file = db.query(AudioFile).filter(AudioFile.id == audio_id).first()
        if not audio_file:
            raise ValueError("Audio ID not found in database.")
        file_path = AUDIO_UPLOAD_DIR / audio_file.file_name
        if not file_path.exists():
            raise ValueError("Audio file not found on server.")
        return str(file_path)
    except Exception as e:
        logger.error(f"Error getting audio path: {str(e)}")
        logger.error(traceback.format_exc())
        raise RuntimeError(f"Database error: {e}")

def transcribe_audio(file_path: str) -> str:
    try:
        # Check file size
        file_size = os.path.getsize(file_path)
        max_size = 1024 * 1024 * 1024  # 1GB in bytes
        
        if file_size > max_size:
            raise ValueError(f"Audio file size ({file_size / (1024*1024*1024):.2f}GB) exceeds maximum allowed size (1GB)")
            
        with open(file_path, "rb") as audio_file:
            audio_file.seek(0)
            try:
                response = openai.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    response_format="text"
                )
                return response
            except Exception as e:
                if "413" in str(e):
                    raise ValueError("Audio file is too large for transcription. Please use a file smaller than 1GB.")
                raise e
    except Exception as e:
        logger.error(f"Error transcribing audio: {str(e)}")
        logger.error(traceback.format_exc())
        raise RuntimeError(f"Transcription failed: {e}")

def convert_to_screenplay(text_input: str) -> str:
    try:
        # Split text into smaller chunks if it's too long
        max_chunk_size = 4000  # Maximum tokens per request
        chunks = [text_input[i:i+max_chunk_size] for i in range(0, len(text_input), max_chunk_size)]
        
        screenplay_parts = []
        for chunk in chunks:
            prompt = f"""You are a professional screenplay formatter. Format the following dialogue into a screenplay format:
            - Character names in UPPERCASE.
            - Dialogue centered under names.
            - Scene directions in sentence case and on their own lines.
            {chunk}
            Screenplay format:
            """
            try:
                response = openai.chat.completions.create(
                    model="gpt-4",
                    messages=[
                        {"role": "system", "content": "You are a screenwriter assistant."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    max_tokens=4096
                )
                screenplay_parts.append(response.choices[0].message.content.strip())
            except Exception as e:
                logger.error(f"Error converting chunk to screenplay: {str(e)}")
                logger.error(traceback.format_exc())
                raise RuntimeError(f"Screenplay conversion failed: {e}")
        
        return "\n\n".join(screenplay_parts)
    except Exception as e:
        logger.error(f"Error converting to screenplay: {str(e)}")
        logger.error(traceback.format_exc())
        return f"Error during formatting: {e}"

# -------------------- Transcription API Route --------------------
# @app.post("/transcribe-screenplay", tags=["All Section"])
# async def process_audio(
#     audio_id: int = Form(...),
#     db: Session = Depends(get_db)
# ):
#     try:
#         # Get audio file info first
#         audio_file = db.query(AudioFile).filter(
#             AudioFile.audio_id == str(audio_id)
#         ).first()
        
#         if not audio_file:
#             return {"status": "0", "message": "Audio file not found", "results": {}}
            
#         # Check file size before processing
#         file_path = AUDIO_UPLOAD_DIR / audio_file.file_name
#         if not file_path.exists():
#             return {"status": "0", "message": "Audio file not found on server", "results": {}}
            
#         file_size = os.path.getsize(file_path)
#         max_size = 1024 * 1024 * 1024  # 1GB in bytes
        
#         if file_size > max_size:
#             return {
#                 "status": "0",
#                 "message": f"Audio file size ({file_size / (1024*1024*1024):.2f}GB) exceeds maximum allowed size (1GB)",
#                 "results": {}
#             }
            
#         # Check if transcription and screenplay already exist
#         transcription_record = db.query(AudioTranscription).filter(
#             AudioTranscription.audio_file_id == audio_file.id
#         ).first()

#         if transcription_record and transcription_record.screenplay:
#             # If screenplay exists, return it
#             logger.info(f"Returning existing screenplay for audio file {audio_id}")
#             return {
#                 "status": "1",
#                 "message": "Existing screenplay retrieved successfully",
#                 "results": {
#                     "audio_id": audio_id,
#                     "transcription": transcription_record.transcription,
#                     "screenplay": transcription_record.screenplay
#                 }
#             }
            
#         # If no screenplay exists, process the audio
#         audio_path = str(file_path)
#         transcript = transcribe_audio(audio_path)
#         screenplay = convert_to_screenplay(transcript)
        
#         # Store the transcription and screenplay in the database
#         if transcription_record:
#             # Update existing record
#             transcription_record.transcription = transcript
#             transcription_record.screenplay = screenplay
#         else:
#             # Create new record
#             transcription_record = AudioTranscription(
#                 audio_file_id=audio_file.id,
#                 transcription=transcript,
#                 screenplay=screenplay
#             )
#             db.add(transcription_record)
        
#         try:
#             db.commit()
#             logger.info(f"Successfully stored transcription and screenplay for audio file {audio_id}")
#         except Exception as e:
#             db.rollback()
#             logger.error(f"Database error while saving transcription and screenplay: {str(e)}")
#             logger.error(traceback.format_exc())
#             return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}
            
#         return {
#             "status": "1",
#             "message": "Audio processed successfully",
#             "results": {
#                 "audio_id": audio_id,
#                 "transcription": transcript,
#                 "screenplay": screenplay
#             }
#         }
            
#     except ValueError as ve:
#         logger.error(f"Validation error: {str(ve)}")
#         return {"status": "0", "message": str(ve), "results": {}}
#     except Exception as e:
#         logger.error(f"Error processing audio: {str(e)}")
#         logger.error(traceback.format_exc())
#         return {"status": "0", "message": f"Error processing audio: {str(e)}", "results": {}}

@app.post("/handle-transcription", tags=["Finish Story Section"])
async def handle_transcription(
    user_id: int = Form(...),
    audio_id: int = Form(...),
    action: Literal["save", "scene", "discard"] = Form(...),
    transcription: str = Form(...),
    screenplay: str = Form(...),
    title: Optional[str] = Form(None),
    scene_id: Optional[int] = Form(None),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get audio file and check if it's a combined audio or user's audio
        try:
            logger.info(f"Looking for audio file with ID: {audio_id} (type: {type(audio_id)})")
            
            # Try to find by audio_id as string or integer, or by direct ID
            audio_file = db.query(AudioFile).filter(
                or_(
                    AudioFile.audio_id == str(audio_id),
                    AudioFile.id == audio_id
                )
            ).first()
            
            if not audio_file:
                logger.error(f"Audio file not found for audio_id: {audio_id}")
                return {"status": "0", "message": "Audio file not found", "results": {}}
            
            # Check if it's a combined audio or user's audio
            if not (audio_file.user_id == user_id or audio_file.is_combined):
                logger.error(f"Unauthorized access to audio file {audio_id} by user {user_id}")
                return {"status": "0", "message": "Audio file not authorized", "results": {}}
                
        except Exception as e:
            logger.error(f"Error finding audio file: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Error finding audio file: {str(e)}", "results": {}}

        # Handle save action
        if action == "save":
            try:
                # First update or create the transcription record
                transcription_record = db.query(AudioTranscription).filter(
                    AudioTranscription.audio_file_id == audio_file.id
                ).first()

                if transcription_record:
                    transcription_record.transcription = transcription
                    transcription_record.screenplay = screenplay
                    transcription_record.updated_at = datetime.now(timezone.utc)
                else:
                    transcription_record = AudioTranscription(
                        audio_file_id=audio_file.id,
                        transcription=transcription,
                        screenplay=screenplay
                    )
                    db.add(transcription_record)

                # Use provided title or fallback
                title_to_use = title.strip() if title and title.strip() else "Untitled Story"
                finished_story = db.query(FinishedStory).filter(
                    FinishedStory.audio_id == audio_file.id,
                    FinishedStory.user_id == user_id
                ).first()
                if finished_story:
                    finished_story.title = title_to_use
                    finished_story.transcription = transcription
                    finished_story.screenplay = screenplay
                    finished_story.updated_at = datetime.now(timezone.utc)
                else:
                    finished_story = FinishedStory(
                        user_id=user_id,
                        audio_id=audio_file.id,
                        title=title_to_use,
                        transcription=transcription,
                        screenplay=screenplay,
                        created_at=datetime.now(timezone.utc),
                        updated_at=datetime.now(timezone.utc)
                    )
                    db.add(finished_story)

                db.commit()
                logger.info(f"Successfully saved transcription and created/updated finished story for audio {audio_id}")

                return {
                    "status": "1",
                    "message": "Transcription saved and story created successfully",
                    "results": {
                        "user_id": user_id,
                        "audio_id": audio_id,
                        "title": title_to_use,
                        "transcription": transcription,
                        "screenplay": screenplay,
                        "finished_story_id": finished_story.id,
                        "created_at": finished_story.created_at.isoformat(),
                        "updated_at": finished_story.updated_at.isoformat(),
                        "new_title": audio_file.new_title  # Add new_title field
                    }
                }

            except Exception as e:
                db.rollback()
                logger.error(f"Database error while saving transcription: {str(e)}")
                logger.error(traceback.format_exc())
                return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

        # Handle scene action
        elif action == "scene":
            try:
                title_to_use = title.strip() if title and title.strip() else "Untitled Story"
                if scene_id:
                    scene = db.query(SceneCreation).filter(
                        SceneCreation.id == scene_id,
                        SceneCreation.user_id == user_id
                    ).first()
                    
                    if not scene:
                        return {"status": "0", "message": "Scene not found or unauthorized", "results": {}}
                        
                    scene.title = title_to_use
                    scene.transcription = transcription
                    scene.screenplay = screenplay
                    scene.updated_at = datetime.now(timezone.utc)
                else:
                    scene = SceneCreation(
                        user_id=user_id,
                        audio_id=audio_file.id,
                        title=title_to_use,
                        ai_generated_title=title_to_use,
                        transcription=transcription,
                        screenplay=screenplay
                    )
                    db.add(scene)

                db.commit()
                logger.info(f"Created/Updated scene creation for audio file {audio_id} by user {user_id}")

                return {
                    "status": "1",
                    "message": "Scene creation saved successfully",
                    "results": {
                        "user_id": user_id,
                        "scene_id": scene.id,
                        "audio_id": audio_id,
                        "title": scene.title,
                        "ai_generated_title": scene.ai_generated_title,
                        "transcription": transcription,
                        "screenplay": screenplay,
                        "created_at": scene.created_at.isoformat(),
                        "updated_at": scene.updated_at.isoformat(),
                        "new_title": audio_file.new_title  # Add new_title field
                    }
                }

            except Exception as e:
                db.rollback()
                logger.error(f"Database error while creating/updating scene: {str(e)}")
                logger.error(traceback.format_exc())
                return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

        # Handle discard action
        elif action == "discard":
            # If scene_id is provided, delete the scene creation and verify ownership
            if scene_id:
                scene = db.query(SceneCreation).filter(
                    SceneCreation.id == scene_id,
                    SceneCreation.user_id == user_id
                ).first()
                if scene:
                    db.delete(scene)
                    db.commit()
                    logger.info(f"Discarded scene creation {scene_id} by user {user_id}")
            
            return {
                "status": "1",
                "message": "Transcription discarded successfully",
                "results": {
                    "user_id": user_id,
                    "audio_id": audio_id,
                    "new_title": audio_file.new_title  # Add new_title field
                }
            }
            
    except Exception as e:
        logger.error(f"Error handling transcription: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error handling transcription: {str(e)}", "results": {}}

@app.post("/delete-audio", tags=["Audio Section"])
async def delete_audio(
    audio_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Get audio file record
        audio_file = db.query(AudioFile).filter(AudioFile.audio_id == str(audio_id)).first()
        if not audio_file:
            return {"status": "0", "message": "Audio file not found", "results": {}}

        # Delete physical file
        file_path = AUDIO_UPLOAD_DIR / audio_file.file_name
        try:
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Deleted physical audio file: {file_path}")
        except Exception as e:
            logger.error(f"Error deleting physical file: {str(e)}")
            logger.error(traceback.format_exc())

        # Delete associated records
        try:
            # Delete transcription
            db.query(AudioTranscription).filter(
                AudioTranscription.audio_file_id == audio_file.id  # Use internal ID
            ).delete()

            # Do NOT delete finished stories
            # Only delete the audio file record
            db.delete(audio_file)
            db.commit()

            logger.info(f"Successfully deleted audio file and its transcription for audio_id: {audio_id}")
            return {
                "status": "1",
                "message": "Audio file and its transcription deleted successfully",
                "results": {
                    "audio_id": audio_id,
                    "file_name": audio_file.file_name
                }
            }

        except Exception as e:
            db.rollback()
            logger.error(f"Database error while deleting records: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error deleting audio file: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error deleting audio file: {str(e)}", "results": {}}

@app.post("/update-screenplay")
async def update_screenplay(
    audio_id: int = Form(...),
    screenplay: str = Form(...),
    title: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    try:
        if not screenplay.strip():
            return {"status": "0", "message": "Screenplay cannot be empty", "results": {}}
        audio_file = db.query(AudioFile).filter(
            AudioFile.audio_id == str(audio_id)
        ).first()
        if not audio_file:
            return {"status": "0", "message": "Audio file not found", "results": {}}
        transcription_record = db.query(AudioTranscription).filter(
            AudioTranscription.audio_file_id == audio_file.id
        ).first()
        if transcription_record:
            transcription_record.screenplay = screenplay.strip()
            transcription_record.updated_at = datetime.now(timezone.utc)
        else:
            transcription_record = AudioTranscription(
                audio_file_id=audio_file.id,
                screenplay=screenplay.strip(),
                updated_at=datetime.now(timezone.utc)
            )
            db.add(transcription_record)
        existing_story = db.query(FinishedStory).filter(
            FinishedStory.audio_id == audio_file.id
        ).first()
        title_to_use = title.strip() if title and title.strip() else "Untitled Story"
        if not existing_story:
            new_story = FinishedStory(
                user_id=audio_file.user_id,
                audio_id=audio_file.id,
                title=title_to_use,
                subtitle="Auto-generated Story",
                transcription=transcription_record.transcription if transcription_record else screenplay,
                screenplay=screenplay.strip(),
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            db.add(new_story)
            story_id = new_story.id
        else:
            existing_story.title = title_to_use
            existing_story.screenplay = screenplay.strip()
            existing_story.updated_at = datetime.now(timezone.utc)
            story_id = existing_story.id
        try:
            db.commit()
            logger.info(f"Successfully updated screenplay and story for audio file {audio_id}")
            return {
                "status": "1",
                "message": "Screenplay and story updated successfully",
                "results": {
                    "audio_id": audio_id,
                    "story_id": story_id,
                    "title": title_to_use,
                    "screenplay": screenplay.strip(),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "new_title": audio_file.new_title  # Add new_title field
                }
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Database error while updating screenplay and story: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}
    except Exception as e:
        logger.error(f"Error updating screenplay: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error updating screenplay: {str(e)}", "results": {}}

@app.post("/update-finish-story", tags=["Finish Story Section"])
async def update_finish_story(
    user_id: int = Form(...),
    story_id: int = Form(...),
    action: Literal["update", "delete"] = Form(...),
    title: Optional[str] = Form(None),
    subtitle: Optional[str] = Form(None),
    transcription: Optional[str] = Form(None),
    screenplay: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get the finished story and verify ownership
        story = db.query(FinishedStory).filter(
            FinishedStory.id == story_id,
            FinishedStory.user_id == user_id
        ).first()
        
        if not story:
            return {"status": "0", "message": "Story not found or unauthorized", "results": {}}

        # Only check for audio file if the story has an audio_id (not a combined story)
        audio_file = None
        if story.audio_id is not None:
            audio_file = db.query(AudioFile).filter(
                AudioFile.id == story.audio_id,
                AudioFile.user_id == user_id
            ).first()
            if not audio_file:
                return {"status": "0", "message": "Associated audio file not found or unauthorized", "results": {}}

        if action == "update":
            # Validate input data
            if title is not None and not title.strip():
                return {"status": "0", "message": "Title cannot be empty", "results": {}}

            # Update the story with new data if provided
            if title is not None:
                story.title = title.strip()
            if subtitle is not None:
                story.subtitle = subtitle.strip()
            if transcription is not None:
                story.transcription = transcription.strip()
            if screenplay is not None:
                story.screenplay = screenplay.strip()
            
            story.updated_at = datetime.now(timezone.utc)
            
            try:
                db.commit()
                logger.info(f"Updated finished story {story_id} by user {user_id}")
                
                return {
                    "status": "1",
                    "message": "Story updated successfully",
                    "results": {
                        "user_id": user_id,
                        "story_id": story.id,
                        "audio_id": story.audio_id if story.audio_id is not None else None,
                        "title": story.title,
                        "subtitle": story.subtitle,
                        "transcription": story.transcription,
                        "screenplay": story.screenplay,
                        "created_at": story.created_at.isoformat(),
                        "updated_at": story.updated_at.isoformat(),
                        "new_title": audio_file.new_title if audio_file else None  # Add new_title field if available
                    }
                }
            except Exception as e:
                db.rollback()
                logger.error(f"Database error while updating story: {str(e)}")
                logger.error(traceback.format_exc())
                return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

        elif action == "delete":
            try:
                # Store story details for response before deletion
                story_details = {
                    "story_id": story.id,
                    "audio_id": story.audio_id,
                    "title": story.title,
                    "created_at": story.created_at.isoformat()
                }
                
                db.delete(story)
                db.commit()
                logger.info(f"Deleted finished story {story_id} by user {user_id}")
                
                return {
                    "status": "1",
                    "message": "Story deleted successfully",
                    "results": {
                        "deleted_story": story_details,
                        "new_title": audio_file.new_title if audio_file else None  # Add new_title field if available
                    }
                }
            except Exception as e:
                db.rollback()
                logger.error(f"Database error while deleting story: {str(e)}")
                logger.error(traceback.format_exc())
                return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error handling finished story: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error handling finished story: {str(e)}", "results": {}}

@app.post("/get-profile", tags=["User Section"])
async def get_profile(
    user_id: int = Form(...),
    request: Request = None,
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Build profile photo URL
        if request is not None:
            base_url = str(request.base_url).rstrip('/')
        else:
            base_url = ""
        if user.profile_photo:
            profile_photo_url = f"{base_url}/uploads/profile_photos/{user.profile_photo}"
        else:
            profile_photo_url = f"{base_url}/uploads/profile_photos/default.png"

        logger.info(f"Retrieved profile data for user {user_id}")
        return {
            "status": "1",
            "message": "Profile data retrieved successfully",
            "results": {
                "user": {
                    "id": user.id,
                    "user_name": user.user_name,
                    "email": user.email,
                    "mobile": user.mobile,
                    "country_code": user.country_code,
                    "created_at": user.created_at.isoformat(),
                    "is_active": user.is_active,
                    "is_admin": user.is_admin,
                    "profile_photo_url": profile_photo_url
                }
            }
        }

    except Exception as e:
        logger.error(f"Error retrieving profile data: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error retrieving profile data: {str(e)}", "results": {}}

@app.post("/get-history")
async def get_history(
    user_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get scene creations
        scenes = db.query(SceneCreation).filter(
            SceneCreation.user_id == user_id
        ).order_by(SceneCreation.created_at.desc()).all()

        # Get finished stories
        stories = db.query(FinishedStory).filter(
            FinishedStory.user_id == user_id
        ).order_by(FinishedStory.created_at.desc()).all()

        # Format scene creations
        valid_scenes = []
        for scene in scenes:
            audio_file = db.query(AudioFile).filter(
                AudioFile.id == scene.audio_id,
                AudioFile.user_id == user_id
            ).first()
            
            if audio_file:
                valid_scenes.append({
                    "id": scene.id,
                    "audio_id": audio_file.audio_id,  # Use external audio_id
                    "title": scene.title or "",
                    "subtitle": scene.subtitle or "",
                    "transcription": scene.transcription or "",
                    "screenplay": scene.screenplay or "",
                    "created_at": scene.created_at.isoformat(),
                    "updated_at": scene.updated_at.isoformat(),
                    "audio_file_name": audio_file.file_name or ""
                })
            else:
                db.delete(scene)

        # Format finished stories
        valid_stories = []
        for story in stories:
            if story.audio_id is None:
                # Combined story, always include
                valid_stories.append({
                    "story_id": story.id,
                    "title": story.title or "",
                    "subtitle": story.subtitle or "",
                    "transcription": story.transcription or "",
                    "screenplay": story.screenplay or "",
                    "created_at": story.created_at.isoformat(),
                    "updated_at": story.updated_at.isoformat(),
                    "audio_file_name": None
                })
                continue
            audio_file = db.query(AudioFile).filter(
                AudioFile.id == story.audio_id,
                AudioFile.user_id == user_id
            ).first()
            if audio_file:
                valid_stories.append({
                    "story_id": story.id,
                    "title": story.title or "",
                    "subtitle": story.subtitle or "",
                    "transcription": story.transcription or "",
                    "screenplay": story.screenplay or "",
                    "created_at": story.created_at.isoformat(),
                    "updated_at": story.updated_at.isoformat(),
                    "audio_file_name": audio_file.file_name or ""
                })
            # Do NOT delete stories if audio file is missing; just skip them

        # Commit any cleanup operations (only for scenes)
        db.commit()

        logger.info(f"Retrieved history for user {user_id}")
        return {
            "status": "1",
            "message": "History retrieved successfully",
            "results": {
                "user_id": user_id,
                "scenes": {
                    "total": len(valid_scenes),
                    "items": valid_scenes  # Always return a list
                },
                "stories": {
                    "total": len(valid_stories),
                    "items": valid_stories  # Always return a list
                }
            }
        }

    except Exception as e:
        logger.error(f"Error retrieving history: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error retrieving history: {str(e)}", "results": {}}

@app.post("/get-finished-stories", tags=["Finish Story Section"])
async def get_finished_stories(
    user_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}
        # Get all finished stories for the user
        stories = db.query(FinishedStory).filter(
            FinishedStory.user_id == user_id
        ).order_by(FinishedStory.created_at.desc()).all()
        if not stories:
            return {"status": "0", "message": "No finished stories found for this user", "results": {}}
        stories_list = []
        for story in stories:
            if story.audio_id is None:
                # Combined story, always include
                stories_list.append({
                    "user_id": user_id,
                    "story_id": story.id,
                    "audio_id": None,
                    "title": story.title,
                    "subtitle": story.subtitle,
                    "transcription": story.transcription,
                    "screenplay": story.screenplay,
                    "created_at": story.created_at.isoformat(),
                    "updated_at": story.updated_at.isoformat(),
                    "audio_file_name": None
                })
                continue
            # For regular stories, check audio file
            audio_file = db.query(AudioFile).filter(
                AudioFile.id == story.audio_id,
                AudioFile.user_id == user_id
            ).first()
            if audio_file:
                # Check if title is valid (not screenplay content)
                current_title = story.title
                if current_title and ("FADE IN" in current_title or "\n" in current_title or len(current_title) > 100):
                    new_title = generate_title_from_transcription(story.transcription)
                    story.title = new_title
                    try:
                        db.commit()
                        logger.info(f"Updated invalid title for story {story.id}")
                    except Exception as e:
                        logger.error(f"Error updating story title: {str(e)}")
                        db.rollback()
                        new_title = current_title
                stories_list.append({
                    "user_id": user_id,
                    "story_id": story.id,
                    "audio_id": audio_file.audio_id,
                    "title": story.title,
                    "subtitle": story.subtitle,
                    "transcription": story.transcription,
                    "screenplay": story.screenplay,
                    "created_at": story.created_at.isoformat(),
                    "updated_at": story.updated_at.isoformat(),
                    "audio_file_name": audio_file.file_name
                })
            # Do NOT delete stories if audio file is missing; just skip them
        if not stories_list:
            db.commit()
            return {"status": "0", "message": "No valid finished stories found", "results": {}}
        db.commit()
        logger.info(f"Retrieved {len(stories_list)} finished stories for user {user_id}")
        return {
            "status": "1",
            "message": "Finished stories retrieved successfully",
            "results": {
                "user_id": user_id,
                "total_stories": len(stories_list),
                "stories": stories_list
            }
        }
    except Exception as e:
        logger.error(f"Error retrieving finished stories: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error retrieving finished stories: {str(e)}", "results": {}}

@app.post("/combine-transcriptions", tags=["Audio Section"])
async def combine_transcriptions(
    audio_ids: str = Form(...),  # Comma-separated list of audio IDs
    db: Session = Depends(get_db)
):
    try:
        # Split and validate the comma-separated audio IDs
        try:
            audio_id_list = [id.strip() for id in audio_ids.split(",") if id.strip()]
            [int(aid) for aid in audio_id_list]
        except ValueError:
            return {"status": "0", "message": "Invalid audio IDs provided. All IDs must be numbers.", "results": {}}
        if len(audio_id_list) < 2:
            return {"status": "0", "message": "At least two audio files are required for combining", "results": {}}
        # Get all audio files and their transcriptions
        audio_files = []
        transcriptions = []
        raw_transcriptions = []
        first_audio = None
        user_id = None
        for audio_id in audio_id_list:
            audio = db.query(AudioFile).filter(AudioFile.audio_id == audio_id).first()
            if not audio:
                return {"status": "0", "message": f"Audio file with ID {audio_id} not found", "results": {}}
            transcription = db.query(AudioTranscription).filter(AudioTranscription.audio_file_id == audio.id).first()
            if not transcription:
                return {"status": "0", "message": f"Transcription not found for audio ID {audio_id}", "results": {}}
            if not transcription.transcription:
                return {"status": "0", "message": f"Transcription missing for audio ID {audio_id}", "results": {}}
            if not first_audio:
                first_audio = audio
                user_id = audio.user_id
            elif audio.user_id != user_id:
                return {"status": "0", "message": "All audio files must belong to the same user", "results": {}}
            audio_files.append(audio)
            transcriptions.append(transcription)
            raw_transcriptions.append(transcription.transcription)
        # Generate a title using GPT
        title_prompt = f"""Based on the following combined transcriptions, generate a very short and engaging title (maximum 5-7 words):\n\nTranscriptions:\n{' '.join(raw_transcriptions[:2000])}  # Using first 2000 chars for title generation\n\nTitle:"""
        try:
            title_response = openai.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a creative title generator. Generate very short, engaging titles that are no longer than 50 characters."},
                    {"role": "user", "content": title_prompt}
                ],
                temperature=0.7,
                max_tokens=30
            )
            title = title_response.choices[0].message.content.strip()
            title = title.strip('"\'')
            title = re.sub(r'[^\w\s-]', '', title)
            title = re.sub(r'\s+', ' ', title)
            title = title.strip()
            if len(title) > 250:
                title = title[:247] + "..."
            if not title:
                title = f"Combined Story {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        except Exception as e:
            logger.error(f"Error generating title: {str(e)}")
            title = f"Combined Story {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        # Generate combined story using GPT
        story_prompt = f"""Create a cohesive story by combining these transcriptions while maintaining the original meaning and improving flow:\n\nTranscriptions:\n{' '.join(raw_transcriptions)}\n\nCombined Story:"""
        try:
            story_response = openai.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a creative storyteller. Create engaging and cohesive narratives that maintain the original meaning while improving flow and readability."},
                    {"role": "user", "content": story_prompt}
                ],
                temperature=0.7,
                max_tokens=4000
            )
            combined_transcription = story_response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Error generating combined story: {str(e)}")
            combined_transcription = "\n\n--- New Section ---\n\n".join(raw_transcriptions)
        # Convert to screenplay format
        try:
            combined_screenplay = convert_to_screenplay(combined_transcription)
        except Exception as e:
            logger.error(f"Error converting to screenplay: {str(e)}")
            combined_screenplay = "\n\n--- New Section ---\n\n".join(
                t.screenplay for t in transcriptions if t.screenplay
            )
        # Save only in FinishedStory (not as AudioFile)
        try:
            finished_story = FinishedStory(
                user_id=user_id,
                audio_id=None,  # No audio file for combined
                title=title,
                transcription=combined_transcription,
                screenplay=combined_screenplay,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            db.add(finished_story)
            db.commit()
            logger.info(f"Successfully combined transcriptions and saved as finished story {finished_story.id}")
            return {
                "status": "1",
                "message": "Successfully combined transcriptions and saved as finished story",
                "results": {
                    "finished_story_id": finished_story.id,
                    "user_id": user_id,
                    "title": title,
                    "transcription": combined_transcription,
                    "screenplay": combined_screenplay,
                    "created_at": finished_story.created_at.isoformat(),
                    "updated_at": finished_story.updated_at.isoformat()
                }
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Database error while saving combined finished story: {str(e)}")
            return {"status": "0", "message": f"Failed to save combined finished story: {str(e)}", "results": {}}
    except Exception as e:
        logger.error(f"Error in combine_transcriptions: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error: {str(e)}", "results": {}}

@app.post("/edit-information", tags=["User Section"])
async def edit_information(
    user_id: int = Form(...),
    user_name: str = Form(...),
    email: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Validate input data
        if not user_name.strip() or not email.strip():
            return {"status": "0", "message": "Username and email cannot be empty", "results": {}}

        # Validate email format
        if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email.strip()):
            return {"status": "0", "message": "Invalid email format", "results": {}}

        # Check if email is already used by another user
        existing_user = db.query(User).filter(
            User.email == email.strip(),
            User.id != user_id
        ).first()
        if existing_user:
            return {"status": "0", "message": "Email already in use by another user", "results": {}}

        # Update user information
        user.user_name = user_name.strip()
        user.email = email.strip()
        
        try:
            db.commit()
            logger.info(f"Successfully updated user information for user {user_id}")
            
            return {
                "status": "1",
                "message": "Information updated successfully",
                "results": {
                    "user_id": user.id,
                    "user_name": user.user_name,
                    "email": user.email,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Database error while updating user information: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error updating user information: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error updating information: {str(e)}", "results": {}}

@app.post("/change-password", tags=["User Section"])
async def change_password(
    user_id: int = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Validate password
        if len(password) < 8:
            return {"status": "0", "message": "Password must be at least 8 characters long", "results": {}}
        if password != confirm_password:
            return {"status": "0", "message": "Passwords do not match", "results": {}}

        # Hash and update password
        user.password = hash_password(password)
        db.commit()
        
        return {
            "status": "1",
            "message": "Password updated successfully",
            "results": {
                "user_id": user.id
            }
        }
    except Exception as e:
        logger.error(f"Error updating password: {str(e)}")
        logger.error(traceback.format_exc())
        db.rollback()
        return {"status": "0", "message": f"Error updating password: {str(e)}", "results": {}}

@app.post("/support", tags=["User Section"])
async def support(
    user_id: int = Form(...),
    full_name: str = Form(...),
    email: str = Form(...),
    details: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Create support request
        support_request = SupportRequest(
            user_id=user_id,
            full_name=full_name.strip(),
            email=email.strip(),
            details=details.strip(),
            status="pending"
        )
        
        db.add(support_request)
        db.commit()
        db.refresh(support_request)

        # Send email to support team
        support_team_email = os.getenv("SUPPORT_EMAIL", "support@yourdomain.com")  # Replace with your support team email
        email_subject = f"New Support Request from {full_name}"
        email_body = f"""
New support request received:

User ID: {user_id}
User Name: {user.user_name}
Full Name: {full_name}
Email: {email}
Request Details: {details}

Request Status: Pending
Request ID: {support_request.id}
Created At: {support_request.created_at}
        """

        # Send email notification
        send_email(
            to_email=support_team_email,
            subject=email_subject,
            body=email_body
        )

        # Send confirmation email to user
        user_email_subject = "Support Request Received"
        user_email_body = f"""
Dear {full_name},

We have received your support request. Our team will review it and get back to you soon.

Request Details:
Request ID: {support_request.id}
Status: Pending
Created At: {support_request.created_at}

Your Message:
{details}

Thank you for contacting us.
Best regards,
Support Team
        """

        send_email(
            to_email=email,
            subject=user_email_subject,
            body=user_email_body
        )

        # Send notification to admin
        send_notification_to_admin(
            title="New Support Request",
            body=f"New support request from {full_name}",
            data={
                "type": "support_request",
                "request_id": support_request.id,
                "user_id": user_id
            },
            db=db
        )

        return {
            "status": "1",
            "message": "Support request submitted successfully",
            "results": {
                "request_id": support_request.id,
                "user_id": user_id,
                "full_name": full_name,
                "email": email,
                "status": support_request.status,
                "created_at": support_request.created_at
            }
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error submitting support request: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error submitting support request: {str(e)}", "results": {}}

PROFILE_PHOTO_DIR = Path(os.getenv("PROFILE_PHOTO_DIR", "/home/aitechnotech/michelanglo/uploads/profile_photos"))
PROFILE_PHOTO_DIR.mkdir(parents=True, exist_ok=True)

@app.post("/upload-profile-photo", tags=["User Section"])
async def upload_profile_photo(
    user_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Save the file
        file_ext = file.filename.split('.')[-1].lower()
        filename = f"profile_{user_id}.{file_ext}"
        file_path = PROFILE_PHOTO_DIR / filename

        with open(file_path, "wb") as buffer:
            while chunk := await file.read(8192):
                buffer.write(chunk)

        # Update user record
        user.profile_photo = filename
        db.commit()

        return {
            "status": "1",
            "message": "Profile photo uploaded successfully",
            "results": {
                "user_id": user_id,
                "profile_photo_url": f"/uploads/profile_photos/{filename}"
            }
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error uploading profile photo: {str(e)}")
        return {"status": "0", "message": f"Error uploading profile photo: {str(e)}", "results": {}}

app.mount(
    "/uploads/profile_photos",
    StaticFiles(directory=os.getenv("PROFILE_PHOTO_DIR", "/home/aitechnotech/michelanglo/uploads/profile_photos")),
    name="profile_photos"
)

# Add the cleanup function
async def cleanup_expired_combined_audio():
    while True:
        try:
            current_time = datetime.now(timezone.utc)
            db = SessionLocal()
            
            # Find expired combined audio files
            expired_files = db.query(AudioFile).filter(
                AudioFile.is_combined == True,
                AudioFile.expires_at <= current_time
            ).all()
            
            for audio_file in expired_files:
                try:
                    # Delete physical file if it exists
                    file_path = AUDIO_UPLOAD_DIR / audio_file.file_name
                    if file_path.exists():
                        file_path.unlink()
                    
                    # Delete associated records
                    db.query(AudioTranscription).filter(
                        AudioTranscription.audio_file_id == audio_file.id
                    ).delete()
                    
                    db.query(FinishedStory).filter(
                        FinishedStory.audio_id == audio_file.id
                    ).delete()
                    
                    db.query(SceneCreation).filter(
                        SceneCreation.audio_id == audio_file.id
                    ).delete()
                    
                    # Delete the audio file record
                    db.delete(audio_file)
                    
                    logger.info(f"Deleted expired combined audio file: {audio_file.audio_id}")
                except Exception as e:
                    logger.error(f"Error deleting expired audio file {audio_file.audio_id}: {str(e)}")
                    logger.error(traceback.format_exc())
            
            db.commit()
            db.close()
            
        except Exception as e:
            logger.error(f"Error in cleanup task: {str(e)}")
            logger.error(traceback.format_exc())
        
        # Wait for 1 hour before next cleanup
        await asyncio.sleep(3600)

# Add startup event to start the cleanup task
@app.on_event("startup")
async def startup_event():
    try:
        # Run migrations
        run_migrations()
        
        # Start the cleanup task
        asyncio.create_task(cleanup_expired_combined_audio())
    except Exception as e:
        logger.error(f"Error during startup: {str(e)}")
        logger.error(traceback.format_exc())
        raise

@app.post("/save-scene-creation", tags=["Scene Section"])
async def save_scene_creation(
    user_id: int = Form(...),
    audio_id: int = Form(...),
    title: str = Form(...),
    transcription: str = Form(...),
    screenplay: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}
        audio_file = db.query(AudioFile).filter(
            AudioFile.audio_id == str(audio_id)
        ).first()
        if not audio_file:
            return {"status": "0", "message": "Audio file not found", "results": {}}
        if not (audio_file.user_id == user_id or audio_file.is_combined):
            return {"status": "0", "message": "Audio file not authorized", "results": {}}
        title_to_use = title.strip() if title and title.strip() else "Untitled Story"
        new_scene = SceneCreation(
            user_id=user_id,
            audio_id=audio_file.id,
            title=title_to_use,
            ai_generated_title=title_to_use,
            transcription=transcription,
            screenplay=screenplay,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        try:
            db.add(new_scene)
            db.flush()
            scene_id = new_scene.id
            db.commit()
            logger.info(f"Successfully created new scene creation for user {user_id} with audio {audio_id}")
            return {
                "status": "1",
                "message": "Scene creation saved successfully",
                "results": {
                    "user_id": user_id,
                    "scene_id": scene_id,
                    "audio_id": audio_id,
                    "title": title_to_use,
                    "ai_generated_title": title_to_use,
                    "transcription": transcription,
                    "screenplay": screenplay,
                    "created_at": new_scene.created_at.isoformat(),
                    "updated_at": new_scene.updated_at.isoformat()
                }
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Database error while saving scene creation: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}
    except Exception as e:
        logger.error(f"Error saving scene creation: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error saving scene creation: {str(e)}", "results": {}}

@app.post("/delete-scene", tags=["Scene Section"])
async def delete_scene(
    user_id: int = Form(...),
    scene_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get the scene and verify ownership
        scene = db.query(SceneCreation).filter(
            SceneCreation.id == scene_id,
            SceneCreation.user_id == user_id
        ).first()
        
        if not scene:
            return {"status": "0", "message": "Scene not found or unauthorized", "results": {}}

        try:
            # Store scene details for response before deletion
            scene_details = {
                "scene_id": scene.id,
                "audio_id": scene.audio_id,
                "title": scene.title,
                "created_at": scene.created_at.isoformat()
            }
            
            # Delete the scene
            db.delete(scene)
            db.commit()
            
            logger.info(f"Successfully deleted scene {scene_id} for user {user_id}")
            
            return {
                "status": "1",
                "message": "Scene deleted successfully",
                "results": {
                    "deleted_scene": scene_details
                }
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Database error while deleting scene: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error deleting scene: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error deleting scene: {str(e)}", "results": {}}

@app.post("/generate-screenplay", tags=["Scene Section"])
async def generate_screenplay(
    audio_id: int = Form(...),
    transcription: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Get audio file info
        audio_file = db.query(AudioFile).filter(
            AudioFile.audio_id == str(audio_id)
        ).first()
        
        if not audio_file:
            return {"status": "0", "message": "Audio file not found", "results": {}}

        # Check if screenplay already exists
        transcription_record = db.query(AudioTranscription).filter(
            AudioTranscription.audio_file_id == audio_file.id
        ).first()

        if transcription_record and transcription_record.screenplay:
            # If screenplay exists, return it
            logger.info(f"Returning existing screenplay for audio file {audio_id}")
            return {
                "status": "1",
                "message": "Existing screenplay retrieved successfully",
                "results": {
                    "audio_id": audio_id,
                    "screenplay": transcription_record.screenplay
                }
            }

        # Generate new screenplay
        try:
            screenplay = convert_to_screenplay(transcription)
            
            # Store the screenplay in the database
            if transcription_record:
                # Update existing record
                transcription_record.screenplay = screenplay
                transcription_record.updated_at = datetime.now(timezone.utc)
            else:
                # Create new record
                transcription_record = AudioTranscription(
                    audio_file_id=audio_file.id,
                    transcription=transcription,
                    screenplay=screenplay,
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc)
                )
                db.add(transcription_record)

            db.commit()
            logger.info(f"Successfully generated and stored screenplay for audio file {audio_id}")
            
            return {
                "status": "1",
                "message": "Screenplay generated successfully",
                "results": {
                    "audio_id": audio_id,
                    "screenplay": screenplay,
                    "created_at": transcription_record.created_at.isoformat(),
                    "updated_at": transcription_record.updated_at.isoformat()
                }
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error generating screenplay: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Error generating screenplay: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error in generate_screenplay: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error processing request: {str(e)}", "results": {}}

@app.post("/add-title", tags=["Audio Section"])
async def add_title(
    audio_id: int = Form(...),
    title: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate title
        if not title.strip():
            return {"status": "0", "message": "Title cannot be empty", "results": {}}

        # Get audio file info
        audio_file = db.query(AudioFile).filter(
            AudioFile.audio_id == str(audio_id)
        ).first()
        
        if not audio_file:
            return {"status": "0", "message": "Audio file not found", "results": {}}

        updated = False
        now = datetime.now(timezone.utc)

        # Update transcription record
        transcription_record = db.query(AudioTranscription).filter(
            AudioTranscription.audio_file_id == audio_file.id
        ).first()
        if transcription_record:
            transcription_record.title = title.strip()
            transcription_record.updated_at = now
            updated = True

        # Update finished story title(s) for this audio
        finished_stories = db.query(FinishedStory).filter(
            FinishedStory.audio_id == audio_file.id
        ).all()
        for story in finished_stories:
            story.title = title.strip()
            story.updated_at = now
            updated = True

        # Update scene creation title(s) for this audio
        scene_creations = db.query(SceneCreation).filter(
            SceneCreation.audio_id == audio_file.id
        ).all()
        for scene in scene_creations:
            scene.title = title.strip()
            scene.updated_at = now
            updated = True

        if not updated:
            return {"status": "0", "message": "No records found to update title", "results": {}}

        try:
            db.commit()
            logger.info(f"Successfully updated title for audio file {audio_id} in all related tables")
            return {
                "status": "1",
                "message": "Title updated successfully in all related records",
                "results": {
                    "audio_id": audio_id,
                    "title": title.strip(),
                    "updated_at": now.isoformat()
                }
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Database error while updating title: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error updating title: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error updating title: {str(e)}", "results": {}}

@app.post("/delete-story", tags=["Finish Story Section"])
async def delete_story(
    story_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Get the story with explicit join to ensure all relationships are loaded
        story = db.query(FinishedStory).filter(
            FinishedStory.id == story_id
        ).first()
        
        if not story:
            return {"status": "0", "message": "Story not found", "results": {}}

        # Store story details for response before deletion
        story_details = {
            "story_id": story.id,
            "audio_id": story.audio_id,
            "title": story.title,
            "created_at": story.created_at.isoformat()
        }

        try:
            # Explicitly delete the story
            db.delete(story)
            
            # Force commit to ensure the deletion is processed
            db.flush()
            db.commit()
            
            logger.info(f"Successfully deleted story {story_id}")
            
            return {
                "status": "1",
                "message": "Story deleted successfully",
                "results": {
                    "deleted_story": story_details
                }
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Database error while deleting story: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error deleting story: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error deleting story: {str(e)}", "results": {}}

# Set up logger
logger = logging.getLogger("resend_mailer")
logger.setLevel(logging.INFO)

# Resend SMTP Settings
smtp_server = os.getenv("SMTP_SERVER", "smtp.resend.com")
smtp_port = int(os.getenv("SMTP_PORT", "587"))  # Using STARTTLS
smtp_username = os.getenv("SMTP_USERNAME", "resend")
smtp_password = os.getenv("SMTP_PASSWORD", "re_7FCyRV4a_LpbA7e1sSp6XDt7wBqrdESAd")  # Your Resend SMTP API Key
from_email = os.getenv("FROM_EMAIL", "Michelangelo <info@michelangeloapp.com>")

# Helper to generate a modern HTML email template
LOGO_URL = os.getenv("LOGO_URL", "https://aitechnotech.in/michelanglo/uploads/profile_photos/logo.png")
def render_email_template(subject: str, body_html: str) -> str:
    return f'''
    <html>
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <title>{subject}</title>
    </head>
    <body style="background: #f4f6fb; font-family: 'Segoe UI', Arial, sans-serif; margin: 0; padding: 0;">
      <div style="max-width: 600px; margin: 40px auto; background: #fff; border-radius: 12px; box-shadow: 0 4px 24px rgba(0,0,0,0.07); overflow: hidden;">
        <div style="background: #232b44; padding: 32px 0; text-align: center;">
          <img src="{LOGO_URL}" alt="Michelangelo Logo" style="height: 60px; margin-bottom: 8px;"/>
          <h1 style="color: #fff; font-size: 2rem; margin: 0; letter-spacing: 2px;">Michelangelo</h1>
        </div>
        <div style="padding: 32px 32px 24px 32px;">
          {body_html}
        </div>
        <div style="background: #f4f6fb; color: #888; text-align: center; font-size: 0.95em; padding: 18px 0;">
          <p style="margin: 0;">&copy; {datetime.now().year} Michelangelo. All rights reserved.</p>
        </div>
      </div>
    </body>
    </html>
    '''

# Update send_email to use the template for all emails
def send_email(to_email: str, subject: str, body: str, attachment_content: str = None, attachment_name: str = None, use_template: bool = True):
    msg = MIMEMultipart()
    msg['From'] = from_email
    msg['To'] = to_email
    msg['Subject'] = subject

    if use_template:
        html_body = render_email_template(subject, body)
        msg.attach(MIMEText(html_body, 'html'))
    else:
        msg.attach(MIMEText(body, 'html'))

    if attachment_content and attachment_name:
        attachment = MIMEApplication(attachment_content.encode('utf-8'), _subtype='txt')
        attachment.add_header('Content-Disposition', 'attachment', filename=attachment_name)
        msg.attach(attachment)

    server = smtplib.SMTP(smtp_server, smtp_port, timeout=30)
    server.set_debuglevel(1)  # Optional: Turn on for debugging
    server.starttls()
    server.login(smtp_username, smtp_password)
    server.sendmail(from_email, to_email, msg.as_string())
    server.quit()
    logger.info(f"Email sent successfully to {to_email}")
    return True

@app.post("/email-story", tags=["Finish Story Section"])
async def email_story(
    user_id: int = Form(...),
    story_id: int = Form(...),
    recipient_email: str = Form(...),
    include_screenplay: bool = Form(True),
    format: Literal["pdf", "txt", "fdx"] = Form("pdf"),  # New parameter with default value
    db: Session = Depends(get_db)
):
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', recipient_email.strip()):
            return {"status": "0", "message": "Invalid recipient email format", "results": {}}

        story = db.query(FinishedStory).filter(
            FinishedStory.id == story_id,
            FinishedStory.user_id == user_id
        ).first()
        if not story:
            return {"status": "0", "message": "Story not found or unauthorized", "results": {}}

        audio_file = db.query(AudioFile).filter(AudioFile.id == story.audio_id).first()
        if not audio_file:
            return {"status": "0", "message": "Associated audio file not found", "results": {}}

        # Prepare story data for format conversion
        story_data = {
            "title": story.title,
            "subtitle": story.subtitle,
            "transcription": story.transcription,
            "screenplay": story.screenplay
        }

        # Generate file content based on format
        if format == "pdf":
            attachment_content = create_pdf(story_data)
            attachment_name = f"{story.title.replace(' ', '_')}.pdf"
            attachment_type = "application/pdf"
        elif format == "txt":
            attachment_content = create_txt(story_data)
            attachment_name = f"{story.title.replace(' ', '_')}.txt"
            attachment_type = "text/plain"
        else:  # fdx
            attachment_content = create_fdx(story_data)
            attachment_name = f"{story.title.replace(' ', '_')}.fdx"
            attachment_type = "application/xml"

        subject = f"Your Story: {story.title}"
        body_html = f'''
          <h2 style="color:#232b44;">Your Story: {story.title}</h2>
          {f'<h3 style="color:#7f8c8d;">{story.subtitle}</h3>' if story.subtitle else ''}
          <div style="background: #f9f9f9; padding: 15px; border-radius: 5px; margin: 20px 0;">
            <p><strong>Created by:</strong> {user.user_name}</p>
            <p><strong>Created on:</strong> {story.created_at.strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p><strong>Format:</strong> {format.upper()}</p>
          </div>
          <h3>Transcription:</h3>
          <div style="background: #fff; padding: 15px; border: 1px solid #ddd; border-radius: 5px;">
            <pre style="white-space: pre-wrap;">{story.transcription}</pre>
          </div>
          <p style="color: #7f8c8d; font-size: 0.9em;">This email was sent from Michelangelo Story Platform.</p>
          <p style="color: #7f8c8d; font-size: 0.9em;">Your story is attached in {format.upper()} format.</p>
        '''

        # Create email message
        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = recipient_email
        msg['Subject'] = subject
        msg.attach(MIMEText(render_email_template(subject, body_html), 'html'))

        # Add attachment if screenplay is included
        if include_screenplay:
            if format == "pdf":
                attachment = MIMEApplication(attachment_content, _subtype='pdf')
            else:
                attachment = MIMEApplication(attachment_content.encode('utf-8'), _subtype=format)
            attachment.add_header('Content-Disposition', 'attachment', filename=attachment_name)
            attachment.add_header('Content-Type', attachment_type)
            msg.attach(attachment)

        # Send email
        server = smtplib.SMTP(smtp_server, smtp_port, timeout=30)
        server.starttls()
        server.login(smtp_username, smtp_password)
        server.sendmail(from_email, recipient_email, msg.as_string())
        server.quit()

        logger.info(f"Story sent successfully to {recipient_email} in {format} format")
        return {
            "status": "1",
            "message": f"Story sent successfully in {format.upper()} format",
            "results": {
                "story_id": story_id,
                "recipient_email": recipient_email,
                "format": format,
                "sent_at": datetime.now(timezone.utc).isoformat()
            }
        }

    except Exception as e:
        logger.error(f"Error sending story email: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error sending story: {str(e)}", "results": {}}

@app.post("/get-scene-creations", tags=["Scene Section"])
async def get_scene_creations(
    user_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get all scene creations for the user
        scenes = db.query(SceneCreation).filter(
            SceneCreation.user_id == user_id
        ).order_by(SceneCreation.created_at.desc()).all()
        
        if not scenes:
            return {"status": "0", "message": "No scene creations found for this user", "results": {}}

        scenes_list = []
        for scene in scenes:
            # Verify audio file exists and belongs to user
            audio_file = db.query(AudioFile).filter(
                AudioFile.id == scene.audio_id,
                AudioFile.user_id == user_id
            ).first()
            
            if audio_file:
                scenes_list.append({
                    "user_id": user_id,
                    "scene_id": scene.id,
                    "audio_id": audio_file.audio_id,  # Use external audio_id
                    "title": scene.title,
                    "ai_generated_title": scene.ai_generated_title,
                    "transcription": scene.transcription,
                    "screenplay": scene.screenplay,
                    "created_at": scene.created_at.isoformat(),
                    "updated_at": scene.updated_at.isoformat(),
                    "audio_file_name": audio_file.file_name
                })
            else:
                # Delete scene if associated audio file is missing or unauthorized
                db.delete(scene)

        if not scenes_list:
            db.commit()
            return {"status": "0", "message": "No valid scene creations found", "results": {}}

        db.commit()
        logger.info(f"Retrieved {len(scenes_list)} scene creations for user {user_id}")
        return {
            "status": "1",
            "message": "Scene creations retrieved successfully",
            "results": {
                "user_id": user_id,
                "total_scenes": len(scenes_list),
                "scenes": scenes_list
            }
        }

    except Exception as e:
        logger.error(f"Error retrieving scene creations: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error retrieving scene creations: {str(e)}", "results": {}}

@app.post("/get-scene-creation", tags=["Scene Section"])
async def get_scene_creation(
    user_id: int = Form(...),
    scene_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get the scene creation and verify ownership
        scene = db.query(SceneCreation).filter(
            SceneCreation.id == scene_id,
            SceneCreation.user_id == user_id
        ).first()
        
        if not scene:
            return {"status": "0", "message": "Scene creation not found or unauthorized", "results": {}}

        # Verify audio file exists and belongs to user
        audio_file = db.query(AudioFile).filter(
            AudioFile.id == scene.audio_id,
            AudioFile.user_id == user_id
        ).first()
        
        if not audio_file:
            return {"status": "0", "message": "Associated audio file not found or unauthorized", "results": {}}

        logger.info(f"Retrieved scene creation {scene_id} for user {user_id}")
        return {
            "status": "1",
            "message": "Scene creation retrieved successfully",
            "results": {
                "user_id": user_id, 
                "scene_id": scene.id,
                "audio_id": audio_file.audio_id,  # Use the external audio_id
                "title": scene.title,
                "ai_generated_title": scene.ai_generated_title,
                "transcription": scene.transcription,
                "screenplay": scene.screenplay,
                "created_at": scene.created_at.isoformat(),
                "updated_at": scene.updated_at.isoformat(),
                "audio_file_name": audio_file.file_name
            }
        }

    except Exception as e:
        logger.error(f"Error retrieving scene creation: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error retrieving scene creation: {str(e)}", "results": {}}

@app.post("/update-scene-creation", tags=["Scene Section"])
async def update_scene_creation(
    user_id: int = Form(...),
    scene_id: int = Form(...),
    action: Literal["update", "delete"] = Form(...),
    title: Optional[str] = Form(None),
    transcription: Optional[str] = Form(None),
    screenplay: Optional[str] = Form(None),
    db: Session = Depends(get_db)   
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get the scene creation and verify ownership
        scene = db.query(SceneCreation).filter(
            SceneCreation.id == scene_id,
            SceneCreation.user_id == user_id
        ).first()
        
        if not scene:
            return {"status": "0", "message": "Scene creation not found or unauthorized", "results": {}}

        # Get the associated audio file and verify ownership
        audio_file = db.query(AudioFile).filter(
            AudioFile.id == scene.audio_id,
            AudioFile.user_id == user_id
        ).first()
        
        if not audio_file:
            return {"status": "0", "message": "Associated audio file not found or unauthorized", "results": {}}

        if action == "update":
            # Update the scene creation with new data if provided
            if title is not None:
                scene.title = title.strip()
            if transcription is not None:
                scene.transcription = transcription.strip()
            if screenplay is not None:
                scene.screenplay = screenplay.strip()
            
            scene.updated_at = datetime.now(timezone.utc)
            
            try:
                db.commit()
                logger.info(f"Updated scene creation {scene_id} by user {user_id}")
                
                return {
                    "status": "1",
                    "message": "Scene creation updated successfully",
                    "results": {
                        "user_id": user_id,
                        "scene_id": scene.id,
                        "audio_id": audio_file.audio_id,
                        "title": scene.title,
                        "ai_generated_title": scene.ai_generated_title,
                        "transcription": scene.transcription,
                        "screenplay": scene.screenplay,
                        "created_at": scene.created_at.isoformat(),
                        "updated_at": scene.updated_at.isoformat()
                    }
                }
            except Exception as e:
                db.rollback()
                logger.error(f"Database error while updating scene creation: {str(e)}")
                logger.error(traceback.format_exc())
                return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

        elif action == "delete":
            try:
                # Store scene details for response before deletion
                scene_details = {
                    "scene_id": scene.id,
                    "audio_id": audio_file.audio_id,
                    "title": scene.title,
                    "ai_generated_title": scene.ai_generated_title,
                    "created_at": scene.created_at.isoformat()
                }
                
                db.delete(scene)
                db.commit()
                logger.info(f"Deleted scene creation {scene_id} by user {user_id}")
                
                return {
                    "status": "1",
                    "message": "Scene creation deleted successfully",
                    "results": {
                        "deleted_scene": scene_details
                    }
                }
            except Exception as e:
                db.rollback()
                logger.error(f"Database error while deleting scene creation: {str(e)}")
                logger.error(traceback.format_exc())
                return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error handling scene creation: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error handling scene creation: {str(e)}", "results": {}}

@app.post("/get-transcription", tags=["Audio Section"])
async def get_transcription(
    user_id: int = Form(...),
    audio_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get audio file and verify ownership
        audio_file = db.query(AudioFile).filter(
            AudioFile.audio_id == str(audio_id)
        ).first()
        
        if not audio_file:
            return {"status": "0", "message": "Audio file not found", "results": {}}
            
        # Check if it's a combined audio or user's audio
        if not (audio_file.user_id == user_id or audio_file.is_combined):
            return {"status": "0", "message": "Audio file not authorized", "results": {}}

        # Get transcription data
        transcription_data = db.query(AudioTranscription).filter(
            AudioTranscription.audio_file_id == audio_file.id
        ).first()

        if not transcription_data:
            return {"status": "0", "message": "No transcription found for this audio file", "results": {}}

        # If transcription exists but screenplay is null, generate it
        if transcription_data.transcription and not transcription_data.screenplay:
            try:
                screenplay = convert_to_screenplay(transcription_data.transcription)
                transcription_data.screenplay = screenplay
                transcription_data.updated_at = datetime.now(timezone.utc)
                db.commit()
                logger.info(f"Generated screenplay for audio file {audio_id}")
            except Exception as e:
                logger.error(f"Error generating screenplay: {str(e)}")
                logger.error(traceback.format_exc())
                # Continue with null screenplay if generation fails

        logger.info(f"Retrieved transcription for audio file {audio_id} by user {user_id}")
        return {
            "status": "1",
            "message": "Transcription retrieved successfully",
            "results": {
                "user_id": user_id,
                "audio_id": audio_id,
                "transcription": transcription_data.transcription,
                "screenplay": transcription_data.screenplay,
                "created_at": transcription_data.created_at.isoformat(),
                "updated_at": transcription_data.updated_at.isoformat()
            }
        }

    except Exception as e:
        logger.error(f"Error retrieving transcription: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error retrieving transcription: {str(e)}", "results": {}}

@app.post("/get-user-transcriptions", tags=["Audio Section"])
async def get_user_transcriptions(
    user_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get all audio files for the user
        audio_files = db.query(AudioFile).filter(
            AudioFile.user_id == user_id
        ).order_by(AudioFile.created_at.desc()).all()

        if not audio_files:
            return {"status": "0", "message": "No audio files found for this user", "results": {}}

        transcriptions_list = []
        for audio_file in audio_files:
            # Get transcription data
            transcription_data = db.query(AudioTranscription).filter(
                AudioTranscription.audio_file_id == audio_file.id
            ).first()

            if transcription_data:
                transcriptions_list.append({
                    "user_id": user_id,
                    "audio_id": audio_file.audio_id,
                    "file_name": audio_file.file_name,
                    "transcription": transcription_data.transcription,
                    "screenplay": transcription_data.screenplay,
                    "created_at": transcription_data.created_at.isoformat(),
                    "updated_at": transcription_data.updated_at.isoformat()
                })

        if not transcriptions_list:
            return {"status": "0", "message": "No transcriptions found for this user", "results": {}}

        logger.info(f"Retrieved {len(transcriptions_list)} transcriptions for user {user_id}")
        return {
            "status": "1",
            "message": "Transcriptions retrieved successfully",
            "results": {
                "user_id": user_id,
                "total_transcriptions": len(transcriptions_list),
                "transcriptions": transcriptions_list
            }
        }

    except Exception as e:
        logger.error(f"Error retrieving transcriptions: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error retrieving transcriptions: {str(e)}", "results": {}}

# Add these new functions for file format conversion
def parse_screenplay_blocks(screenplay_text):
    """
    Parses screenplay text into blocks: scene, action, character, parenthetical, dialogue.
    Returns a list of dicts: {type, text}
    """
    import re
    blocks = []
    lines = screenplay_text.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            i += 1
            continue
        # Scene heading: starts with INT. or EXT. or similar
        if re.match(r'^(INT\.|EXT\.|EST\.|INT/EXT\.|I/E\.).*', line.strip(), re.IGNORECASE):
            blocks.append({'type': 'scene', 'text': line.strip().upper()})
            i += 1
            continue
        # Character name: all uppercase, not too long, not a scene heading
        if line.strip().isupper() and 2 <= len(line.strip()) <= 30 and not line.strip().startswith(('INT.', 'EXT.', 'EST.', 'INT/EXT.', 'I/E.')):
            blocks.append({'type': 'character', 'text': line.strip()})
            # Check for parenthetical
            if i+1 < len(lines) and lines[i+1].strip().startswith('('):
                i += 1
                blocks.append({'type': 'parenthetical', 'text': lines[i].strip()})
            # Collect dialogue lines
            dialogue = []
            while i+1 < len(lines) and lines[i+1].strip() and not lines[i+1].strip().isupper() and not lines[i+1].strip().startswith(('INT.', 'EXT.', 'EST.', 'INT/EXT.', 'I/E.')):
                i += 1
                if not lines[i].strip().startswith('('):
                    dialogue.append(lines[i].strip())
            if dialogue:
                blocks.append({'type': 'dialogue', 'text': '\n'.join(dialogue)})
            i += 1
            continue
        # Parenthetical alone
        if line.strip().startswith('(') and line.strip().endswith(')'):
            blocks.append({'type': 'parenthetical', 'text': line.strip()})
            i += 1
            continue
        # Action/description
        blocks.append({'type': 'action', 'text': line})
        i += 1
    return blocks

def create_pdf(story_data: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30
    )
    story.append(Paragraph(story_data['title'], title_style))
    # Subtitle if exists
    if story_data.get('subtitle'):
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Heading2'],
            fontSize=18,
            spaceAfter=20
        )
        story.append(Paragraph(story_data['subtitle'], subtitle_style))
    # Screenplay (formatted as screenplay)
    story.append(Paragraph("Screenplay", styles['Heading2']))
    story.append(Spacer(1, 12))
    # Define screenplay styles
    scene_heading_style = ParagraphStyle(
        'SceneHeading', fontName='Courier-Bold', fontSize=12, leading=16, leftIndent=0, spaceAfter=8, alignment=0, textTransform='uppercase')
    action_style = ParagraphStyle(
        'Action', fontName='Courier', fontSize=11, leading=14, leftIndent=0, rightIndent=0, spaceAfter=8, alignment=0)
    character_style = ParagraphStyle(
        'Character', fontName='Courier-Bold', fontSize=11, leading=14, leftIndent=100, rightIndent=100, spaceAfter=2, alignment=1, textTransform='uppercase')
    parenthetical_style = ParagraphStyle(
        'Parenthetical', fontName='Courier-Oblique', fontSize=10, leading=12, leftIndent=120, rightIndent=120, spaceAfter=2, alignment=1, italic=True)
    dialogue_style = ParagraphStyle(
        'Dialogue', fontName='Courier', fontSize=11, leading=14, leftIndent=80, rightIndent=80, spaceAfter=8, alignment=1)
    # Parse screenplay blocks
    blocks = parse_screenplay_blocks(story_data['screenplay'])
    for block in blocks:
        if block['type'] == 'scene':
            story.append(Paragraph(block['text'], scene_heading_style))
        elif block['type'] == 'character':
            story.append(Paragraph(block['text'], character_style))
        elif block['type'] == 'parenthetical':
            story.append(Paragraph(block['text'], parenthetical_style))
        elif block['type'] == 'dialogue':
            story.append(Paragraph(block['text'], dialogue_style))
        elif block['type'] == 'action':
            story.append(Paragraph(block['text'], action_style))
    story.append(Spacer(1, 20))
    # Transcription (move below screenplay)
    story.append(Paragraph("Transcription", styles['Heading2']))
    story.append(Spacer(1, 12))
    story.append(Paragraph(story_data['transcription'], styles['Normal']))
    # Build PDF
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

def create_txt(story_data: dict) -> str:
    content = []
    content.append(f"Title: {story_data['title']}\n")
    if story_data.get('subtitle'):
        content.append(f"Subtitle: {story_data['subtitle']}\n")
    content.append("\nScreenplay:\n")
    content.append(story_data['screenplay'])
    content.append("\n\nTranscription:\n")
    content.append(story_data['transcription'])
    return "\n".join(content)

def create_fdx(story_data: dict) -> str:
    # Create the root element
    root = ET.Element("FinalDraft", Version="3")
    
    # Create Content element
    content = ET.SubElement(root, "Content")
    
    # Add Title
    title = ET.SubElement(content, "Paragraph")
    title.set("Type", "Heading")
    title.text = story_data['title']
    
    # Add Subtitle if exists
    if story_data.get('subtitle'):
        subtitle = ET.SubElement(content, "Paragraph")
        subtitle.set("Type", "Subheading")
        subtitle.text = story_data['subtitle']
    
    # Add Screenplay (move to top)
    screenplay = ET.SubElement(content, "Paragraph")
    screenplay.set("Type", "Action")
    screenplay.text = "SCREENPLAY:"
    for para in story_data['screenplay'].split('\n'):
        if para.strip():
            p = ET.SubElement(content, "Paragraph")
            # Determine paragraph type based on content
            if para.strip().isupper() and ':' in para:
                p.set("Type", "Character")
            elif para.strip().startswith('(') and para.strip().endswith(')'):
                p.set("Type", "Parenthetical")
            else:
                p.set("Type", "Dialogue")
            p.text = para.strip()
    # Add Transcription (move below screenplay)
    transcription = ET.SubElement(content, "Paragraph")
    transcription.set("Type", "Action")
    transcription.text = "TRANSCRIPTION:"
    for para in story_data['transcription'].split('\n'):
        if para.strip():
            p = ET.SubElement(content, "Paragraph")
            p.set("Type", "Action")
            p.text = para.strip()
    # Convert to string with proper formatting
    rough_string = ET.tostring(root, 'utf-8')
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent="  ")

@app.post("/download-story", tags=["Finish Story Section"])
async def download_story(
    user_id: int = Form(...),
    story_id: int = Form(...),
    format: Literal["pdf", "txt", "fdx"] = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get the story and verify ownership
        story = db.query(FinishedStory).filter(
            FinishedStory.id == story_id,
            FinishedStory.user_id == user_id
        ).first()
        
        if not story:
            return {"status": "0", "message": "Story not found or unauthorized", "results": {}}

        # Prepare story data
        story_data = {
            "title": story.title,
            "subtitle": story.subtitle,
            "transcription": story.transcription,
            "screenplay": story.screenplay
        }

        # Generate file based on format
        if format == "pdf":
            content = create_pdf(story_data)
            filename = f"{story.title.replace(' ', '_')}.pdf"
            media_type = "application/pdf"
        elif format == "txt":
            content = create_txt(story_data)
            filename = f"{story.title.replace(' ', '_')}.txt"
            media_type = "text/plain"   
        else:  # fdx
            content = create_fdx(story_data)
            filename = f"{story.title.replace(' ', '_')}.fdx"
            media_type = "application/xml"

        # Create response
        if format == "pdf":
            return StreamingResponse(
                io.BytesIO(content),
                media_type=media_type,
                headers={"Content-Disposition": f"attachment; filename={filename}"}
            )
        else:
            return StreamingResponse(
                io.StringIO(content),
                media_type=media_type,
                headers={"Content-Disposition": f"attachment; filename={filename}"}
            )

    except Exception as e:
        logger.error(f"Error downloading story: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error downloading story: {str(e)}", "results": {}}

@app.post("/delete-finished-story", tags=["Finish Story Section"])
async def delete_finished_story(
    user_id: int = Form(...),
    story_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get the story and verify ownership
        story = db.query(FinishedStory).filter(
            FinishedStory.id == story_id,
            FinishedStory.user_id == user_id
        ).first()
        
        if not story:
            return {"status": "0", "message": "Story not found or unauthorized", "results": {}}

        # Get the associated audio file
        audio_file = db.query(AudioFile).filter(
            AudioFile.id == story.audio_id
        ).first()

        # Store story details for response before deletion
        story_details = {
            "story_id": story.id,
            "title": story.title,
            "subtitle": story.subtitle,
            "created_at": story.created_at.isoformat(),
            "updated_at": story.updated_at.isoformat()
        }

        if audio_file:
            story_details["audio_id"] = audio_file.audio_id
            story_details["audio_file_name"] = audio_file.file_name

        try:
            # Delete any associated scene creations that reference this story
            db.query(SceneCreation).filter(
                SceneCreation.audio_id == story.audio_id,
                SceneCreation.user_id == user_id
            ).delete()

            # Delete the story only (do NOT delete audio file or transcription)
            db.delete(story)
            db.commit()
            logger.info(f"Successfully deleted finished story {story_id} for user {user_id}")

            return {
                "status": "1",
                "message": "Finished story deleted successfully",
                "results": {
                    "deleted_story": story_details,
                    "deletion_time": datetime.now(timezone.utc).isoformat()
                }
            }

        except Exception as e:
            # Rollback transaction on error
            db.rollback()
            logger.error(f"Database error while deleting finished story: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error deleting finished story: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error deleting finished story: {str(e)}", "results": {}}

@app.post("/delete-multiple-finished-stories", tags=["Finish Story Section"])
async def delete_multiple_finished_stories(
    story_ids: str = Form(...),  # Comma-separated list of story IDs
    db: Session = Depends(get_db)
):
    try:
        # Parse and validate story IDs
        try:
            story_id_list = [int(id.strip()) for id in story_ids.split(',') if id.strip()]
            if not story_id_list:
                return {"status": "0", "message": "No valid story IDs provided", "results": {}}
        except ValueError:
            return {"status": "0", "message": "Invalid story ID format", "results": {}}

        # Get all stories
        stories = db.query(FinishedStory).filter(
            FinishedStory.id.in_(story_id_list)
        ).all()

        if not stories:
            return {"status": "0", "message": "No stories found", "results": {}}

        # Track stories that will be deleted
        deleted_stories = []
        audio_files_to_check = set()
        audio_file_story_counts = {}

        # Prepare story details and collect audio file IDs
        for story in stories:
            story_details = {
                "story_id": story.id,
                "title": story.title,
                "subtitle": story.subtitle,
                "created_at": story.created_at.isoformat(),
                "updated_at": story.updated_at.isoformat(),
                "audio_id": None,
                "audio_file_name": None,
                "audio_file_deleted": False
            }

            # Get associated audio file
            audio_file = db.query(AudioFile).filter(
                AudioFile.id == story.audio_id
            ).first()

            if audio_file:
                story_details["audio_id"] = audio_file.audio_id
                story_details["audio_file_name"] = audio_file.file_name
                audio_files_to_check.add(audio_file.id)
                audio_file_story_counts[audio_file.id] = audio_file_story_counts.get(audio_file.id, 0) + 1

            deleted_stories.append(story_details)

        try:
            # Delete associated scene creations for all stories
            for story in stories:
                db.query(SceneCreation).filter(
                    SceneCreation.audio_id == story.audio_id
                ).delete()

            # Delete all stories
            for story in stories:
                db.delete(story)

            # Check each audio file to see if it should be deleted
            for audio_file_id in audio_files_to_check:
                # Get total stories for this audio file
                total_stories = db.query(FinishedStory).filter(
                    FinishedStory.audio_id == audio_file_id
                ).count()

                # If this deletion will remove all stories for this audio file
                if total_stories <= audio_file_story_counts[audio_file_id]:
                    audio_file = db.query(AudioFile).filter(
                        AudioFile.id == audio_file_id
                    ).first()

                    if audio_file and not audio_file.is_combined:
                        # Delete transcription
                        db.query(AudioTranscription).filter(
                            AudioTranscription.audio_file_id == audio_file.id
                        ).delete()

                        # Delete physical audio file if it exists
                        file_path = AUDIO_UPLOAD_DIR / audio_file.file_name
                        if file_path.exists():
                            try:
                                file_path.unlink()
                                logger.info(f"Deleted physical audio file: {file_path}")
                            except Exception as e:
                                logger.error(f"Error deleting physical audio file: {str(e)}")
                                logger.error(traceback.format_exc())

                        # Delete audio file record
                        db.delete(audio_file)

                        # Update story details to reflect audio file deletion
                        for story_detail in deleted_stories:
                            if story_detail["audio_id"] == audio_file.audio_id:
                                story_detail["audio_file_deleted"] = True

            # Commit the transaction
            db.commit()
            logger.info(f"Successfully deleted {len(stories)} finished stories")

            return {
                "status": "1",
                "message": f"Successfully deleted {len(stories)} finished stories",
                "results": {
                    "total_deleted": len(stories),
                    "deleted_stories": deleted_stories,
                    "deletion_time": datetime.now(timezone.utc).isoformat()
                }
            }

        except Exception as e:
            # Rollback transaction on error
            db.rollback()
            logger.error(f"Database error while deleting multiple finished stories: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error deleting multiple finished stories: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error deleting multiple finished stories: {str(e)}", "results": {}}

@app.post("/delete-multiple-audios", tags=["Audio Section"])
async def delete_multiple_audios(
    user_id: int = Form(...),
    audio_ids: str = Form(...),  # Comma-separated list of audio IDs
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Parse and validate audio IDs
        try:
            audio_id_list = [id.strip() for id in audio_ids.split(',') if id.strip()]
            if not audio_id_list:
                return {"status": "0", "message": "No valid audio IDs provided", "results": {}}
        except ValueError:
            return {"status": "0", "message": "Invalid audio ID format", "results": {}}

        # Get all audio files and verify ownership
        audio_files = db.query(AudioFile).filter(
            AudioFile.audio_id.in_(audio_id_list),
            AudioFile.user_id == user_id
        ).all()

        if not audio_files:
            return {"status": "0", "message": "No audio files found or unauthorized", "results": {}}

        # Track audio files that will be deleted
        deleted_audios = []
        audio_file_ids = [audio.id for audio in audio_files]

        try:
            # Delete associated records for all audio files
            # Delete transcription drafts
         

            # Delete transcriptions
            db.query(AudioTranscription).filter(
                AudioTranscription.audio_file_id.in_(audio_file_ids)
            ).delete()

            # Delete finished stories
            db.query(FinishedStory).filter(
                FinishedStory.audio_id.in_(audio_file_ids)
            ).delete()

            # Delete scene creations
            db.query(SceneCreation).filter(
                SceneCreation.audio_id.in_(audio_file_ids)
            ).delete()

            # Delete physical files and prepare response data
            for audio_file in audio_files:
                audio_details = {
                    "audio_id": audio_file.audio_id,
                    "file_name": audio_file.file_name,
                    "created_at": audio_file.created_at.isoformat(),
                    "is_combined": audio_file.is_combined,
                    "physical_file_deleted": False
                }

                # Delete physical file if it exists
                file_path = AUDIO_UPLOAD_DIR / audio_file.file_name
                if file_path.exists():
                    try:
                        file_path.unlink()
                        audio_details["physical_file_deleted"] = True
                        logger.info(f"Deleted physical audio file: {file_path}")
                    except Exception as e:
                        logger.error(f"Error deleting physical file {file_path}: {str(e)}")
                        logger.error(traceback.format_exc())

                deleted_audios.append(audio_details)

            # Delete audio file records
            for audio_file in audio_files:
                db.delete(audio_file)

            # Commit the transaction
            db.commit()
            logger.info(f"Successfully deleted {len(audio_files)} audio files for user {user_id}")

            return {
                "status": "1",
                "message": f"Successfully deleted {len(audio_files)} audio files",
                "results": {
                    "total_deleted": len(audio_files),
                    "deleted_audios": deleted_audios,
                    "deletion_time": datetime.now(timezone.utc).isoformat()
                }
            }

        except Exception as e:
            # Rollback transaction on error
            db.rollback()
            logger.error(f"Database error while deleting multiple audio files: {str(e)}")
            logger.error(traceback.format_exc())
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}

    except Exception as e:
        logger.error(f"Error deleting multiple audio files: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error deleting multiple audio files: {str(e)}", "results": {}}

@app.post("/update-story-title", tags=["Finish Story Section"])
async def update_story_title(
    user_id: int = Form(...),
    story_id: int = Form(...),
    title: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}
        # Validate title
        if not title.strip():
            return {"status": "0", "message": "Title cannot be empty", "results": {}}
        # Get the story and verify ownership
        story = db.query(FinishedStory).filter(
            FinishedStory.id == story_id,
            FinishedStory.user_id == user_id
        ).first()
        if not story:
            return {"status": "0", "message": "Story not found or unauthorized", "results": {}}
        old_title = story.title
        story.title = title.strip()
        story.updated_at = datetime.now(timezone.utc)
        try:
            db.commit()
            return {
                "status": "1",
                "message": "Story title updated successfully",
                "results": {
                    "story_id": story.id,
                    "old_title": old_title,
                    "new_title": title.strip(),
                    "updated_at": story.updated_at.isoformat()
                }
            }
        except Exception as e:
            db.rollback()
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}
    except Exception as e:
        return {"status": "0", "message": f"Error updating story title: {str(e)}", "results": {}}

@app.post("/add-story-title", tags=["Finish Story Section"])
async def add_story_title(
    user_id: int = Form(...),
    story_id: int = Form(...),
    title: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Input validation
        if not title or not title.strip():
            return {"status": "0", "message": "Title cannot be empty", "results": {}}
        
        if len(title.strip()) > 255:
            return {"status": "0", "message": "Title length cannot exceed 255 characters", "results": {}}

        # Verify user exists and is active
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}
        if not user.is_active:
            return {"status": "0", "message": "User account is inactive", "results": {}}

        # Get the finished story with proper relationship loading
        story = db.query(FinishedStory).filter(
            FinishedStory.id == story_id,
            FinishedStory.user_id == user_id
        ).first()

        if not story:
            return {"status": "0", "message": "Story not found or does not belong to user", "results": {}}

        # Check if story has required fields
        if not story.transcription or not story.screenplay:
            return {"status": "0", "message": "Story is incomplete and cannot be updated", "results": {}}

        # Update the title with proper validation
        try:
            story.title = title.strip()
            story.updated_at = datetime.utcnow()  # Update the timestamp
            db.commit()
        except Exception as db_error:
            db.rollback()
            logger.error(f"Database error while updating story title: {str(db_error)}")
            return {"status": "0", "message": "Error updating story in database", "results": {}}

        # Verify the update was successful
        updated_story = db.query(FinishedStory).filter(
            FinishedStory.id == story_id,
            FinishedStory.title == title.strip()
        ).first()

        if not updated_story:
            return {"status": "0", "message": "Failed to verify title update", "results": {}}

        return {
            "status": "1",
            "message": "Story title added successfully",
            "results": {
                "story_id": story.id,
                "title": story.title,
                "updated_at": story.updated_at.isoformat()
            }
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error adding story title: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error adding story title: {str(e)}", "results": {}}

@app.post("/update-fcm-token", tags=["User Section"])
async def update_fcm_token(
    user_id: int = Form(...),
    fcm_token: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Verify user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Update FCM token
        user.fcm_token = fcm_token
        db.commit()

        return {
            "status": "1",
            "message": "FCM token updated successfully",
            "results": {
                "user_id": user.id,
                "user_name": user.user_name,
                "fcm_token": user.fcm_token
            }
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error updating FCM token: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error updating FCM token: {str(e)}", "results": {}}

# Initialize Firebase Admin SDK
cred = credentials.Certificate({
    "type": "service_account",
    "project_id": os.getenv("FIREBASE_PROJECT_ID", "michelangelo-30097"),
    "private_key_id": os.getenv("FIREBASE_PRIVATE_KEY_ID", "e9fb6ff8b9dd4fbde673bb8d2e29d87e48e92c5e"),
    "private_key": os.getenv("FIREBASE_PRIVATE_KEY", "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQDhZfUc/Kj0BDij\nQa7dfgkbw3GKy19xCAss9O9z0fYH0IrvqT/q1te2aFi2n1tTooeur51MDJwurH1D\n069wxCWde2ME/iw9vEQU9zbQhgB2CEntOnkHhD8+xsYXLNykS0v/iSffZ9zkfo1Z\nigD0NrBONkUJz9PS9BXNhsrFHJm0nTqeIAfjWUoGwmb4j8oyONUDvwwq19kGREe6\nH2SfJ8hBDM+aGmTH9dklNKuO9u+sSLYPuqMAMnbA28+UHb0wqdDHNd2ef7P45kNW\ngBYJx34naaKr3xQgto9+q7z0VdYREzgz0StMe1ha6fD9w7rZTC7+QlPqxVhPsTxY\nTRNTVNmXAgMBAAECggEAMNyIYUtIWPWdTY7MmIlc8h7RO1RREVC8E3fZfNMUMad8\npu2axI7kXk+Kg7RR+PRv02eQgs7tAJU15oE6NAjhWp1H3uo2rv9kBuN8h4G1EeFE\nHWAiooWBrFss0BNSlW8ZP4D9GsoKMaJZhAKNqGM+nwXWu4TJF58AJvjEdix4CZXv\nsZwg2bzqIFIM8In4E/J/f8DcvuT6rhGFUCjGp0JCCVoPh+CMe3v+BJp1haChaWDk\nbz6vvuV8hnBVy03TiW9a4Q/U/qgPW/vTKTmPVIHBIXBsvOHu08ow2pZ4iY9E0Drh\nTmsrUWzW7QExeynqcq08uVy4fvalrxjrhJ9ZDFLluQKBgQD+N4dpGdN1LQiuPFic\nwejWxMlRa//Yrp3U5h1M5LKje7YGJ7UiL+fG8v47QEmWgSQWdwMzycO2FNfE4niP\n2tlD6Jmo7PKk7KMEa0CJuvVf0mtRB8Wb1etnBqWcD0mHWAQG+29BsKP3LJPslvsj\nHh60ZYDhRnjsmJXDQh1L/M9XmwKBgQDi+q6POI/VqDkq1zpkTxexXwJ6Zyq3sBE0\nuLB3/JulQWHMfkTRpgLoeIPrXAbU1bCsNSPI2RtHmgj5kGgO/GxEbK3vkBH4AB1G\nyt9jHVaaUbjQubqDc3sWOCPEmXFRIORZy1bV3e7oDuPkbckxv9URrXhGKGnRCtUB\nqb+9nQzLtQKBgD4qIgjHcfgjbQ3+X8TlfiSWtowcltHL0XiwVNXqzuw/YkGbECYu\nBMWXwieHDveo2MRNkhDl89/gtOrGXqj+4UZD6N9wId3GqA56k6uadkpaUDfeaKo0\n432sGG9TJa3dDg8PCSPNKCtXUUz3lq39vZBridqMuyFQJr86uaNNTP6lAoGAbPRO\nhLtu9+2ne3QTOIFq6x6jTuRk8gXXTIp3UzFz+VC4RHQ8TrK05KitEnZ7ZQEqrI9Z\nnRjyal17f2idOsxaoEHXAI8UwQo1A31w2+ACaVNfNvpgmKb/Z7wNF1tctMfoNV5R\nUZoWC1jSdh1pHbNq8PBnMq5FlS3w77pvKvLPaJ0CgYEAo8b5ziUe/7jQ/2SbOwFC\n/P+WYGBHt+CWUOyTxjLVG8Wk9EVfDTCkkyFzHv3QRPrwPDrWq/t9hXJz7+wtJGi2\ns8cTzJmUlB0trlPvmB01ODo/67vfNxZsTj4hSZRexJBZgBuG49TrqOi9R1PDDrws\nTxlRZMXe6DIU6QBrrWsluEg=\n-----END PRIVATE KEY-----\n"),
    "client_email": os.getenv("FIREBASE_CLIENT_EMAIL", "firebase-adminsdk-fbsvc@michelangelo-30097.iam.gserviceaccount.com"),
    "client_id": os.getenv("FIREBASE_CLIENT_ID", "113747717021706559652"),
    "auth_uri": os.getenv("FIREBASE_AUTH_URI", "https://accounts.google.com/o/oauth2/auth"),
    "token_uri": os.getenv("FIREBASE_TOKEN_URI", "https://oauth2.googleapis.com/token"),
    "auth_provider_x509_cert_url": os.getenv("FIREBASE_AUTH_PROVIDER_X509_CERT_URL", "https://www.googleapis.com/oauth2/v1/certs"),
    "client_x509_cert_url": os.getenv("FIREBASE_CLIENT_X509_CERT_URL", "https://www.googleapis.com/robot/v1/metadata/x509/firebase-adminsdk-fbsvc%40michelangelo-30097.iam.gserviceaccount.com"),
    "universe_domain": os.getenv("FIREBASE_UNIVERSE_DOMAIN", "googleapis.com")
})

firebase_admin.initialize_app(cred)

def send_notification(token, title, body, data=None):
    """
    Send a push notification to a specific device
    """
    try:
        message = messaging.Message(
            notification=messaging.Notification(
                title=title,
                body=body
            ),
            data=data or {},
            token=token
        )
        response = messaging.send(message)
        return {"status": "1", "message": "Notification sent successfully", "response": response}
    except Exception as e:
        return {"status": "0", "message": f"Error sending notification: {str(e)}"}

def send_multicast_notification(tokens, title, body, data=None):
    """
    Send push notifications to multiple devices
    """
    try:
        message = messaging.MulticastMessage(
            notification=messaging.Notification(
                title=title,
                body=body
            ),
            data=data or {},
            tokens=tokens
        )
        response = messaging.send_multicast(message)
        return {
            "status": "1", 
            "message": "Notifications sent successfully",
            "success_count": response.success_count,
            "failure_count": response.failure_count
        }
    except Exception as e:
        return {"status": "0", "message": f"Error sending notifications: {str(e)}"}

# Add this after your existing imports
def run_migrations():
    try:
        # Create engine
        engine = create_engine(DATABASE_URL)
        
        # Check if fcm_token column exists
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='users' AND column_name='fcm_token'
            """))
            column_exists = result.fetchone() is not None

        # If column doesn't exist, add it
        if not column_exists:
            with engine.connect() as conn:
                conn.execute(text("""
                    ALTER TABLE users 
                    ADD COLUMN fcm_token VARCHAR(255)
                """))
                conn.commit()
            logger.info("Added fcm_token column to users table")
        else:
            logger.info("fcm_token column already exists")

        # Check if original_audio_ids column exists in audio_files table
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='audio_files' AND column_name='original_audio_ids'
            """))
            original_audio_ids_exists = result.fetchone() is not None

        # If column doesn't exist, add it
        if not original_audio_ids_exists:
            with engine.connect() as conn:
                conn.execute(text("""
                    ALTER TABLE audio_files 
                    ADD COLUMN original_audio_ids VARCHAR(255)
                """))
                # Update existing combined audio files
                conn.execute(text("""
                    UPDATE audio_files 
                    SET original_audio_ids = NULL 
                    WHERE is_combined = true
                """))
                conn.commit()
            logger.info("Added original_audio_ids column to audio_files table")
        else:
            logger.info("original_audio_ids column already exists")

        # Check if new_title column exists in audio_files table
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='audio_files' AND column_name='new_title'
            """))
            new_title_exists = result.fetchone() is not None
        # If column doesn't exist, add it
        if not new_title_exists:
            with engine.connect() as conn:
                conn.execute(text("""
                    ALTER TABLE audio_files 
                    ADD COLUMN new_title VARCHAR(255)
                """))
                conn.commit()
            logger.info("Added new_title column to audio_files table")
        else:
            logger.info("new_title column already exists")

    except Exception as e:
        logger.error(f"Error running migrations: {str(e)}")
        logger.error(traceback.format_exc())
        raise

@app.on_event("startup")
async def startup_event():
    try:
        # Run migrations
        run_migrations()
        
        # Start the cleanup task
        asyncio.create_task(cleanup_expired_combined_audio())
    except Exception as e:
        logger.error(f"Error during startup: {str(e)}")
        logger.error(traceback.format_exc())
        raise

def send_notification_to_user(user_id: int, title: str, body: str, data: dict = None, db: Session = None):
    """
    Send notification to a specific user directly from backend code
    """
    try:
        if db is None:
            db = next(get_db())
            
        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.fcm_token:
            logger.warning(f"User {user_id} not found or has no FCM token")
            return False

        # Send notification
        result = send_notification(user.fcm_token, title, body, data)
        return result["status"] == "1"

    except Exception as e:
        logger.error(f"Error sending notification to user {user_id}: {str(e)}")
        logger.error(traceback.format_exc())
        return False

def send_notification_to_all_users(title: str, body: str, data: dict = None, db: Session = None):
    """
    Send notification to all users with FCM tokens
    """
    try:
        if db is None:
            db = next(get_db())
            
        # Get all users with FCM tokens
        users = db.query(User).filter(
            User.is_active == True,
            User.fcm_token.isnot(None)
        ).all()
        
        tokens = [user.fcm_token for user in users if user.fcm_token]
        
        if not tokens:
            logger.warning("No users with FCM tokens found")
            return False

        # Send multicast notification
        result = send_multicast_notification(tokens, title, body, data)
        return result["status"] == "1"

    except Exception as e:
        logger.error(f"Error sending notifications to all users: {str(e)}")
        logger.error(traceback.format_exc())
        return False

def send_notification_to_admin(title: str, body: str, data: dict = None, db: Session = None):
    """
    Send notification to all admin users
    """
    try:
        if db is None:
            db = next(get_db())
            
        # Get all admin users with FCM tokens
        admins = db.query(User).filter(
            User.is_active == True,
            User.is_admin == True,
            User.fcm_token.isnot(None)
        ).all()
        
        tokens = [admin.fcm_token for admin in admins if admin.fcm_token]
        
        if not tokens:
            logger.warning("No admin users with FCM tokens found")
            return False

        # Send multicast notification
        result = send_multicast_notification(tokens, title, body, data)
        return result["status"] == "1"

    except Exception as e:
        logger.error(f"Error sending notifications to admins: {str(e)}")
        logger.error(traceback.format_exc())
        return False

# Example usage in other functions:
# @app.post("/some-endpoint")
# async def some_endpoint(user_id: int = Form(...), db: Session = Depends(get_db)):
#     try:
#         # Your existing code here...

#         # Send notification to specific user
#         send_notification_to_user(
#             user_id=user_id,
#             title="Action Completed",
#             body="Your request has been processed",
#             data={"type": "action_complete", "id": "123"}
#         )

#         # Or send to all users
#         send_notification_to_all_users(
#             title="System Update",
#             body="New features available!",
#             data={"type": "update", "version": "1.0.0"}
#         )

#         # Or send to admins only
#         send_notification_to_admin(
#             title="Admin Alert",
#             body="New user registration",
#             data={"type": "admin_alert", "action": "new_user"}
#         )

#         return {"status": "1", "message": "Success", "results": {}}

#     except Exception as e:
#         logger.error(f"Error in endpoint: {str(e)}")
#         return {"status": "0", "message": str(e), "results": {}}

@app.post("/test-notification", tags=["Notification Section"])
async def test_notification(
    user_id: int = Form(...),
    title: str = Form("Test Notification"),
    body: str = Form("This is a test notification"),
    db: Session = Depends(get_db)
):
    try:
        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        if not user.fcm_token:
            return {"status": "0", "message": "User has no FCM token", "results": {}}

        # Create notification record
        notification = Notification(
            user_id=user_id,
            title=title,
            body=body,
            status="pending"
        )
        db.add(notification)
        db.commit()

        # Send notification
        success = send_notification(user.fcm_token, title, body)
        
        # Update notification status
        notification.status = "sent" if success else "failed"
        db.commit()
        
        if success:
            return {
                "status": "1",
                "message": "Test notification sent successfully",
                "results": {
                    "user_id": user.id,
                    "user_name": user.user_name,
                    "title": title,
                    "body": body,
                    "notification_id": notification.id
                }
            }
        else:
            return {"status": "0", "message": "Failed to send notification", "results": {}}

    except Exception as e:
        logger.error(f"Error sending test notification: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error sending test notification: {str(e)}", "results": {}}

@app.post("/subscription-plans", tags=["Subscription Section"])
async def get_subscription_plans():
    try:
        plans = {
            "monthly": {
                "price": 10,
                "interval": "monthly",
                "features": [
                    "Unlimited recording + AI formatting",
                    "Speak and transcribe without any limits",
                    "Instant screenplay formatting",
                    "Export to PDF and FDX"
                ]
            },
            "yearly": {
                "price": 100,
                "interval": "yearly",
                "features": [
                    "All monthly features",
                    "Priority support",
                    "Best Value-Pay once, save all year"
                ]
            }
        }

        return {
            "status": "success",
            "plans": plans
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/all-notifications", tags=["Notification Section"])
async def get_all_notifications(db: Session = Depends(get_db)):
    try:
        # Get all notifications with user information
        notifications = db.query(Notification).order_by(Notification.sent_at.desc()).all()
        
        notification_list = []
        for notification in notifications:
            notification_list.append({
                "id": notification.id,
                "user_id": notification.user_id,
                "user_name": notification.user.user_name if notification.user else "Unknown",
                "title": notification.title,
                "body": notification.body,
                "sent_at": notification.sent_at,
                "status": notification.status
            })

        return {
            "status": "success",
            "total_notifications": len(notification_list),
            "notifications": notification_list
        }

    except Exception as e:
        logger.error(f"Error fetching notifications: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/resend-otp", tags=["User Section"])
async def resend_otp(
    email: str = Form(...)):
    try:
        # Check if there is a pending registration for this email
        reg = pending_registrations.get(email)
        if not reg:
            return {"status": "0", "message": "No pending registration found for this email. Please register first.", "result": {}}
        # Generate a new OTP and update the pending registration
        otp = str(random.randint(100000, 999999))
        otp_expiration = datetime.utcnow() + timedelta(minutes=10)
        reg["otp"] = otp
        reg["otp_expiration"] = otp_expiration
        pending_registrations[email] = reg
        # Send OTP to email
        body_html = f'''
          <h2 style="color:#232b44;">Verify Your Email</h2>
          <p style="font-size:1.1em;">You requested a new OTP for Michelangelo registration.</p>
          <p style="font-size:1.1em;">Your new OTP is:</p>
          <div style="font-size:2em; font-weight:bold; color:#232b44; margin: 16px 0;">{otp}</div>
          <p style="color:#888;">This OTP will expire in 10 minutes.</p>
        '''
        send_email(
            to_email=email,
            subject="Your Michelangelo Email Verification OTP (Resent)",
            body=body_html
        )
        logger.info(f"Resent OTP to {email} for registration")
        return {
            "status": "1",
            "message": "A new OTP has been sent to your email.",
            "result": {"email": email}
        }
    except Exception as e:
        logger.error(f"Error resending OTP: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Internal server error: {str(e)}", "result": {}}

@app.post("/download-audio", tags=["Audio Section"])
async def download_audio(
    user_id: int = Form(...),
    audio_id: int = Form(...),
    format: Literal["pdf", "txt", "fdx"] = Form("pdf"),
    db: Session = Depends(get_db)
):
    try:
        # Validate user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "0", "message": "User not found", "results": {}}

        # Get audio file and verify ownership
        audio_file = db.query(AudioFile).filter(
            AudioFile.audio_id == str(audio_id),
            AudioFile.user_id == user_id
        ).first()
        if not audio_file:
            return {"status": "0", "message": "Audio file not found or unauthorized", "results": {}}

        # Get transcription data
        transcription_data = db.query(AudioTranscription).filter(
            AudioTranscription.audio_file_id == audio_file.id
        ).first()
        if not transcription_data or not transcription_data.transcription:
            return {"status": "0", "message": "No transcription found for this audio file", "results": {}}

        # Prepare data for export
        title = audio_file.new_title or audio_file.file_name or f"Audio_{audio_file.audio_id}"
        story_data = {
            "title": title,
            "subtitle": None,
            "transcription": transcription_data.transcription,
            "screenplay": transcription_data.screenplay or ""
        }

        # Generate file content
        if format == "pdf":
            content = create_pdf(story_data)
            filename = f"{title.replace(' ', '_')}.pdf"
            media_type = "application/pdf"
        elif format == "txt":
            content = create_txt(story_data)
            filename = f"{title.replace(' ', '_')}.txt"
            media_type = "text/plain"
        else:  # fdx
            content = create_fdx(story_data)
            filename = f"{title.replace(' ', '_')}.fdx"
            media_type = "application/xml"

        # Return as streaming response
        if format == "pdf":
            return StreamingResponse(
                io.BytesIO(content),
                media_type=media_type,
                headers={"Content-Disposition": f"attachment; filename={filename}"}
            )
        else:
            return StreamingResponse(
                io.StringIO(content),
                media_type=media_type,
                headers={"Content-Disposition": f"attachment; filename={filename}"}
            )
    except Exception as e:
        logger.error(f"Error downloading audio: {str(e)}")
        logger.error(traceback.format_exc())
        return {"status": "0", "message": f"Error downloading audio: {str(e)}", "results": {}}

# Stripe configuration
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "sk_test_51RlrDl3aRuDToStXmG52fODgaiJApyhSaU9yRP3lzsHzEGMTLqhAuWG88zJwYBqXnu5pMzgiFPsgUiIcmYvAUsy300UQDv54jp")
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY", "pk_test_51RlrDl3aRuDToStXUPEGRQ1hmNL6iHJ6J5XLA2JMj0UC6HubB7vZmDSoN46H4O3oaGPvvA7phBrGPpmVHOeuY60200MOS6rdLW")
stripe.api_key = STRIPE_SECRET_KEY

@app.post("/create-payment-intent", tags=["Payment Section"])
async def create_payment_intent(amount: int = Form(...), currency: str = Form("usd")):
    try:
        # Amount should be in cents (e.g., $10.00 = 1000)
        intent = stripe.PaymentIntent.create(
            amount=amount,
            currency=currency,
            payment_method_types=["card"],
        )
        return {"clientSecret": intent["client_secret"]}
    except Exception as e:
        logger.error(f"Stripe error: {str(e)}")
        return JSONResponse(status_code=400, content={"error": str(e)})

@app.post("/confirm-payment", tags=["Payment Section"])
async def confirm_payment(payment_intent_id: str = Form(...)):
    try:
        # Retrieve the PaymentIntent to check its status
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        # If status is requires_confirmation, confirm it
        if intent['status'] == 'requires_confirmation':
            intent = stripe.PaymentIntent.confirm(payment_intent_id)
        return {"status": intent["status"], "paymentIntent": intent}
    except Exception as e:
        logger.error(f"Stripe error: {str(e)}")
        return JSONResponse(status_code=400, content={"error": str(e)})

@app.post("/stripe-webhook", tags=["Payment Section"])
async def stripe_webhook(request: Request, payload: dict = Body(None)):
    try:
        payload_bytes = await request.body()
        sig_header = request.headers.get("stripe-signature")
        endpoint_secret = None  # Set your webhook secret if you use one
        event = None
        if endpoint_secret:
            event = stripe.Webhook.construct_event(
                payload_bytes, sig_header, endpoint_secret
            )
        else:
            # For test mode, just parse the JSON
            event = json.loads(payload_bytes)
        logger.info(f"Received Stripe event: {event.get('type')}")
        # Handle the event
        if event["type"] == "payment_intent.succeeded":
            payment_intent = event["data"]["object"]
            logger.info(f"PaymentIntent was successful: {payment_intent['id']}")
            # You can update your database here
        elif event["type"] == "payment_intent.payment_failed":
            payment_intent = event["data"]["object"]
            logger.warning(f"PaymentIntent failed: {payment_intent['id']}")
        # ... handle other event types as needed
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        return JSONResponse(status_code=400, content={"error": str(e)})

# Payment model
class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    payment_intent_id = Column(String(255), unique=True, nullable=False)
    amount = Column(Integer, nullable=False)
    currency = Column(String(10), nullable=False)
    status = Column(String(50), nullable=False)
    created = Column(DateTime, nullable=False)
    receipt_url = Column(String(255), nullable=True)
    subscription_type = Column(String(50), nullable=True)
    payment_method = Column(String(100), nullable=True)
    stripe_customer_id = Column(String(255), nullable=True)
    subscription_id = Column(String(255), nullable=True)
    user = relationship("User")

# Create the payments table if it doesn't exist
try:
    Payment.__table__.create(bind=engine, checkfirst=True)
except Exception as e:
    logger.error(f"Error creating payments table: {str(e)}")

@app.post("/api/payments/create", tags=["Payment Section"])
async def create_payment_record(
    user_id: int = Form(...),
    payment_intent_id: str = Form(...),
    amount: int = Form(...),
    currency: str = Form(...),
    status: str = Form(...),
    created: str = Form(...),
    receipt_url: str = Form(None),  # Make optional
    subscription_type: str = Form(...),
    payment_method: str = Form(...),
    stripe_customer_id: Optional[str] = Form(None),
    subscription_id: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    # Check if user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return {"status": "error", "message": f"User with id {user_id} does not exist."}
    # Parse created date
    try:
        created_dt = datetime.fromisoformat(created)
    except Exception:
        created_dt = datetime.utcnow()
    # Check if payment already exists
    payment = db.query(Payment).filter(Payment.payment_intent_id == payment_intent_id).first()
    if payment:
        payment.amount = amount
        payment.currency = currency
        payment.status = status
        payment.created = created_dt
        payment.receipt_url = receipt_url
        payment.subscription_type = subscription_type
        payment.payment_method = payment_method
        payment.stripe_customer_id = stripe_customer_id
        payment.subscription_id = subscription_id
    else:
        payment = Payment(
            user_id=user_id,
            payment_intent_id=payment_intent_id,
            amount=amount,
            currency=currency,
            status=status,
            created=created_dt,
            receipt_url=receipt_url,
            subscription_type=subscription_type,
            payment_method=payment_method,
            stripe_customer_id=stripe_customer_id,
            subscription_id=subscription_id
        )
        db.add(payment)
    db.commit()
    db.refresh(payment)
    return {"status": "success", "payment": {
        "id": payment.id,
        "user_id": payment.user_id,
        "payment_intent_id": payment.payment_intent_id,
        "amount": payment.amount,
        "currency": payment.currency,
        "status": payment.status,
        "created": payment.created.isoformat() if payment.created else None,
        "receipt_url": payment.receipt_url,
        "subscription_type": payment.subscription_type,
        "payment_method": payment.payment_method,
        "stripe_customer_id": payment.stripe_customer_id,
        "subscription_id": payment.subscription_id
    }}

@app.get("/api/payments/all", tags=["Payment Section"])
async def get_all_payments(user_id: int = Query(None), db: Session = Depends(get_db)):
    if user_id is not None:
        payments = db.query(Payment).filter(Payment.user_id == user_id).all()
    else:
        payments = db.query(Payment).all()
    results = []
    for payment in payments:
        results.append({
            "id": payment.id,
            "user_id": payment.user_id,
            "payment_intent_id": payment.payment_intent_id,
            "amount": payment.amount,
            "currency": payment.currency,
            "status": payment.status,
            "created": payment.created.isoformat() if payment.created else None,
            "receipt_url": payment.receipt_url,
            "subscription_type": payment.subscription_type,
            "payment_method": payment.payment_method,
            "stripe_customer_id": payment.stripe_customer_id,
            "subscription_id": payment.subscription_id
        })
    return {"status": "success", "payments": results}

@app.post("/update-audio-title", tags=["Audio Section"])
async def update_audio_title(
    audio_id: int = Form(...),
    title: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Validate title
        if not title.strip():
            return {"status": "0", "message": "Title cannot be empty", "results": {}}

        # Get audio file info
        audio_file = db.query(AudioFile).filter(
            AudioFile.audio_id == str(audio_id)
        ).first()
        if not audio_file:
            return {"status": "0", "message": "Audio file not found", "results": {}}

        # Update the new_title field
        audio_file.new_title = title.strip()
        audio_file.updated_at = datetime.now(timezone.utc) if hasattr(audio_file, 'updated_at') else None
        try:
            db.commit()
            return {
                "status": "1",
                "message": "Audio title updated successfully",
                "results": {
                    "audio_id": audio_id,
                    "new_title": title.strip()
                }
            }
        except Exception as e:
            db.rollback()
            return {"status": "0", "message": f"Database error: {str(e)}", "results": {}}
    except Exception as e:
        return {"status": "0", "message": f"Error updating audio title: {str(e)}", "results": {}}

if __name__ == "__main__":
    try:
        import uvicorn
        logger.info("Starting uvicorn server...")
        uvicorn.run(
            "app:app",
            host=os.getenv("HOST", "0.0.0.0"),
            port=int(os.getenv("PORT", "8002")),
            root_path=os.getenv("ROOT_PATH", "/michelanglo"),
            log_level="info",
            access_log=True,
            workers=1  
        )
    except Exception as e:
        logger.error(f"Application startup error: {str(e)}")
        logger.error(traceback.format_exc())
        raise
EOF