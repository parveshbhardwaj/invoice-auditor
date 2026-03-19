import streamlit as st
from yaml.loader import SafeLoader

# Initialize session state variables if they don't exist
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "username" not in st.session_state:
    st.session_state["username"] = ""

def logout():
    """Logout callback to clear session state."""
    # st.session_state["authenticated"] = False
    # st.session_state["username"] = ""
    st.session_state.clear()
    st.success("Logged out successfully!")
    st.rerun()


def main_app():
    # st.set_page_config(page_title="Invoice Auditor Application", page_icon="🎈🏠")
    st.set_page_config(page_title="Invoice Auditor Application", page_icon="📑")
    pages =[]
    
    # Add the pages based on authentication status
    if st.session_state.get('authenticated') is True:
        with st.sidebar:
            st.markdown(f"👋 Welcome, {st.session_state['username']}!")
            if st.button("Log Out", type="primary"):
                logout()
        pages.append(st.Page("chatbot.py", title="Chatbot", icon="🏠", default=True))
        pages.append(st.Page("report_dashboard.py", title="Report Dashboard", icon="📊"))

    else:
        pages.clear()
        st.title("Welcome to Invoice Auditor Application")
        pages.append(st.Page("login.py", title="Home", icon="🏠", default=True))
    
    pg = st.navigation(pages)
    pg.run()

# Run the main application
main_app()

