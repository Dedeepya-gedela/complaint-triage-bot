import streamlit as st
import sqlite3
import re
import random
from datetime import datetime

st.set_page_config(page_title="Complaint Triage Chatbot", page_icon="🤖", layout="centered")

DB_FILE = "triage_backend.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    password TEXT NOT NULL,
                    created_at TEXT
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS auth_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT,
                    action TEXT,
                    timestamp TEXT
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS tickets (
                    ticket_id TEXT PRIMARY KEY,
                    username TEXT,
                    issue TEXT,
                    category TEXT,
                    priority TEXT,
                    team TEXT,
                    timestamp TEXT
                )''')
    c.execute("INSERT OR IGNORE INTO users (username, password, created_at) VALUES (?, ?, ?)",
              ("dedeepya", "Deeya@12", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

def log_auth_event(username, action):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO auth_logs (username, action, timestamp) VALUES (?, ?, ?)",
              (username, action, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

def validate_password(pwd):
    if len(pwd) != 8:
        return False, "Password must be EXACTLY 8 characters long!"
    if not re.search(r"[A-Za-z]", pwd):
        return False, "Password must include at least one letter (A-Z / a-z)!"
    if not re.search(r"[0-9]", pwd):
        return False, "Password must include at least one digit (0-9)!"
    if not re.search(r"[^A-Za-z0-9]", pwd):
        return False, "Password must include at least one special symbol (@, #, $, !, %, etc.)!"
    return True, "Valid"

init_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! Welcome to Customer Support. Please describe your issue or complaint in detail."}
    ]

if not st.session_state.logged_in:
    st.title("🔐 Customer Support Portal")
    st.caption("Customer Complaint Triage & Resolution System (SQLite Backend Enabled)")
    
    tab1, tab2 = st.tabs(["🔑 Login", "📝 Create Account (Sign Up)"])
    
    with tab1:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password (8 characters)", type="password", max_chars=8)
            submit = st.form_submit_button("Login")
            
            if submit:
                user_clean = username.strip()
                if not user_clean or not password:
                    st.error("Please enter both Username and Password!")
                else:
                    conn = sqlite3.connect(DB_FILE)
                    c = conn.cursor()
                    c.execute("SELECT password FROM users WHERE username = ?", (user_clean,))
                    row = c.fetchone()
                    conn.close()
                    
                    if row is None:
                        st.error("❌ Username not found! Please create an account in the 'Create Account' tab first.")
                    elif row[0] != password:
                        st.error("❌ Wrong Password! Please enter the exact password you registered with.")
                    else:
                        st.session_state.logged_in = True
                        st.session_state.username = user_clean
                        log_auth_event(user_clean, "LOGIN 🟢")
                        st.rerun()
        st.caption("Default Admin: `dedeepya` | Password: `Deeya@12`")

    with tab2:
        st.subheader("Register New User")
        st.info("📌 **Password Rule:** Must be **exact 8 characters** containing letters, digits, and symbols (e.g., `User@123`).")
        with st.form("signup_form"):
            new_user = st.text_input("Choose Username (Letters, spaces, _, ., @ allowed)")
            new_pass = st.text_input("Choose Password (Exact 8 characters)", type="password", max_chars=8)
            confirm_pass = st.text_input("Confirm Password", type="password", max_chars=8)
            register = st.form_submit_button("Create Account")
            
            if register:
                u_clean = new_user.strip()
                is_valid, msg = validate_password(new_pass)
                if not u_clean:
                    st.error("Username cannot be empty!")
                elif not is_valid:
                    st.error(f"❌ {msg}")
                elif new_pass != confirm_pass:
                    st.error("❌ Passwords do not match!")
                else:
                    conn = sqlite3.connect(DB_FILE)
                    c = conn.cursor()
                    c.execute("SELECT username FROM users WHERE username = ?", (u_clean,))
                    if c.fetchone():
                        st.error("❌ Username already exists! Please choose another name or log in.")
                    else:
                        c.execute("INSERT INTO users (username, password, created_at) VALUES (?, ?, ?)",
                                  (u_clean, new_pass, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                        conn.commit()
                        st.success("✅ Account created successfully! Now log in from the Login tab.")
                    conn.close()
    st.stop()

def analyze_and_triage(text):
    clean_text = re.sub(r'[^a-zA-Z0-9\s]', '', text.lower())
    
    if any(word in clean_text for word in ["payment", "refund", "money", "charged", "billing", "deducted", "card", "upi"]):
        category = "Billing & Payments"
        team = "Finance & Billing Team"
        resolution = "We have flagged your transaction. Refunds typically process within 3-5 business days."
    elif any(word in clean_text for word in ["crash", "error", "bug", "login", "not working", "slow", "app", "website", "server"]):
        category = "Technical Issue"
        team = "IT & Tech Support Team"
        resolution = "Please try clearing your cache or restarting the app. Our tech team is inspecting the logs."
    elif any(word in clean_text for word in ["delivery", "late", "damaged", "order", "package", "missing", "shipping"]):
        category = "Delivery & Orders"
        team = "Logistics & Dispatch Team"
        resolution = "We are tracking your shipment with our courier partner and will update you via SMS shortly."
    else:
        category = "General Inquiry"
        team = "Customer Experience Desk"
        resolution = "A support representative will review your message and get back to you soon."

    if any(word in clean_text for word in ["urgent", "immediately", "fraud", "hacked", "deducted", "damaged", "emergency", "asap"]):
        priority = "HIGH 🔴"
        escalation = "Escalated to Senior Agent (Response within 1 hour)"
    elif any(word in clean_text for word in ["late", "error", "not working", "refund", "issue", "problem"]):
        priority = "MEDIUM 🟡"
        escalation = "Assigned to Standard Queue (Response within 6 hours)"
    else:
        priority = "LOW 🟢"
        escalation = "Automated Guidance Provided (Response within 24 hours)"

    return category, priority, team, resolution, escalation

st.title("🤖 Customer Complaint Triage & Resolution Chatbot")
st.caption(f"Logged in as: **{st.session_state.username}** | Backend: `SQLite3 (triage_backend.db)`")

with st.sidebar:
    if st.button("🚪 Logout", use_container_width=True):
        log_auth_event(st.session_state.username, "LOGOUT 🔴")
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.messages = [
            {"role": "assistant", "content": "Hello! Welcome to Customer Support. Please describe your issue or complaint in detail."}
        ]
        st.rerun()
    
    st.divider()
    st.header("👥 Project Team")
    st.markdown("""
    * **25Q71A4284** — G. Dedeepya *(Team Leader)*
    * **26Q75A4207** — D. Sadvika
    * **25Q71A4286** — G. Munna Ravi Sankar
    * **25Q71A42C0** — S. Dinesh
    """)
    st.divider()
    
    st.header("📋 Support Team Dashboard")
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT ticket_id, username, issue, category, priority, team, timestamp FROM tickets ORDER BY rowid DESC")
    db_tickets = c.fetchall()
    conn.close()
    
    if len(db_tickets) == 0:
        st.info("No complaints logged in database yet.")
    else:
        for t in db_tickets:
            with st.expander(f"{t[0]} | {t[4]}"):
                st.write(f"**User:** {t[1]}")
                st.write(f"**Category:** {t[3]}")
                st.write(f"**Routed To:** {t[5]}")
                st.write(f"**Issue:** {t[2]}")
                st.write(f"**Time:** {t[6]}")

chat_tab, backend_tab = st.tabs(["💬 Complaint Chatbot", "🗄️ Backend History & Database Logs"])

with chat_tab:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if user_input := st.chat_input("Type your complaint here..."):
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        category, priority, team, resolution, escalation = analyze_and_triage(user_input)
        ticket_id = f"TKT-{random.randint(1000, 9999)}"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
