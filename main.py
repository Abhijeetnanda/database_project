# event_management_mysql_tk.py
"""
Event Management System - Tkinter + MySQL (single-file)
Database name: event_management

Before running:
 - Install: pip install mysql-connector-python qrcode pillow
 - Update DB_CONFIG below with your MySQL credentials
"""

import mysql.connector
from mysql.connector import errorcode
import hashlib
import os
import sys
from datetime import datetime, timedelta
from tkinter import *
from tkinter import ttk, messagebox, simpledialog, filedialog

# Optional QR libs
try:
    import qrcode
    from PIL import Image
    QR_AVAILABLE = True
except Exception:
    QR_AVAILABLE = False

# ---------------------------
# MySQL configuration
# ---------------------------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",           # <-- set your MySQL username
    "password": "Abhijeet_123",   # <-- set your MySQL password
    "port": 3306
}
DB_NAME = "event_management"

# ---------------------------
# MySQL helper functions
# ---------------------------
def get_server_conn():
    return mysql.connector.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["Abhijeet_123"],
        port=DB_CONFIG.get("port",3306),
        autocommit=True
    )

def get_conn():
    # connect to the event_management database
    return mysql.connector.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["Abhijeet_123"],
        database=DB_NAME,
        port=DB_CONFIG.get("port",3306),
        autocommit=False
    )

def create_database_and_tables():
    # create database if not exists
    try:
        cnx = get_server_conn()
        cursor = cnx.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` DEFAULT CHARACTER SET 'utf8mb4';")
        cursor.close()
        cnx.close()
    except mysql.connector.Error as err:
        messagebox.showerror("DB Error", f"Failed creating database: {err}")
        sys.exit(1)

    # create tables
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        # Use InnoDB and appropriate types
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Users (
            user_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            phone VARCHAR(20),
            role ENUM('attendee','organizer','admin') NOT NULL DEFAULT 'attendee',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB;
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Venues (
            venue_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(150) NOT NULL,
            address TEXT,
            capacity INT NOT NULL,
            contact_phone VARCHAR(20)
        ) ENGINE=InnoDB;
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS EventCategories (
            category_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) UNIQUE NOT NULL,
            description TEXT
        ) ENGINE=InnoDB;
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Events (
            event_id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            description TEXT,
            organizer_id INT NOT NULL,
            venue_id INT NOT NULL,
            category_id INT,
            start_datetime DATETIME NOT NULL,
            end_datetime DATETIME NOT NULL,
            total_seats INT NOT NULL,
            available_seats INT NOT NULL,
            price DECIMAL(10,2) DEFAULT 0.00,
            status ENUM('scheduled','cancelled','completed') DEFAULT 'scheduled',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (organizer_id) REFERENCES Users(user_id) ON DELETE CASCADE,
            FOREIGN KEY (venue_id) REFERENCES Venues(venue_id),
            FOREIGN KEY (category_id) REFERENCES EventCategories(category_id)
        ) ENGINE=InnoDB;
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Payments (
            payment_id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            event_id INT NOT NULL,
            amount DECIMAL(10,2) NOT NULL,
            payment_mode VARCHAR(50),
            payment_status ENUM('pending','completed','failed','refunded') DEFAULT 'pending',
            payment_datetime DATETIME DEFAULT CURRENT_TIMESTAMP,
            transaction_ref VARCHAR(200),
            FOREIGN KEY (user_id) REFERENCES Users(user_id),
            FOREIGN KEY (event_id) REFERENCES Events(event_id)
        ) ENGINE=InnoDB;
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Registrations (
            reg_id INT AUTO_INCREMENT PRIMARY KEY,
            event_id INT NOT NULL,
            user_id INT NOT NULL,
            registration_datetime DATETIME DEFAULT CURRENT_TIMESTAMP,
            status ENUM('confirmed','cancelled','waitlisted') DEFAULT 'confirmed',
            payment_id INT,
            ticket_qr VARCHAR(255),
            UNIQUE KEY uniq_event_user (event_id, user_id),
            FOREIGN KEY (event_id) REFERENCES Events(event_id),
            FOREIGN KEY (user_id) REFERENCES Users(user_id),
            FOREIGN KEY (payment_id) REFERENCES Payments(payment_id)
        ) ENGINE=InnoDB;
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Feedback (
            feedback_id INT AUTO_INCREMENT PRIMARY KEY,
            event_id INT NOT NULL,
            user_id INT NOT NULL,
            rating INT,
            comments TEXT,
            sentiment ENUM('positive','neutral','negative'),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uniq_feedback (event_id, user_id),
            FOREIGN KEY (event_id) REFERENCES Events(event_id),
            FOREIGN KEY (user_id) REFERENCES Users(user_id)
        ) ENGINE=InnoDB;
        """)
        cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
        conn.commit()
    except mysql.connector.Error as err:
        conn.rollback()
        messagebox.showerror("DB Error", f"Error creating tables: {err}")
        conn.close()
        sys.exit(1)
    finally:
        cur.close()
        conn.close()

def seed_sample_data():
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT COUNT(*) AS c FROM Users;")
        c = cur.fetchone()["c"]
        if c > 0:
            cur.close(); conn.close(); return

        def phash(p): return hashlib.sha256(p.encode()).hexdigest()

        users = [
            ("Amit Sharma","amit@gmail.com", phash("pass1"), "9876543210", "organizer"),
            ("Riya Patel","riya@gmail.com", phash("pass2"), "9876500000", "attendee"),
            ("Karan Mehta","karan@gmail.com", phash("pass3"), "9876511111", "attendee"),
            ("Admin User","admin@gmail.com", phash("admin123"), "9999999999", "admin")
        ]
        cur.executemany("INSERT INTO Users (name,email,password_hash,phone,role) VALUES (%s,%s,%s,%s,%s);", users)
        conn.commit()

        venues = [
            ("City Convention Hall","MG Road, Pune",300,"9876543210"),
            ("Tech Auditorium","Sector 12, Noida",500,"9865321470")
        ]
        cur.executemany("INSERT INTO Venues (name,address,capacity,contact_phone) VALUES (%s,%s,%s,%s);", venues)
        conn.commit()

        categories = [
            ("Workshop","Hands-on learning sessions"),
            ("Concert","Music and entertainment shows"),
            ("Seminar","Knowledge-sharing events")
        ]
        cur.executemany("INSERT INTO EventCategories (name,description) VALUES (%s,%s);", categories)
        conn.commit()

        # fetch ids
        cur.execute("SELECT user_id FROM Users WHERE email=%s;", ("amit@gmail.com",))
        org_id = cur.fetchone()["user_id"]
        cur.execute("SELECT venue_id FROM Venues WHERE name=%s;", ("City Convention Hall",))
        v1 = cur.fetchone()["venue_id"]
        cur.execute("SELECT venue_id FROM Venues WHERE name=%s;", ("Tech Auditorium",))
        v2 = cur.fetchone()["venue_id"]
        cur.execute("SELECT category_id FROM EventCategories WHERE name=%s;", ("Workshop",))
        c1 = cur.fetchone()["category_id"]
        cur.execute("SELECT category_id FROM EventCategories WHERE name=%s;", ("Concert",))
        c2 = cur.fetchone()["category_id"]

        now = datetime.now()
        e1_start = (now + timedelta(days=7)).replace(hour=10, minute=0, second=0, microsecond=0)
        e1_end = e1_start.replace(hour=17)
        e2_start = (now + timedelta(days=30)).replace(hour=18, minute=0, second=0, microsecond=0)
        e2_end = e2_start.replace(hour=22)

        events = [
            ("AI Workshop 2025","Intro to AI and ML", org_id, v1, c1, e1_start.strftime("%Y-%m-%d %H:%M:%S"), e1_end.strftime("%Y-%m-%d %H:%M:%S"), 100, 100, 500.00),
            ("Music Fiesta","Live concert by local bands", org_id, v2, c2, e2_start.strftime("%Y-%m-%d %H:%M:%S"), e2_end.strftime("%Y-%m-%d %H:%M:%S"), 200, 200, 800.00)
        ]
        cur.executemany("""INSERT INTO Events (title,description,organizer_id,venue_id,category_id,start_datetime,end_datetime,total_seats,available_seats,price)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s);""", events)
        conn.commit()

        # create sample payments & registrations
        cur.execute("SELECT user_id FROM Users WHERE email=%s;", ("riya@gmail.com",))
        u2 = cur.fetchone()["user_id"]
        cur.execute("SELECT user_id FROM Users WHERE email=%s;", ("karan@gmail.com",))
        u3 = cur.fetchone()["user_id"]
        cur.execute("SELECT event_id FROM Events WHERE title=%s;", ("AI Workshop 2025",))
        e1 = cur.fetchone()["event_id"]
        cur.execute("SELECT event_id FROM Events WHERE title=%s;", ("Music Fiesta",))
        e2 = cur.fetchone()["event_id"]

        payments = [
            (u2, e1, 500.00, 'upi', 'completed', f'TXN{int(datetime.now().timestamp())}'),
            (u3, e2, 800.00, 'card', 'completed', f'TXN{int(datetime.now().timestamp())+1}')
        ]
        cur.executemany("INSERT INTO Payments (user_id,event_id,amount,payment_mode,payment_status,transaction_ref) VALUES (%s,%s,%s,%s,%s,%s);", payments)
        conn.commit()

        # get payment ids
        cur.execute("SELECT payment_id FROM Payments WHERE user_id=%s AND event_id=%s;", (u2,e1))
        p1 = cur.fetchone()["payment_id"]
        cur.execute("SELECT payment_id FROM Payments WHERE user_id=%s AND event_id=%s;", (u3,e2))
        p2 = cur.fetchone()["payment_id"]

        regs = [
            (e1, u2, "confirmed", p1, "QR001.png"),
            (e2, u3, "confirmed", p2, "QR002.png")
        ]
        cur.executemany("INSERT INTO Registrations (event_id,user_id,status,payment_id,ticket_qr) VALUES (%s,%s,%s,%s,%s);", regs)
        conn.commit()

        feedbacks = [
            (e1, u2, 5, "Amazing learning session on AI!", "positive"),
            (e2, u3, 4, "Great music, loved the crowd!", "positive")
        ]
        cur.executemany("INSERT INTO Feedback (event_id,user_id,rating,comments,sentiment) VALUES (%s,%s,%s,%s,%s);", feedbacks)
        conn.commit()

    except mysql.connector.Error as err:
        conn.rollback()
        messagebox.showerror("DB Seed Error", str(err))
    finally:
        cur.close()
        conn.close()

# ---------------------------
# Business logic (MySQL)
# ---------------------------
def hash_password(p):
    return hashlib.sha256(p.encode()).hexdigest()

def add_user(name,email,password,phone,role="attendee"):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO Users (name,email,password_hash,phone,role) VALUES (%s,%s,%s,%s,%s);",
                    (name,email,hash_password(password),phone,role))
        conn.commit()
        return True, "User registered."
    except mysql.connector.IntegrityError as e:
        return False, f"Integrity error: {e}"
    except Exception as e:
        return False, str(e)
    finally:
        cur.close(); conn.close()

def validate_login(email,password):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM Users WHERE email=%s;", (email,))
    row = cur.fetchone()
    cur.close(); conn.close()
    if row and row["password_hash"] == hash_password(password):
        return row
    return None

def add_venue(name,address,capacity,contact_phone):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO Venues (name,address,capacity,contact_phone) VALUES (%s,%s,%s,%s);", (name,address,capacity,contact_phone))
    conn.commit()
    cur.close(); conn.close()

def add_category(name,description):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO EventCategories (name,description) VALUES (%s,%s);", (name,description))
    conn.commit()
    cur.close(); conn.close()

def add_event(title,description,organizer_id,venue_id,category_id,start_datetime,end_datetime,total_seats,price):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""INSERT INTO Events (title,description,organizer_id,venue_id,category_id,start_datetime,end_datetime,total_seats,available_seats,price)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s);""",
                (title,description,organizer_id,venue_id,category_id,start_datetime,end_datetime,total_seats,total_seats,price))
    conn.commit()
    cur.close(); conn.close()

def list_events(filter_scheduled=True):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    q = """SELECT e.*, u.name AS organizer_name, v.name AS venue_name, c.name AS category_name
           FROM Events e
           JOIN Users u ON e.organizer_id=u.user_id
           JOIN Venues v ON e.venue_id=v.venue_id
           LEFT JOIN EventCategories c ON e.category_id=c.category_id"""
    if filter_scheduled:
        q += " WHERE e.status='scheduled'"
    q += " ORDER BY e.start_datetime;"
    cur.execute(q)
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

def get_event(event_id):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM Events WHERE event_id=%s;", (event_id,))
    r = cur.fetchone()
    cur.close(); conn.close()
    return r

def make_payment(user_id,event_id,amount,mode="upi"):
    conn = get_conn()
    cur = conn.cursor()
    txn = f"TXN{int(datetime.now().timestamp())}"
    cur.execute("INSERT INTO Payments (user_id,event_id,amount,payment_mode,payment_status,transaction_ref) VALUES (%s,%s,%s,%s,%s,%s);",
                (user_id,event_id,amount,mode,"completed",txn))
    pid = cur.lastrowid
    conn.commit()
    cur.close(); conn.close()
    return pid

def register_for_event(user_id,event_id):
    conn = get_conn()
    cur = conn.cursor()
    try:
        # check seats
        cur.execute("SELECT available_seats FROM Events WHERE event_id=%s FOR UPDATE;", (event_id,))
        r = cur.fetchone()
        if not r:
            conn.rollback(); cur.close(); conn.close(); return False, "Event not found."
        seats = r[0]
        if seats <= 0:
            conn.rollback(); cur.close(); conn.close(); return False, "No seats available."
        # decrement
        cur.execute("UPDATE Events SET available_seats = available_seats - 1 WHERE event_id=%s AND available_seats>0;", (event_id,))
        if cur.rowcount == 0:
            conn.rollback(); cur.close(); conn.close(); return False, "Failed to reserve seat."
        # insert registration
        cur.execute("INSERT INTO Registrations (event_id,user_id,status) VALUES (%s,%s,%s);", (event_id,user_id,"confirmed"))
        reg_id = cur.lastrowid
        conn.commit()
        return True, reg_id
    except mysql.connector.Error as e:
        conn.rollback(); return False, str(e)
    finally:
        cur.close(); conn.close()

def link_payment_to_registration(reg_id,payment_id,qr_path=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE Registrations SET payment_id=%s, ticket_qr=%s WHERE reg_id=%s;", (payment_id, qr_path, reg_id))
    conn.commit()
    cur.close(); conn.close()

def get_registrations_for_event(event_id):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("""SELECT r.*, u.name AS user_name, p.amount AS payment_amount
                   FROM Registrations r
                   JOIN Users u ON r.user_id=u.user_id
                   LEFT JOIN Payments p ON r.payment_id=p.payment_id
                   WHERE r.event_id=%s;""", (event_id,))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

def get_user_registrations(user_id):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("""SELECT r.*, e.title AS event_title, p.amount AS payment_amount FROM Registrations r
                   JOIN Events e ON r.event_id=e.event_id
                   LEFT JOIN Payments p ON r.payment_id=p.payment_id
                   WHERE r.user_id=%s;""", (user_id,))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

def submit_feedback(user_id,event_id,rating,comments):
    conn = get_conn()
    cur = conn.cursor()
    # simple sentiment
    lc = (comments or "").lower()
    sentiment = "neutral"
    if any(w in lc for w in ("good","great","amazing","excellent","love","loved","awesome")):
        sentiment = "positive"
    elif any(w in lc for w in ("bad","poor","terrible","hate","hated","awful")):
        sentiment = "negative"
    cur.execute("INSERT INTO Feedback (event_id,user_id,rating,comments,sentiment) VALUES (%s,%s,%s,%s,%s);",
                (event_id,user_id,rating,comments,sentiment))
    conn.commit()
    cur.close(); conn.close()

# ---------------------------
# Tkinter GUI
# ---------------------------
class App:
    def __init__(self, root):
        self.root = root
        root.title("Event Management System (MySQL + Tkinter)")
        root.geometry("900x600")
        self.user = None  # logged-in user dict
        self.build_login()

    def clear(self):
        for w in self.root.winfo_children():
            w.destroy()

    def build_login(self):
        self.clear()
        frame = Frame(self.root, padx=20, pady=20)
        frame.pack(expand=True)

        Label(frame, text="Event Management System", font=("Arial",18)).grid(row=0, column=0, columnspan=2, pady=10)
        Label(frame, text="Email:").grid(row=1, column=0, sticky=E)
        email_entry = Entry(frame, width=40)
        email_entry.grid(row=1, column=1, pady=5)
        Label(frame, text="Password:").grid(row=2, column=0, sticky=E)
        pwd_entry = Entry(frame, show="*", width=40)
        pwd_entry.grid(row=2, column=1, pady=5)

        def do_login():
            email = email_entry.get().strip()
            pwd = pwd_entry.get().strip()
            user = validate_login(email,pwd)
            if user:
                self.user = user
                messagebox.showinfo("Login", f"Welcome {user['name']} ({user['role']})")
                if user['role'] == 'organizer':
                    self.build_organizer_dashboard()
                elif user['role'] == 'admin':
                    self.build_admin_dashboard()
                else:
                    self.build_attendee_dashboard()
            else:
                messagebox.showerror("Login Failed", "Invalid credentials")

        login_btn = Button(frame, text="Login", command=do_login, width=15)
        login_btn.grid(row=3, column=0, pady=10)
        reg_btn = Button(frame, text="Register", command=self.build_register, width=15)
        reg_btn.grid(row=3, column=1, pady=10)

    def build_register(self):
        self.clear()
        frame = Frame(self.root, padx=20, pady=20)
        frame.pack()
        Label(frame, text="Register New User", font=("Arial",16)).grid(row=0, column=0, columnspan=2, pady=10)
        Label(frame, text="Name:").grid(row=1, column=0, sticky=E)
        name_e = Entry(frame, width=40); name_e.grid(row=1, column=1)
        Label(frame, text="Email:").grid(row=2, column=0, sticky=E)
        email_e = Entry(frame, width=40); email_e.grid(row=2, column=1)
        Label(frame, text="Password:").grid(row=3, column=0, sticky=E)
        pwd_e = Entry(frame, show="*", width=40); pwd_e.grid(row=3, column=1)
        Label(frame, text="Phone:").grid(row=4, column=0, sticky=E)
        phone_e = Entry(frame, width=40); phone_e.grid(row=4, column=1)
        Label(frame, text="Role:").grid(row=5, column=0, sticky=E)
        role_cb = ttk.Combobox(frame, values=["attendee","organizer"], state="readonly"); role_cb.current(0); role_cb.grid(row=5, column=1)

        def do_register():
            name = name_e.get().strip(); email = email_e.get().strip(); pwd = pwd_e.get().strip(); phone = phone_e.get().strip(); role = role_cb.get()
            ok,msg = add_user(name,email,pwd,phone,role)
            if ok:
                messagebox.showinfo("Registered", msg)
                self.build_login()
            else:
                messagebox.showerror("Error", msg)

        Button(frame, text="Submit", command=do_register).grid(row=6, column=0, pady=10)
        Button(frame, text="Back", command=self.build_login).grid(row=6, column=1, pady=10)

    # ---------------- Organizer Dashboard ----------------
    def build_organizer_dashboard(self):
        self.clear()
        top = Frame(self.root); top.pack(fill=X, padx=10, pady=5)
        Label(top, text=f"Organizer Dashboard - {self.user['name']}", font=("Arial",14)).pack(side=LEFT)
        Button(top, text="Logout", command=self.logout).pack(side=RIGHT)
        mid = Frame(self.root); mid.pack(fill=BOTH, expand=True, padx=10, pady=5)

        # left: actions
        left = Frame(mid); left.pack(side=LEFT, fill=Y, padx=5)
        Button(left, text="Create Venue", width=20, command=self.create_venue).pack(pady=3)
        Button(left, text="Create Category", width=20, command=self.create_category).pack(pady=3)
        Button(left, text="Create Event", width=20, command=self.create_event).pack(pady=3)
        Button(left, text="My Events", width=20, command=self.organizer_events).pack(pady=3)

        # right: placeholder area
        self.organizer_right = Frame(mid); self.organizer_right.pack(side=LEFT, fill=BOTH, expand=True)
        Label(self.organizer_right, text="Select an action from left", font=("Arial",12)).pack(pady=20)

    def logout(self):
        self.user = None
        self.build_login()

    def create_venue(self):
        dlg = Toplevel(self.root); dlg.title("Create Venue")
        Label(dlg, text="Name:").grid(row=0,column=0); en1=Entry(dlg); en1.grid(row=0,column=1)
        Label(dlg, text="Address:").grid(row=1,column=0); en2=Entry(dlg); en2.grid(row=1,column=1)
        Label(dlg, text="Capacity:").grid(row=2,column=0); en3=Entry(dlg); en3.grid(row=2,column=1)
        Label(dlg, text="Contact Phone:").grid(row=3,column=0); en4=Entry(dlg); en4.grid(row=3,column=1)
        def ok():
            try:
                add_venue(en1.get(),en2.get(),int(en3.get()),en4.get())
                messagebox.showinfo("Venue","Added")
                dlg.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))
        Button(dlg, text="Add", command=ok).grid(row=4,column=0)
        Button(dlg, text="Cancel", command=dlg.destroy).grid(row=4,column=1)

    def create_category(self):
        dlg = Toplevel(self.root); dlg.title("Create Category")
        Label(dlg, text="Name:").grid(row=0,column=0); en1=Entry(dlg); en1.grid(row=0,column=1)
        Label(dlg, text="Description:").grid(row=1,column=0); en2=Entry(dlg); en2.grid(row=1,column=1)
        def ok():
            add_category(en1.get(), en2.get())
            messagebox.showinfo("Category","Added")
            dlg.destroy()
        Button(dlg, text="Add", command=ok).grid(row=2,column=0)
        Button(dlg, text="Cancel", command=dlg.destroy).grid(row=2,column=1)

    def create_event(self):
        dlg = Toplevel(self.root); dlg.title("Create Event")
        Label(dlg, text="Title:").grid(row=0,column=0); t_e = Entry(dlg); t_e.grid(row=0,column=1)
        Label(dlg, text="Description:").grid(row=1,column=0); d_e = Entry(dlg); d_e.grid(row=1,column=1)
        Label(dlg, text="Venue:").grid(row=2,column=0); v_cb = ttk.Combobox(dlg, state="readonly"); v_cb.grid(row=2,column=1)
        Label(dlg, text="Category:").grid(row=3,column=0); c_cb = ttk.Combobox(dlg, state="readonly"); c_cb.grid(row=3,column=1)
        Label(dlg, text="Start (YYYY-MM-DD HH:MM:SS):").grid(row=4,column=0); s_e = Entry(dlg); s_e.grid(row=4,column=1)
        Label(dlg, text="End   (YYYY-MM-DD HH:MM:SS):").grid(row=5,column=0); e_e = Entry(dlg); e_e.grid(row=5,column=1)
        Label(dlg, text="Total Seats:").grid(row=6,column=0); seats_e = Entry(dlg); seats_e.grid(row=6,column=1)
        Label(dlg, text="Price:").grid(row=7,column=0); p_e = Entry(dlg); p_e.grid(row=7,column=1)

        # populate venues and categories
        conn = get_conn(); cur = conn.cursor()
        cur.execute("SELECT venue_id, name FROM Venues;"); venues = cur.fetchall()
        cur.execute("SELECT category_id, name FROM EventCategories;"); cats = cur.fetchall()
        cur.close(); conn.close()
        v_map = {str(r[0]): r[0] for r in venues}
        v_cb['values'] = [f"{r[0]} - {r[1]}" for r in venues]
        c_cb['values'] = [f"{r[0]} - {r[1]}" for r in cats]

        def ok():
            try:
                venue_sel = v_cb.get().split(" - ")[0]
                cat_sel = c_cb.get().split(" - ")[0] if c_cb.get() else None
                add_event(t_e.get(), d_e.get(), self.user['user_id'], int(venue_sel), int(cat_sel) if cat_sel else None,
                          s_e.get(), e_e.get(), int(seats_e.get()), float(p_e.get()) if p_e.get() else 0.0)
                messagebox.showinfo("Event", "Created")
                dlg.destroy()
            except Exception as ex:
                messagebox.showerror("Error", str(ex))

        Button(dlg, text="Create", command=ok).grid(row=8,column=0)
        Button(dlg, text="Cancel", command=dlg.destroy).grid(row=8,column=1)

    def organizer_events(self):
        for w in self.organizer_right.winfo_children(): w.destroy()
        rows = list_events(filter_scheduled=False)
        tree = ttk.Treeview(self.organizer_right, columns=("id","title","venue","start","avail"), show="headings")
        tree.heading("id", text="ID"); tree.heading("title", text="Title"); tree.heading("venue", text="Venue"); tree.heading("start", text="Start"); tree.heading("avail", text="Avail")
        tree.pack(fill=BOTH, expand=True)
        for r in rows:
            tree.insert("", END, values=(r["event_id"], r["title"], r["venue_name"], r["start_datetime"], r["available_seats"]))
        def on_select(ev):
            sel = tree.selection()
            if not sel: return
            item = tree.item(sel[0])['values']
            eid = item[0]
            self.show_event_registrations(eid)
        tree.bind("<Double-1>", on_select)

    def show_event_registrations(self,event_id):
        regs = get_registrations_for_event(event_id)
        dlg = Toplevel(self.root); dlg.title(f"Registrations for Event {event_id}")
        tree = ttk.Treeview(dlg, columns=("reg_id","user","status","payment"), show="headings")
        tree.heading("reg_id",text="RegID"); tree.heading("user",text="User"); tree.heading("status",text="Status"); tree.heading("payment",text="Payment")
        tree.pack(fill=BOTH, expand=True)
        for r in regs:
            tree.insert("",END,values=(r["reg_id"], r["user_name"], r["status"], r["payment_amount"]))
        Button(dlg, text="Close", command=dlg.destroy).pack(pady=5)

    # ---------------- Attendee Dashboard ----------------
    def build_attendee_dashboard(self):
        self.clear()
        top = Frame(self.root); top.pack(fill=X, padx=10, pady=5)
        Label(top, text=f"Attendee - {self.user['name']}", font=("Arial",14)).pack(side=LEFT)
        Button(top, text="Logout", command=self.logout).pack(side=RIGHT)
        btn_frame = Frame(self.root); btn_frame.pack(fill=X, padx=10, pady=5)
        Button(btn_frame, text="Browse Events", command=self.browse_events).pack(side=LEFT, padx=5)
        Button(btn_frame, text="My Registrations", command=self.my_registrations).pack(side=LEFT, padx=5)

        self.att_right = Frame(self.root); self.att_right.pack(fill=BOTH, expand=True)
        Label(self.att_right, text="Click 'Browse Events' to see available events.", font=("Arial",12)).pack(pady=20)

    def browse_events(self):
        for w in self.att_right.winfo_children(): w.destroy()
        rows = list_events(filter_scheduled=True)
        tree = ttk.Treeview(self.att_right, columns=("id","title","venue","start","avail","price"), show="headings")
        tree.heading("id", text="ID"); tree.heading("title", text="Title"); tree.heading("venue", text="Venue"); tree.heading("start", text="Start"); tree.heading("avail", text="Avail"); tree.heading("price",text="Price")
        tree.pack(fill=BOTH, expand=True)
        for r in rows:
            tree.insert("", END, values=(r["event_id"], r["title"], r["venue_name"], r["start_datetime"], r["available_seats"], r["price"]))
        def on_double(e):
            sel = tree.selection()
            if not sel: return
            item = tree.item(sel[0])['values']
            eid = item[0]
            self.show_event_detail(eid)
        tree.bind("<Double-1>", on_double)

    def show_event_detail(self, event_id):
        r = get_event(event_id)
        if not r:
            messagebox.showerror("Error","Event not found")
            return
        dlg = Toplevel(self.root); dlg.title(r['title'])
        Label(dlg, text=f"Title: {r['title']}", font=("Arial",14)).pack()
        Label(dlg, text=f"Description: {r['description']}").pack()
        Label(dlg, text=f"Start: {r['start_datetime']}    End: {r['end_datetime']}").pack()
        Label(dlg, text=f"Available Seats: {r['available_seats']}    Price: {r['price']}").pack()
        def do_register():
            ok,res = register_for_event(self.user['user_id'], event_id)
            if not ok:
                messagebox.showerror("Register Failed", res)
                dlg.destroy(); return
            # perform payment
            pid = make_payment(self.user['user_id'], event_id, float(r['price'] or 0.0))
            # link
            qrpath = None
            if QR_AVAILABLE:
                qrdata = f"user:{self.user['user_id']};event:{event_id};reg:{res}"
                img = qrcode.make(qrdata)
                qr_dir = "qr_images"
                os.makedirs(qr_dir, exist_ok=True)
                qrpath = os.path.join(qr_dir, f"ticket_{res}.png")
                img.save(qrpath)
            link_payment_to_registration(res, pid, qrpath)
            messagebox.showinfo("Registered", f"Registration ID: {res}\nPayment ID: {pid}\nQR: {qrpath or 'Not available'}")
            dlg.destroy()
        Button(dlg, text="Register & Pay (Mock)", command=do_register).pack(pady=10)
        Button(dlg, text="Close", command=dlg.destroy).pack()

    def my_registrations(self):
        for w in self.att_right.winfo_children(): w.destroy()
        rows = get_user_registrations(self.user['user_id'])
        tree = ttk.Treeview(self.att_right, columns=("reg","event","paid","status","qr"), show="headings")
        tree.heading("reg",text="RegID"); tree.heading("event",text="Event"); tree.heading("paid",text="Paid"); tree.heading("status",text="Status"); tree.heading("qr",text="QR")
        tree.pack(fill=BOTH, expand=True)
        for r in rows:
            tree.insert("",END,values=(r["reg_id"], r["event_title"], r["payment_amount"], r["status"], r["ticket_qr"]))

        def on_select(e):
            sel = tree.selection()
            if not sel: return
            item = tree.item(sel[0])['values']
            reg_id = item[0]
            # allow feedback submission if event passed? keep simple: allow now
            if messagebox.askyesno("Feedback","Do you want to provide feedback for this event?"):
                self.feedback_form_for_registration(reg_id)
        tree.bind("<Double-1>", on_select)

    def feedback_form_for_registration(self, reg_id):
        # get reg info
        conn = get_conn(); cur = conn.cursor(dictionary=True)
        cur.execute("SELECT r.*, e.title FROM Registrations r JOIN Events e ON r.event_id=e.event_id WHERE r.reg_id=%s;", (reg_id,))
        r = cur.fetchone()
        cur.close(); conn.close()
        if not r:
            messagebox.showerror("Error","Registration not found"); return
        dlg = Toplevel(self.root); dlg.title("Submit Feedback")
        Label(dlg, text=f"Event: {r['title']}").pack()
        Label(dlg, text="Rating (1-5):").pack(); rating_e = Entry(dlg); rating_e.pack()
        Label(dlg, text="Comments:").pack(); comments_e = Entry(dlg, width=50); comments_e.pack()
        def submit():
            try:
                rating = int(rating_e.get()); comments = comments_e.get()
                submit_feedback(self.user['user_id'], r['event_id'], rating, comments)
                messagebox.showinfo("Thank you", "Feedback submitted")
                dlg.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))
        Button(dlg, text="Submit", command=submit).pack(pady=5)

    # ---------------- Admin Dashboard ----------------
    def build_admin_dashboard(self):
        self.clear()
        top = Frame(self.root); top.pack(fill=X, padx=10, pady=5)
        Label(top, text=f"Admin - {self.user['name']}", font=("Arial",14)).pack(side=LEFT)
        Button(top, text="Logout", command=self.logout).pack(side=RIGHT)
        mid = Frame(self.root); mid.pack(fill=BOTH, expand=True, padx=10, pady=5)
        Button(mid, text="View Users", command=self.view_users).pack(padx=5,pady=5)
        Button(mid, text="View Events", command=self.view_all_events).pack(padx=5,pady=5)
        Button(mid, text="View Registrations", command=self.view_all_registrations).pack(padx=5,pady=5)

    def view_users(self):
        dlg = Toplevel(self.root); dlg.title("All Users")
        conn = get_conn(); cur = conn.cursor(dictionary=True)
        cur.execute("SELECT user_id,name,email,role,created_at FROM Users;")
        rows = cur.fetchall(); cur.close(); conn.close()
        tree = ttk.Treeview(dlg, columns=("id","name","email","role","created"), show="headings")
        for h in ("id","name","email","role","created"): tree.heading(h,text=h.title())
        tree.pack(fill=BOTH, expand=True)
        for r in rows: tree.insert("",END,values=(r["user_id"], r["name"], r["email"], r["role"], str(r["created_at"])))
        Button(dlg, text="Close", command=dlg.destroy).pack()

    def view_all_events(self):
        dlg = Toplevel(self.root); dlg.title("Events")
        rows = list_events(filter_scheduled=False)
        tree = ttk.Treeview(dlg, columns=("id","title","organizer","venue","start","avail"), show="headings")
        for h in ("id","title","organizer","venue","start","avail"): tree.heading(h,text=h.title())
        tree.pack(fill=BOTH, expand=True)
        for r in rows:
            tree.insert("",END,values=(r["event_id"], r["title"], r["organizer_name"], r["venue_name"], r["start_datetime"], r["available_seats"]))
        Button(dlg, text="Close", command=dlg.destroy).pack()

    def view_all_registrations(self):
        dlg = Toplevel(self.root); dlg.title("Registrations")
        conn = get_conn(); cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT r.reg_id, u.name as user_name, e.title as event_title, r.status FROM Registrations r
                       JOIN Users u ON r.user_id=u.user_id
                       JOIN Events e ON r.event_id=e.event_id;""")
        rows = cur.fetchall(); cur.close(); conn.close()
        tree = ttk.Treeview(dlg, columns=("reg","user","event","status"), show="headings")
        for h in ("reg","user","event","status"): tree.heading(h,text=h.title())
        tree.pack(fill=BOTH, expand=True)
        for r in rows:
            tree.insert("",END,values=(r["reg_id"], r["user_name"], r["event_title"], r["status"]))
        Button(dlg, text="Close", command=dlg.destroy).pack()

# ---------------------------
# Main
# ---------------------------
def main():
    # ensure DB & tables
    create_database_and_tables()
    seed_sample_data()

    

if __name__ == "__main__":
    root = Tk()
    app = App(root)
    root.mainloop()
