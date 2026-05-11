import streamlit as st
from datetime import datetime

st.title("🚌 Bus Tracker Mini App")

# ---INPUT SECTION---
scheduled_time = st.text_input("Scheduled Time (HH:MM)", "10:00")
actual_time = st.text_input("Actual Time(HH:MM)", "10:03")

# ---FUNCTION TO CALCULATE DELAY---
def calculate_delay(scheduled, actual):
    fmt = "%H:%M"

    scheduled_dt = datetime.strptime(scheduled, fmt)
    actual_dt = datetime.strptime(actual, fmt)

    delay = (actual_dt - scheduled_dt).total_seconds() / 60
    return delay

# ---BUTTON---
if st.button("Calculate Delay"):
    try:
        delay = calculate_delay(scheduled_time, actual_time)

        st.success(f"Delay: {delay:.1f} minutes")

        if delay > 0:
            st.write("Bus was late")
        elif delay <0:
            st.write("Bus was early")
        else:
            st.write("On time")

    except Exception as e:
        st.error("Invalid time format, use HH:MM (eg. 10:05)")