import streamlit as st
import sqlite3
from datetime import datetime
import altair as alt
import pandas as pd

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

def get_record_count(hour):
    cursor.execute("""
        SELECT COUNT(*)
        FROM bus_logs
        WHERE strftime('%H', scheduled_time) = ?
    """, (hour,))
    
    return cursor.fetchone()[0]

def get_delay_history(hour):
    cursor.execute("""
        SELECT scheduled_time, delay_minutes
        FROM bus_logs
        WHERE strftime('%H', scheduled_time) = ?
        ORDER BY scheduled_time DESC
        LIMIT 7
    """, (hour,))
    
    rows = cursor.fetchall()
    return rows[::-1]

def get_hourly_avg_delays():
    cursor.execute("""
        SELECT
            strftime('%H', scheduled_time) AS hour,
            AVG(delay_minutes) AS avg_delay
        FROM bus_logs
        GROUP BY hour
        ORDER BY hour
    """)

    return cursor.fetchall()

def get_hourly_delay_rates():
    cursor.execute("""
        SELECT
            strftime('%H', scheduled_time) AS hour,
            100.0 * COUNT(CASE WHEN delay_minutes > 0 THEN 1 END) / COUNT(*) AS delay_rate
        FROM bus_logs
        GROUP BY hour
        ORDER BY hour
    """)

    return cursor.fetchall()
    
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

hours = [f"{h:02d}" for h in range(24)]

selected_hour = st.selectbox(
    "Select scheduled hour",
    hours,
    format_func=lambda h: f"{h}:00"
)

avg_delay = get_avg_delay(selected_hour)
delay_pct = get_delay_percentage(selected_hour)
record_count = get_record_count(selected_hour)

if record_count == 0:
    st.info(f"No observations recorded for {selected_hour}:00 yet.")
else:
    st.write(f"""
    ⏰ **{selected_hour}:00**
    - Avg Delay: ~ {round(avg_delay)} min
    - Delay Rate: {delay_pct:.1f}%
    - Observations: {record_count}
    """)

    delay_history = get_delay_history(selected_hour)
    
    if len(delay_history) >= 2:
        chart_df = pd.DataFrame(
            delay_history,
            columns=["scheduled_time", "delay_minutes"]
        )

        chart_df["scheduled_time"] = pd.to_datetime(
            chart_df["scheduled_time"]
        )

        chart_df["date_label"] = (
            chart_df["scheduled_time"].dt.strftime("%m/%d/%y")
        )

        chart_df["delay_minutes"] = (
            chart_df["delay_minutes"].round().astype(int)
        )

        chart = alt.Chart(chart_df).mark_line(point=True).encode(
            x=alt.X(
                "date_label:N",
                title="Observation Date",
                sort=None
            ),
            y=alt.Y(
                "delay_minutes:Q",
                title="Delay (minutes)",
                axis=alt.Axis(tickMinStep=1)
            ),
            tooltip=[
                alt.Tooltip("date_label:N", title="Date"),
                alt.Tooltip("delay_minutes:Q", title="Delay", format=".0f")
            ]
        ).properties(
            title=f"Last 7 Observations — {selected_hour}:00"
        )

        st.altair_chart(chart, use_container_width=True)

    elif len(delay_history) == 1:
        st.info("More observations are needed to show a delay trend.")

# ---OVERALL DELAY GRAPH---
st.subheader("📊 Overall Delay Patterns")

hourly_data = get_hourly_delay_rates()

if hourly_data:
    hourly_df = pd.DataFrame(
        hourly_data,
        columns=["hour", "delay_rate"]
    )

    hourly_df["hour_label"] = hourly_df["hour"] + ":00"

    hourly_chart = alt.Chart(hourly_df).mark_bar().encode(
        x=alt.X(
            "hour_label:N",
            title="Scheduled Hour",
            sort=None
        ),
        y=alt.Y(
            "delay_rate:Q",
            title="Delay Rate (%)",
            scale=alt.Scale(domain=[0, 100])
        ),
        tooltip=[
            alt.Tooltip(
                "hour_label:N",
                title="Scheduled Hour"
            ),
            alt.Tooltip(
                "delay_rate:Q",
                title="Delay Rate",
                format=".1f"
            )
        ]
    ).properties(
        title="Delay Rate by Scheduled Hour"
    )

    st.altair_chart(hourly_chart, use_container_width=True)

else:
    st.info("No delay data available yet.")

# ---HISTORY---
st.subheader("📊 History")

data = get_data()

for row in data:
    st.write(row)