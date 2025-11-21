import streamlit as st

st.set_page_config(page_title="Invoice Auditor Application", page_icon="🎈")

# Define the pages
pages = [
    st.Page("chatbot.py", title="Chatbot", icon="🏠", default=True),
    st.Page("report_dashboard.py", title="Report Dashboard", icon="📊"),
]

pg = st.navigation(pages)
pg.run()