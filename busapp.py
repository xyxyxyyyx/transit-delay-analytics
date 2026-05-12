import streamlit as st
import sqlite3
from datetime import datetime

st.title("🚌 Bus Tracker Mini App")

# ---DBS SETUP---
conn = sqlite3.connect("bus.db", check_same_thread = False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS bus_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        scheduled_time DATETIME,
        actual_time DATETIME,
        delay_minutes REAL
)
""")
conn.commit()

# ---NORMALIZE DT---
def normalize_datetime(date, time_str):
    """
    Converts:
    - "10:00" -> "10:00:00"
    - then combines with date -> datetime object
    """

    # auto-fix HH:MM -> HH:MM:SS
    if len(time_str) == 5:
        time_str += ":00"

    return datetime.strptime(f"{date} {time_str}", "%Y-%m-%d %H:%M:%S")

# ---FUNCTION TO CALCULATE DELAY---
def calculate_delay(scheduled_dt, actual_dt):
    return (actual_dt - scheduled_dt).total_seconds() / 60

# ---INSERT DATA---
def insert_data(scheduled_dt, actual_dt, delay):
    cursor.execute("""
        INSERT INTO bus_logs (scheduled_time, actual_time, delay_minutes)
        VALUES (?, ?, ?)
    """, (scheduled_dt, actual_dt, delay))
    conn.commit()

# ---FETCH ALL---
def get_data():
    cursor.execute("SELECT scheduled_time, actual_time, delay_minutes FROM bus_logs ORDER BY id DESC LIMIT 5")
    return cursor.fetchall()

# ---ANALYTICS FUNCTION---
def get_avg_delay(hour):
    cursor.execute("""
        SELECT AVG(delay_minutes)
        FROM bus_logs
        WHERE strftime ('%H', scheduled_time) = ?
    """, (hour, ))
    result = cursor.fetchone()[0]
    return result if result is not None else 0

def get_delay_percentage(hour):
    cursor.execute("""
        SELECT 
        100.0 * COUNT(CASE WHEN delay_minutes > 0 THEN 1 END) / COUNT(*)
        FROM bus_logs
        WHERE strftime ('%H', scheduled_time) = ?
    """, (hour, ))
    result = cursor.fetchone()[0]
    return result if result is not None else 0

    
# ---UI(NEW INPUT SECTION)---
# INPUT DIALOG
with st.expander("Add Bus Record"):
    date = st.date_input("Date")
    scheduled_time = st.text_input("Scheduled Time (HH:MM)", "10:00")
    actual_time = st.text_input("Actual Time (HH:MM)", "10:03")

    if st.button("Save"):
        try: 
            scheduled_dt = normalize_datetime(date, scheduled_time)
            actual_dt = normalize_datetime(date, actual_time)

            delay = calculate_delay(scheduled_dt, actual_dt)

            insert_data(scheduled_dt, actual_dt, delay)

            st.success(f"Saved! Delay = {round(delay)} min")
            st.rerun()
        except Exception:
            st.error("Invalid input format, use HH:MM or HH:MM:SS")


# ---NEW DASHBOARD---
st.subheader("📊 Delay Analytics")

hours = ['10', '13', '16', '19', '23']

for h in hours:
    avg_delay = get_avg_delay(h)
    delay_pct = get_delay_percentage(h)

    st.write(f"""
    ⏰ **{h}:00**
    - Avg Delay: ~ {round(avg_delay)} min
    - Delay Rate: {delay_pct:.1f}%
    """)

# ---HISTORY---
st.subheader("📊 History")

data = get_data()

for row in data:
    st.write(row)