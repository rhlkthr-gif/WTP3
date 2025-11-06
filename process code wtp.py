
import streamlit as st
import time
import random
import plotly.graph_objects as go
import matplotlib.pyplot as plt

# --- Page Config ---
st.set_page_config(page_title="Realistic Water Treatment SCADA", layout="wide")

# --- Tabs ---
tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Trend Graphs", "Controls", "Alarms"])

# --- Session State ---
if "running" not in st.session_state:
    st.session_state.running = False
if "tank_levels" not in st.session_state:
    st.session_state.tank_levels = {"Intake": 50, "MBR1": 60, "MBR2": 70, "Sludge": 30, "Backwash": 40}
if "pressures" not in st.session_state:
    st.session_state.pressures = []
if "alarms" not in st.session_state:
    st.session_state.alarms = []
if "cycle_count" not in st.session_state:
    st.session_state.cycle_count = 0
if "pump_speeds" not in st.session_state:
    st.session_state.pump_speeds = {}

# --- Sidebar Controls ---
st.sidebar.header("Setpoints & Simulation")
low_setpoint = st.sidebar.number_input("Low Tank Level (%)", 0.0, 100.0, 20.0)
high_setpoint = st.sidebar.number_input("High Tank Level (%)", 0.0, 100.0, 80.0)
pressure_setpoint = st.sidebar.number_input("Pressure Setpoint (bar)", 0.0, 10.0, 5.0)
cycles = st.sidebar.number_input("Simulation Cycles", 1, 100, 20)

manual_pump = st.sidebar.radio("Main Pump Control", ["Auto", "ON", "OFF"], index=0)
start_button = st.sidebar.button("▶ Start Simulation")
stop_button = st.sidebar.button("⏹ Stop Simulation")

if start_button:
    st.session_state.running = True
    st.session_state.alarms.clear()
    st.session_state.pressures.clear()
    st.session_state.cycle_count = 0
    st.session_state.pump_speeds.clear()

if stop_button:
    st.session_state.running = False

# --- Simulation Logic ---
def simulate_cycle():
    st.session_state.cycle_count += 1
    pressure = random.uniform(2, 8)
    st.session_state.pressures.append(pressure)

    # Assign pump speeds if ON
    pumps = ["Main1", "Main2", "Main3", "Alum", "Chlorine"] + [f"Filter{i+1}" for i in range(4)]
    for pump in pumps:
        if manual_pump == "ON":
            st.session_state.pump_speeds[pump] = random.randint(50, 100)
        else:
            st.session_state.pump_speeds[pump] = 0

    # Tank level changes proportional to main pump speed
    main_speed = max(st.session_state.pump_speeds["Main1"], st.session_state.pump_speeds["Main2"], st.session_state.pump_speeds["Main3"])
    for tank in st.session_state.tank_levels:
        change = (main_speed / 100) * random.uniform(-2, 2)
        st.session_state.tank_levels[tank] = max(0, min(100, st.session_state.tank_levels[tank] + change))

    # Backwash logic: every 5 cycles
    backwash_active = st.session_state.cycle_count % 5 == 0
    if backwash_active:
        st.session_state.tank_levels["Sludge"] = min(100, st.session_state.tank_levels["Sludge"] + 5)

    # Alarms
    alarm_text = ""
    for tank, level in st.session_state.tank_levels.items():
        if level < low_setpoint:
            alarm_text += f"⚠ {tank} too LOW! "
        if level > high_setpoint:
            alarm_text += f"⚠ {tank} too HIGH! "
    if pressure > pressure_setpoint:
        alarm_text += "⚠ Pressure too HIGH!"
    if st.session_state.tank_levels["Sludge"] > 90:
        alarm_text += "⚠ Sludge Tank Overflow!"
    if alarm_text:
        st.session_state.alarms.append(alarm_text)

    return backwash_active

# --- Overview Tab ---
with tab1:
    st.header("Plant Overview - Realistic Mimic Diagram")

    fig = go.Figure()

    # Tank positions
    tank_positions = {
        "Intake": (0.05, 0.8),
        "MBR1": (0.05, 0.5),
        "MBR2": (0.05, 0.2),
        "Sludge": (0.8, 0.8),
        "Backwash": (0.8, 0.5)
    }

    # Draw tanks
    for tank, pos in tank_positions.items():
        level = st.session_state.tank_levels[tank]
        fig.add_shape(type="rect", x0=pos[0], y0=pos[1]-0.15, x1=pos[0]+0.15, y1=pos[1]+0.15,
                      line=dict(color="white"), fillcolor="blue" if level > 0 else "gray")
        fig.add_annotation(x=pos[0]+0.075, y=pos[1]+0.18, text=f"{tank}: {level:.1f}%", showarrow=False, font=dict(color="white"))

    # Main pumps with speed
    pump_positions = [(0.3, 0.8), (0.3, 0.5), (0.3, 0.2)]
    for i, pos in enumerate(pump_positions):
        speed = st.session_state.pump_speeds.get(f"Main{i+1}", 0)
        color = f"rgba(0,{speed*2},0,1)" if speed > 0 else "red"
        fig.add_shape(type="circle", x0=pos[0]-0.03, y0=pos[1]-0.03, x1=pos[0]+0.03, y1=pos[1]+0.03, fillcolor=color)
        fig.add_annotation(x=pos[0], y=pos[1]+0.06, text=f"{speed}%", showarrow=False, font=dict(color="white"))

    # Dosing pumps with speed
    alum_pos = (0.5, 0.65)
    chlorine_pos = (0.5, 0.35)
    for name, pos in [("Alum", alum_pos), ("Chlorine", chlorine_pos)]:
        speed = st.session_state.pump_speeds.get(name, 0)
        color = f"rgba({speed*2},150,0,1)" if speed > 0 else "gray"
        fig.add_shape(type="rect", x0=pos[0]-0.05, y0=pos[1]-0.05, x1=pos[0]+0.05, y1=pos[1]+0.05, fillcolor=color)
        fig.add_annotation(x=pos[0], y=pos[1]+0.06, text=f"{name}: {speed}%", showarrow=False, font=dict(color="white"))

    # Filter beds with speed
    filter_start_x = 0.55
    filter_y = 0.15
    backwash_active = st.session_state.cycle_count % 5 == 0
    for i in range(4):
        x0 = filter_start_x + i * 0.08
        speed = st.session_state.pump_speeds.get(f"Filter{i+1}", 0)
        color = f"rgba(0,{speed*2},150,1)" if speed > 0 else "gray"
        fig.add_shape(type="rect", x0=x0, y0=filter_y, x1=x0+0.06, y1=filter_y+0.12, fillcolor=color)
        fig.add_annotation(x=x0+0.03, y=filter_y+0.14, text=f"F{i+1}: {speed}%", showarrow=False, font=dict(color="white"))
        if backwash_active:
            fig.add_annotation(x=x0+0.03, y=filter_y+0.06, text="Backwash", showarrow=False, font=dict(color="yellow"))

    # Animated arrows for water flow
    arrow_color = "lime" if manual_pump == "ON" and (len(st.session_state.pressures) % 2 == 0) else "white"
    for y in [0.8, 0.5, 0.2]:
        for offset in [0.2, 0.25]:
            fig.add_shape(type="line", x0=offset, y0=y, x1=offset+0.05, y1=y, line=dict(color=arrow_color, width=4))

    fig.update_layout(width=1100, height=750, paper_bgcolor="navy", plot_bgcolor="navy",
                      xaxis=dict(visible=False), yaxis=dict(visible=False))
    st.plotly_chart(fig, use_container_width=True)

# --- Trend Graphs Tab ---
with tab2:
    st.header("📈 Trend Graphs")
    if st.session_state.pressures:
        fig, ax = plt.subplots()
        ax.plot(st.session_state.pressures, label="Pressure (bar)", color="green")
        ax.set_xlabel("Cycle")
        ax.set_ylabel("Pressure")
        ax.legend()
        st.pyplot(fig)
    else:
        st.info("Start simulation to see trends.")

# --- Controls Tab ---
with tab3:
    st.header("Manual Controls & Setpoints")
    st.write(f"Low Level Setpoint: {low_setpoint}%")
    st.write(f"High Level Setpoint: {high_setpoint}%")
    st.write(f"Pressure Setpoint: {pressure_setpoint} bar")
    st.write(f"Pump Control: {manual_pump}")

# --- Alarms Tab ---
with tab4:
    st.header("Active Alarms")
    if st.session_state.alarms:
        for alarm in st.session_state.alarms[-5:]:
            st.error(alarm)
    else:
        st.success("No active alarms.")

# --- Run Simulation ---
if st.session_state.running:
    for _ in range(cycles):
        backwash_active = simulate_cycle()
        time.sleep(1)
        st.experimental_rerun()
