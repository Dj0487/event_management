# main.py
from fastapi import FastAPI, Request, Form, HTTPException, Depends, status
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
from datetime import datetime, timedelta
import hashlib
import secrets
from jose import JWTError, jwt

app = FastAPI(title="Event Management System", description="A system to manage and discover events")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# JWT settings
SECRET_KEY = secrets.token_urlsafe(32)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Database connection
def get_db():
    conn = sqlite3.connect('events.db')
    conn.row_factory = sqlite3.Row
    return conn

# Pydantic models
class Event(BaseModel):
    id: Optional[int] = None
    name: str
    description: str
    date: str
    time: str
    location: str
    region: str
    category: str
    organizer: str
    image_url: Optional[str] = None

class User(BaseModel):
    id: Optional[int] = None
    name: str
    email: str
    region: str
    password: str

class LoginData(BaseModel):
    email: str
    password: str

class WishlistItem(BaseModel):
    user_id: int
    event_id: int

class Reminder(BaseModel):
    user_id: int
    event_id: int
    reminder_time: str

# Helper functions
def get_user_by_email(db, email: str):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    return cursor.fetchone()

def verify_password(plain_password, hashed_password):
    # In a real app, use a proper password hashing library like bcrypt
    return hashlib.md5(plain_password.encode()).hexdigest() == hashed_password

def get_password_hash(password):
    # In a real app, use a proper password hashing library like bcrypt
    return hashlib.md5(password.encode()).hexdigest()

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        return None
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            return None
    except JWTError:
        return None
    
    db = get_db()
    user = get_user_by_email(db, email)
    db.close()
    
    return user

# Routes
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    db = get_db()
    cursor = db.cursor()
    
    # Get upcoming events (next 30 days)
    today = datetime.now().strftime("%Y-%m-%d")
    thirty_days_later = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
    
    cursor.execute('''
    SELECT * FROM events 
    WHERE date BETWEEN ? AND ?
    ORDER BY date ASC
    LIMIT 6
    ''', (today, thirty_days_later))
    
    upcoming_events = cursor.fetchall()
    
    # Get all regions for filter
    cursor.execute("SELECT DISTINCT region FROM events ORDER BY region")
    regions = [row[0] for row in cursor.fetchall()]
    
    db.close()
    
    # Get current user if logged in
    current_user = await get_current_user(request)
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "events": upcoming_events,
        "regions": regions,
        "user": current_user
    })

@app.get("/events", response_class=HTMLResponse)
async def events(request: Request, region: Optional[str] = None, category: Optional[str] = None):
    db = get_db()
    cursor = db.cursor()
    
    # Build query
    query = "SELECT * FROM events WHERE 1=1"
    params = []
    
    if region:
        query += " AND region = ?"
        params.append(region)
    
    if category:
        query += " AND category = ?"
        params.append(category)
    
    query += " ORDER BY date ASC"
    
    cursor.execute(query, params)
    events_list = cursor.fetchall()
    
    # Get all regions for filter
    cursor.execute("SELECT DISTINCT region FROM events ORDER BY region")
    regions = [row[0] for row in cursor.fetchall()]
    
    # Get all categories for filter
    cursor.execute("SELECT DISTINCT category FROM events ORDER BY category")
    categories = [row[0] for row in cursor.fetchall()]
    
    db.close()
    
    # Get current user if logged in
    current_user = await get_current_user(request)
    
    return templates.TemplateResponse("events.html", {
        "request": request,
        "events": events_list,
        "regions": regions,
        "categories": categories,
        "selected_region": region,
        "selected_category": category,
        "user": current_user
    })

@app.get("/event/{event_id}", response_class=HTMLResponse)
async def event_detail(request: Request, event_id: int):
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute("SELECT * FROM events WHERE id = ?", (event_id,))
    event = cursor.fetchone()
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    db.close()
    
    # Get current user if logged in
    current_user = await get_current_user(request)
    
    return templates.TemplateResponse("event_detail.html", {
        "request": request,
        "event": event,
        "user": current_user
    })

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login(request: Request, email: str = Form(...), password: str = Form(...)):
    db = get_db()
    user = get_user_by_email(db, email)
    
    if not user or not verify_password(password, user["password"]):
        db.close()
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Incorrect email or password"
        })
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["email"]}, expires_delta=access_token_expires
    )
    
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="access_token", value=access_token, httponly=True)
    
    db.close()
    return response

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register")
async def register(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    region: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...)
):
    if password != confirm_password:
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Passwords do not match"
        })
    
    db = get_db()
    cursor = db.cursor()
    
    # Check if user already exists
    if get_user_by_email(db, email):
        db.close()
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Email already registered"
        })
    
    # Create new user
    hashed_password = get_password_hash(password)
    cursor.execute(
        "INSERT INTO users (name, email, region, password) VALUES (?, ?, ?, ?)",
        (name, email, region, hashed_password)
    )
    db.commit()
    db.close()
    
    # Redirect to login
    return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("access_token")
    return response

@app.get("/wishlist", response_class=HTMLResponse)
async def wishlist(request: Request):
    # Get current user
    current_user = await get_current_user(request)
    
    if not current_user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    
    db = get_db()
    cursor = db.cursor()
    
    # Get wishlist items
    cursor.execute('''
    SELECT e.* FROM events e
    JOIN wishlist w ON e.id = w.event_id
    WHERE w.user_id = ?
    ORDER BY e.date ASC
    ''', (current_user["id"],))
    
    wishlist_events = cursor.fetchall()
    
    db.close()
    
    return templates.TemplateResponse("wishlist.html", {
        "request": request,
        "events": wishlist_events,
        "user": current_user
    })

@app.post("/wishlist/add/{event_id}")
async def add_to_wishlist(request: Request, event_id: int):
    # Get current user
    current_user = await get_current_user(request)
    
    if not current_user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    
    db = get_db()
    cursor = db.cursor()
    
    # Check if event exists
    cursor.execute("SELECT * FROM events WHERE id = ?", (event_id,))
    event = cursor.fetchone()
    
    if not event:
        db.close()
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Add to wishlist (if not already there)
    try:
        cursor.execute(
            "INSERT INTO wishlist (user_id, event_id) VALUES (?, ?)",
            (current_user["id"], event_id)
        )
        db.commit()
    except sqlite3.IntegrityError:
        # Already in wishlist
        pass
    
    db.close()
    
    # Redirect back to event page
    return RedirectResponse(url=f"/event/{event_id}", status_code=status.HTTP_303_SEE_OTHER)

@app.post("/wishlist/remove/{event_id}")
async def remove_from_wishlist(request: Request, event_id: int):
    # Get current user
    current_user = await get_current_user(request)
    
    if not current_user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    
    db = get_db()
    cursor = db.cursor()
    
    # Remove from wishlist
    cursor.execute(
        "DELETE FROM wishlist WHERE user_id = ? AND event_id = ?",
        (current_user["id"], event_id)
    )
    db.commit()
    db.close()
    
    # Redirect back to wishlist
    return RedirectResponse(url="/wishlist", status_code=status.HTTP_303_SEE_OTHER)

@app.get("/create-event", response_class=HTMLResponse)
async def create_event_page(request: Request):
    # Get current user
    current_user = await get_current_user(request)
    
    if not current_user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    
    return templates.TemplateResponse("create_event.html", {
        "request": request,
        "user": current_user
    })

@app.post("/create-event")
async def create_event(
    request: Request,
    name: str = Form(...),
    description: str = Form(...),
    date: str = Form(...),
    time: str = Form(...),
    location: str = Form(...),
    region: str = Form(...),
    category: str = Form(...),
    organizer: str = Form(...),
    image_url: str = Form("")
):
    # Get current user
    current_user = await get_current_user(request)
    
    if not current_user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    
    db = get_db()
    cursor = db.cursor()
    
    # Create new event
    cursor.execute(
        """
        INSERT INTO events (name, description, date, time, location, region, category, organizer, image_url)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (name, description, date, time, location, region, category, organizer, image_url)
    )
    db.commit()
    db.close()
    
    # Redirect to events list
    return RedirectResponse(url="/events", status_code=status.HTTP_303_SEE_OTHER)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)