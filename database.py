# database.py
import sqlite3
from datetime import datetime

def init_db():
    conn = sqlite3.connect('events.db')
    cursor = conn.cursor()
    
    # Create Users table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        region TEXT NOT NULL,
        password TEXT NOT NULL
    )
    ''')
    
    # Create Events table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        date TEXT NOT NULL,
        time TEXT NOT NULL,
        location TEXT NOT NULL,
        region TEXT NOT NULL,
        category TEXT NOT NULL,
        organizer TEXT NOT NULL,
        image_url TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create Wishlist table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS wishlist (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        event_id INTEGER NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (event_id) REFERENCES events (id),
        UNIQUE(user_id, event_id)
    )
    ''')
    
    # Create Reminders table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        event_id INTEGER NOT NULL,
        reminder_time TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (event_id) REFERENCES events (id)
    )
    ''')
    
    conn.commit()
    conn.close()

def seed_data():
    conn = sqlite3.connect('events.db')
    cursor = conn.cursor()
    
    # Check if events already exist
    cursor.execute("SELECT COUNT(*) FROM events")
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Sample events
        events = [
            ("New Year's Eve Party", "Join us for an amazing New Year's celebration with live music, drinks, and countdown to midnight!", "2023-12-31", "22:00", "Grand Ballroom, Downtown", "Downtown", "Party", "Event Productions Inc.", "https://picsum.photos/seed/newyear/800/600.jpg"),
            ("Comedy Night with John Smith", "Laugh out loud with renowned comedian John Smith as he shares his latest stand-up routine.", "2023-11-15", "20:00", "Laugh Factory, Midtown", "Midtown", "Comedy", "Comedy Central", "https://picsum.photos/seed/comedy/800/600.jpg"),
            ("Magic Show Extravaganza", "Be amazed by mind-bending illusions and spectacular magic tricks performed by world-class magicians.", "2023-11-20", "19:30", "Mystic Theater, Westside", "Westside", "Magic Show", "Mystic Entertainment", "https://picsum.photos/seed/magic/800/600.jpg"),
            ("Summer Music Festival", "Three days of non-stop music featuring top artists from around the world.", "2024-07-10", "12:00", "Central Park, Downtown", "Downtown", "Music Festival", "Music World", "https://picsum.photos/seed/music/800/600.jpg"),
            ("Wine Tasting Evening", "Sample exquisite wines from renowned vineyards paired with gourmet appetizers.", "2023-12-05", "18:00", "Riverside Winery, Riverside", "Riverside", "Food & Drink", "Riverside Events", "https://picsum.photos/seed/wine/800/600.jpg"),
            ("Tech Conference 2023", "Explore the latest innovations in technology with industry leaders and innovators.", "2023-11-25", "09:00", "Convention Center, Midtown", "Midtown", "Conference", "Tech World", "https://picsum.photos/seed/tech/800/600.jpg"),
            ("Art Exhibition Opening", "Discover contemporary art pieces from emerging artists at our exclusive gallery opening.", "2023-11-18", "17:00", "Modern Art Gallery, Uptown", "Uptown", "Art", "Artistic Expressions", "https://picsum.photos/seed/art/800/600.jpg"),
            ("Charity Run for a Cause", "Join our 5K charity run to support local community initiatives. All proceeds go to charity.", "2023-12-10", "07:00", "City Park, Eastside", "Eastside", "Sports", "Community Foundation", "https://picsum.photos/seed/run/800/600.jpg"),
            ("Food Truck Festival", "Savor delicious dishes from the city's best food trucks in one location.", "2023-11-30", "11:00", "Market Square, Downtown", "Downtown", "Food & Drink", "Food Festivals Inc.", "https://picsum.photos/seed/foodtruck/800/600.jpg"),
            ("Kids Science Fair", "A fun and educational event for children to showcase their science projects and experiments.", "2023-12-15", "10:00", "Community Center, Westside", "Westside", "Family", "Education First", "https://picsum.photos/seed/science/800/600.jpg")
        ]
        
        cursor.executemany('''
        INSERT INTO events (name, description, date, time, location, region, category, organizer, image_url)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', events)
        
        # Sample users
        users = [
            ("John Doe", "john@example.com", "Downtown", "password123"),
            ("Jane Smith", "jane@example.com", "Midtown", "password123"),
            ("Mike Johnson", "mike@example.com", "Westside", "password123")
        ]
        
        cursor.executemany('''
        INSERT INTO users (name, email, region, password)
        VALUES (?, ?, ?, ?)
        ''', users)
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    seed_data()
    print("Database initialized and seeded successfully!")