import streamlit as st
import random
import time


# Streamed response emulator
def response_generator():
    response = random.choice(
        [
            "Hello there! How can I assist you today?",
            "Hi, human! Is there anything I can help you with?",
            "Do you need help?",
        ]
    )
    for word in response.split():
        yield word + " "
        time.sleep(0.05)


st.header("Invoice Chatbot")

# Initialize chat history
if 'chat_bot' not in st.session_state:
    st.session_state['chat_bot'] = {
        'messages_history': []
    }
if 'messages_history' not in st.session_state['chat_bot']:
    st.session_state['chat_bot']['messages_history'] = []

# Display chat messages from history on app rerun
for message in st.session_state['chat_bot']['messages_history']:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Accept user input
if prompt := st.chat_input("What is up?"):
    # Add user message to chat history
    st.session_state['chat_bot']['messages_history'].append({"role": "user", "content": prompt})
    # Display user message in chat message container
    with st.chat_message("user"):
        st.markdown(prompt)

    # Display assistant response in chat message container
    with st.chat_message("assistant"):
        response = st.write_stream(response_generator())
    # Add assistant response to chat history
    st.session_state['chat_bot']['messages_history'].append({"role": "assistant", "content": response})