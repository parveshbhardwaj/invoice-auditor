from pathlib import Path
import streamlit as st  
import yaml
import os
from yaml.loader import SafeLoader
from time import sleep


# Path(__file__).parent.parent / "configs/users.yaml"
# credentials_file = os.path.join(os.getcwd(),'configs/users.yaml')

credentials_file = Path(__file__).parent.parent / "configs/users.yaml"

#cache decorator to load credentials only once
@st.cache_resource
def load_credentials(filename):
    """Loads username/password dictionary from a JSON file."""
    if os.path.exists(filename):
        with open(filename, 'r') as f:
            return yaml.safe_load(f)
    else:
        st.error(f"Error: {filename} not found. Please create the file.")
        return {}

# Load user credentials 
user_credentials = load_credentials(credentials_file)

def authentication(username,password,credentials):
    """Simple authentication function."""
    # authentication logic
    return credentials.get(username) == password

st.title("Login Page")
username = st.text_input("Username", key="login_user_input")
password = st.text_input("Password", type="password", key="login_pass_input")
if st.button("Log in", type="primary"):
    if authentication(username, password,user_credentials):
        st.session_state["authenticated"] = True
        st.session_state["username"] = username
        st.success("Login successful!")
        sleep(0.2)
        st.rerun()
    else:
        st.error("Invalid username or password.")