import hashlib, hmac, os
import streamlit as st

def check_login():
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if st.session_state.logged_in:
        return True
    st.title("Canteen Analytics — Admin Login")
    st.caption("Demo login: admin / canteen123")
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", use_container_width=True)
    if submitted:
        expected_user = st.secrets.get("ADMIN_USERNAME", "admin") if hasattr(st, "secrets") else "admin"
        expected_pass = st.secrets.get("ADMIN_PASSWORD", "canteen123") if hasattr(st, "secrets") else "canteen123"
        if hmac.compare_digest(username, expected_user) and hmac.compare_digest(password, expected_pass):
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Incorrect username or password.")
    return False
