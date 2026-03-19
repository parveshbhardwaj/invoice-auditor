import streamlit as st
import pandas as pd
import requests
import json
import datetime

# Session State Initializations (rest remain the same)
if 'api_data' not in st.session_state:
    st.session_state['api_data'] = None
if 'selected_invoice' not in st.session_state:
    st.session_state['selected_invoice'] = None

# Function to Call API (Remains the same as before)
def call_api():
    """
    Make an API call based on the logged-in username and stores the result in session state.
    """
    username = st.session_state.get('username')
    if not username:
        st.error("Error: User is not logged in. Cannot fetch data.")
        return

    api_url = f"http://localhost:8001/user-invoices/{username}"
    
    try:
        response = requests.get(api_url)
        if response.status_code == 200:
            data = response.json()
            if not data:
                st.info(f"No invoices found for user: {username}")
                st.session_state['api_data'] = {}
                return

            # Data is already consolidated into a list of invoice objects by your API adapter
            grouped_data = {item['invoice_name']: item for item in data}
            st.session_state['api_data'] = grouped_data
            st.success(f"Invoice data fetched successfully for {username}!")
        else:
            st.error(f"Failed to fetch data: Status code {response.status_code}")
            st.session_state['api_data'] = {}
            
    except requests.exceptions.RequestException as e:
        st.error(f"An error occurred during invoice data call: {e}")
        st.session_state['api_data'] = {}


# Function to Save Data to API
def save_data_to_api(original_invoice_data,edited_line_items, review_status):
    """
    Collects all edited data from the UI state and sends it to the API endpoint.
    """
    username = st.session_state.get('username')
    print(f"Preparing to save data for user: {username}")
    print(f"Edited Line Items: {edited_line_items}")
    if not username:
        st.error("Error: User is not logged in. Cannot save data.")
        return

    st.write(f"Attempting to save data for user {username} with status: {review_status}")

    # Collect updated main invoice fields from text inputs
    # These values are retrieved from session_state using their unique keys
    updated_vendor_name = st.session_state[f"vendor_{original_invoice_data['thread_id']}"]
    updated_invoice_date = st.session_state[f"invoice_date_{original_invoice_data['thread_id']}"]
    updated_total_amount = st.session_state[f"total_{original_invoice_data['thread_id']}"] # May need type conversion later
    feedback_message = st.session_state.get(f"comments_{original_invoice_data['thread_id']}", "")
    # Construct the full payload dictionary ---
    full_invoice_payload = original_invoice_data.copy()
    
    # Overwrite fields that were edited in the UI
    full_invoice_payload['vendor_name'] = updated_vendor_name
    full_invoice_payload['invoice_date'] = updated_invoice_date
    full_invoice_payload['total_amount'] = float(updated_total_amount) # Ensure total is float/int
    full_invoice_payload['status'] = review_status # Update the status based on button click
    full_invoice_payload['line_items'] = edited_line_items.to_json(orient='records') # Include the edited line items
    # update the modification date
    full_invoice_payload['modification_date'] = datetime.datetime.now().isoformat()
    # full_invoice_payload['thread_id'] = '1f0d3e96-113c-691c-800c-ca1fd20b2f6d'

    # update the message field with review comments
    full_invoice_payload['human_feedback_message'] = feedback_message
    
    print(f"Prepared payload for submission: {json.dumps(full_invoice_payload, indent=2)}")

    # Convert the full Python dictionary to a JSON string
    # json_payload = json.dumps(submission_payload, indent=2)

    api_save_url = "http://localhost:8001/resume-workflow" 
    
    try:
        # Send the updated data back to the API
        response = requests.post(api_save_url, json=full_invoice_payload, headers={'Content-Type': 'application/json'})
        # Handle Success/Failure, raise an error for bad status codes
        response.raise_for_status()  

        st.success(f"Successfully saved updated data for user '{username}' as '{review_status}'.")
        # st.json(full_invoice_payload) # Display full payload for debugging

    except requests.exceptions.RequestException as e:
        st.error(f"An error occurred during API submission: {e}")


# Function to Handle Dropdown Change
def on_invoice_change():
    """Updates the selected invoice file in session state when the dropdown value changes."""
    # This triggers a rerun of the script, updating the displayed UI elements
    st.session_state['selected_invoice'] = st.session_state['invoice_selectbox']


# Streamlit UI Layout
st.title("Invoice Auditor Report Dashboard")
st.set_page_config(page_title="Invoice Auditor Application", page_icon="📑")

# if st.button("Retrieve Invoice Data", help="Click here to retrieve invoice data"):
#     call_api()
def load_page():

    
    if st.session_state['api_data']:
        keys = list(st.session_state['api_data'].keys())

        if not keys:
            st.warning("No invoice data available.")
        else:
            st.selectbox(
                "Select Invoice:",
                options=keys,
                key='invoice_selectbox',
                on_change=on_invoice_change,
                index=0
            )

            if st.session_state['selected_invoice'] is None:
                st.session_state['selected_invoice'] = keys[0]

            selected_invoice_name = st.session_state['selected_invoice']
            # Get the complete invoice dictionary for the selected invoice name
            invoice_data_for_display = st.session_state['api_data'][selected_invoice_name]

            # Display Status
            display_status = None
            if invoice_data_for_display['status'] == 'ManualReview':
                display_status = 'Requires Human Review'
            elif invoice_data_for_display['status'] == 'Approved' and invoice_data_for_display.get('human_review', False):
                display_status = 'Approved after Human Review'
            elif invoice_data_for_display['status'] == 'Rejected' and invoice_data_for_display.get('human_review', False):
                display_status = 'Rejected after Human Review'
            else:
                display_status = invoice_data_for_display['status']

            if display_status:
                st.text(f"Invoice Status: **{display_status}**")
            
            st.markdown("---")
            # Determine if the UI should be editable 
            is_editable = invoice_data_for_display['status'] == 'ManualReview'

            # Display the UI Fields 
            col1, col2, col3 = st.columns(3)
            with col1:
                # Use unique keys that link to session state
                st.text_input("Vendor Name", value=invoice_data_for_display['vendor_name'], key=f"vendor_{invoice_data_for_display['thread_id']}", disabled=not is_editable)
                st.text_input("Invoice Date", value=invoice_data_for_display['invoice_date'], key=f"invoice_date_{invoice_data_for_display['thread_id']}",disabled=not is_editable)
            
            with col2:
                st.text_input("Total Amount", value=invoice_data_for_display['total_amount'], key=f"total_{invoice_data_for_display['thread_id']}",disabled=not is_editable)
                st.text_input("Currency", value=invoice_data_for_display['currency'], key=f"curr_{invoice_data_for_display['thread_id']}",disabled=not is_editable)
    
            with col3:
                # message_data = json.loads(invoice_data_for_display['message'])
                st.text_input("Language", value=invoice_data_for_display['language'], key=f"lang_{invoice_data_for_display['thread_id']}",disabled=not is_editable)
    
            st.markdown("---")
            st.subheader("Line Items")

            df_line_items = pd.DataFrame(invoice_data_for_display['line_items'])

            # Store the editor's output in session state automatically using its key
            edited_line_items = st.data_editor(
                df_line_items,
                key=f"editor_{invoice_data_for_display['thread_id']}", # Unique key for session state
                num_rows="dynamic",
                width="stretch",
                disabled=not is_editable
            )
            
            if invoice_data_for_display['descrepancy_summary']:
                st.subheader("Discrepancy Summary")
                st.markdown(invoice_data_for_display['descrepancy_summary'].encode('utf-8').decode('unicode_escape'))

            # Action Buttons
            if is_editable:
                st.text_area("Review Comments:", key=f"comments_{invoice_data_for_display['thread_id']}")
                
                # if st.button("Save", help="Save the invoice after review"):
                #     save_data_to_api(invoice_data_for_display,edited_line_items, "Reviewed")

                approve_col, reject_col = st.columns(2)            
                with approve_col:
                    # Pass the currently displayed invoice data dictionary to the save function
                    if st.button("Approve"):
                        save_data_to_api(invoice_data_for_display,edited_line_items, "Approved")
                        
                with reject_col:
                    # Pass the currently displayed invoice data dictionary to the save function
                    if st.button("Reject"):
                        save_data_to_api(invoice_data_for_display,edited_line_items, "Rejected")
                
if st.session_state.get('username'):
    call_api() 
    load_page()