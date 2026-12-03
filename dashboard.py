"""FaceSecure Dashboard.  Run with:  streamlit run dashboard.py"""
import os
import glob
import hmac
import pandas as pd
import streamlit as st
import config

st.set_page_config(page_title="FaceSecure Dashboard", page_icon="🛡️", layout="wide")


def check_password():
    """Require password when DASHBOARD_PASSWORD env var is set."""
    expected = config.DASHBOARD_PASSWORD
    if not expected:
        return True
    if st.session_state.get("auth_ok"):
        return True

    st.title("🛡️ FaceSecure Dashboard")
    pwd = st.text_input("Enter dashboard password", type="password")
    if pwd:
        if hmac.compare_digest(pwd, expected):
            st.session_state["auth_ok"] = True
            st.rerun()
        else:
            st.error("Incorrect password.")
    return False


if not check_password():
    st.stop()

st.title("🛡️ FaceSecure Dashboard")
st.caption("Live view of entry logs, alerts and unknown-face snapshots")


def load_logs():
    cols = ["date", "time", "name", "status", "snapshot"]
    if not os.path.exists(config.LOG_FILE):
        return pd.DataFrame(columns=cols + ["datetime"])
    df = pd.read_csv(config.LOG_FILE).fillna("")
    if df.empty:
        return pd.DataFrame(columns=cols + ["datetime"])
    df["datetime"] = pd.to_datetime(df["date"] + " " + df["time"])
    return df.sort_values("datetime", ascending=False)


def registered_people():
    if not os.path.isdir(config.KNOWN_DIR):
        return []
    return sorted(p for p in os.listdir(config.KNOWN_DIR)
                  if os.path.isdir(os.path.join(config.KNOWN_DIR, p)))


# ---------------- Sidebar ----------------
st.sidebar.header("Controls")
auto = st.sidebar.toggle("Auto-refresh every 5 seconds", value=True)
status_filter = st.sidebar.multiselect("Status", ["Authorized", "ALERT"], default=["Authorized", "ALERT"])
st.sidebar.divider()
st.sidebar.subheader("Registered people")
people = registered_people()
if people:
    for p in people:
        st.sidebar.write(f"👤 {p}")
else:
    st.sidebar.info("No one registered yet.")


# ---------------- Maintenance: delete unknown faces ----------------
def delete_unknowns():
    for p in glob.glob(os.path.join(config.SNAPSHOT_DIR, "unknown_*.jpg")):
        os.remove(p)
    if os.path.exists(config.LOG_FILE):
        d = pd.read_csv(config.LOG_FILE)
        d[d["status"] != "ALERT"].to_csv(config.LOG_FILE, index=False)
    st.session_state["confirm_del"] = False
    st.session_state["deleted"] = True


st.sidebar.divider()
st.sidebar.subheader("Maintenance")
st.sidebar.checkbox("Confirm: delete ALL unknown-face photos", key="confirm_del")
st.sidebar.button("🗑️ Delete all unknown faces", on_click=delete_unknowns,
                  disabled=not st.session_state.get("confirm_del", False))
if st.session_state.pop("deleted", False):
    st.sidebar.success("All unknown-face photos deleted.")


@st.fragment(run_every="5s" if auto else None)
def live_view():
    df = load_logs()
    if df.empty:
        st.info("No entries yet. Run `python main.py` and show a face to the camera.")
        return

    df = df[df["status"].isin(status_filter)]

    # ---- Metrics ----
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total events", len(df))
    c2.metric("Authorized entries", int((df["status"] == "Authorized").sum()))
    c3.metric("Unknown-face alerts", int((df["status"] == "ALERT").sum()))
    c4.metric("Registered people", len(people))

    # ---- Charts ----
    left, right = st.columns(2)
    with left:
        st.subheader("Events per day")
        per_day = df.groupby([df["datetime"].dt.date, "status"]).size().unstack(fill_value=0)
        st.bar_chart(per_day)
    with right:
        st.subheader("Entries per person")
        auth = df[df["status"] == "Authorized"]
        if auth.empty:
            st.write("No authorized entries yet.")
        else:
            st.bar_chart(auth["name"].value_counts())

    # ---- Log table ----
    st.subheader("Entry log")
    st.dataframe(df[["date", "time", "name", "status"]], width="stretch", hide_index=True)
    st.download_button("⬇️ Download log as CSV", df.drop(columns=["datetime"]).to_csv(index=False),
                       file_name="entry_log.csv", mime="text/csv")

    # ---- Unknown face snapshots ----
    st.subheader("🚨 Latest unknown-face snapshots")
    alerts = df[(df["status"] == "ALERT") & (df["snapshot"] != "")].head(8)
    shown = 0
    cols = st.columns(4)
    for _, row in alerts.iterrows():
        if os.path.exists(row["snapshot"]):
            cols[shown % 4].image(row["snapshot"], caption=f'{row["date"]} {row["time"]}')
            shown += 1
    if shown == 0:
        st.write("No snapshots yet.")


live_view()
