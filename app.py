import streamlit as st
import re
import random
from datetime import datetime

# Page Configuration
st.set_page_config(page_title="Complaint Triage Chatbot", page_icon="🤖", layout="centered")

# --- ROLL NUMBER VALIDATION FUNCTION (25Q71A4265 to 25Q71A4299 & 25Q71A42A0 to 25Q71A42C7) ---
def is_valid_student_roll(roll):
    roll = roll.strip().upper()
    # Pattern 1: 25Q71A4265 to 25Q71A4299
    if re.fullmatch(r"25Q71A42(6[5-9]|[7-9][0-9])", roll):
        return True
    # Pattern 2: 25Q71A42A0 to 25Q71A42B9
    if re.fullmatch(r"25Q71A42[AB][0-9]", roll):
        return True
    # Pattern 3: 25Q71A42C0 to 25Q71A42C7
    if re.fullmatch(r"25Q71A42C[0-7]", roll):
        return True
    # Team member lateral entry roll number
    if roll == "26Q75A4207":
        return True
    return False

# Initialize Session States
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "role" not in st.session_state:
    st.session_state.role = ""
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! Welcome to Customer Support. Please describe your issue or complaint in detail."}
    ]
if "tickets" not in st.session_state:
    st.session_state.tickets = []

# --- LOGIN PAGE ---
if not st.session_state.logged_in:
    st.title("🔐 Customer Support Portal Login")
    st.caption("Customer Complaint Triage & Resolution System")
    
    with st.form("login_form"):
        username = st.text_input("Username / Roll Number")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        
        if submit:
            user_clean = username.strip()
            # 1. Admin Login Check (Dedeepya / deeya)
            if user_clean.lower() == "dedeepya" and password == "deeya":
                st.session_state.logged_in = True
                st.session_state.username = "G. Dedeepya (Admin)"
                st.session_state.role = "Admin"
                st.rerun()
            # 2. Student Roll Number Login Check (Password = Same Roll Number)
            elif is_valid_student_roll(user_clean) and password.strip().upper() == user_clean.upper():
                st.session_state.logged_in = True
                st.session_state.username = user_clean.upper()
                st.session_state.role = "User"
                st.rerun()
            else:
                st.error("Invalid Credentials! Students must enter their valid Roll Number as both Username & Password.")
                
    with st.expander("ℹ️ Login Instructions"):
        st.write("**Admin Login:** Username: `dedeepya` | Password: `deeya`")
        st.write("**Student Login:** Enter your Roll Number (`25Q71A4265` – `25Q71A42C7`) as both Username and Password.")
    st.stop()

# --- MODULE 1 & 2: TEXT PROCESSING (NLP) & TRIAGE ENGINE ---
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

# --- MAIN APP (AFTER LOGIN) ---
st.title("🤖 Customer Complaint Triage & Resolution Chatbot")
st.caption(f"Logged in as: **{st.session_state.username}**")

with st.sidebar:
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.role = ""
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
    st.write("Live Ticket Tracking & Routing:")
    if len(st.session_state.tickets) == 0:
        st.info("No complaints logged yet.")
    else:
        for t in reversed(st.session_state.tickets):
            with st.expander(f"{t['id']} | {t['priority']}"):
                st.write(f"**User:** {t['user']}")
                st.write(f"**Category:** {t['category']}")
                st.write(f"**Routed To:** {t['team']}")
                st.write(f"**Issue:** {t['issue']}")
                st.write(f"**Time:** {t['time']}")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if user_input := st.chat_input("Type your complaint here..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    category, priority, team, resolution, escalation = analyze_and_triage(user_input)
    ticket_id = f"TKT-{random.randint(1000, 9999)}"
    timestamp = datetime.now().strftime("%H:%M:%S")

    st.session_state.tickets.append({
        "id": ticket_id,
        "user": st.session_state.username,
        "issue": user_input,
        "category": category,
        "priority": priority,
        "team": team,
        "time": timestamp
    })

    bot_response = f"""
Thank you for reaching out. I have analyzed and logged your complaint:

* **Ticket ID:** `{ticket_id}`
* **Detected Category:** {category}
* **Priority Level:** {priority}
* **Routed To:** {team}
* **Status / Escalation:** {escalation}

**Suggested Next Steps:**  
{resolution}
"""
    st.session_state.messages.append({"role": "assistant", "content": bot_response})
    with st.chat_message("assistant"):
        st.markdown(bot_response)
    
    st.rerun()
