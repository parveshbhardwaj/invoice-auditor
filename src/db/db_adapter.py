from typing import Dict, List, Any
import os
from datetime import datetime

class DBAdapter:
    """
    Adapter class to perform specific business operations using an instance of DBManager.
    """
    def __init__(self, db_manager_instance):
        """
        Initializes the adapter with a working DBManager instance.
        """
        self.db_manager = db_manager_instance
        print("DBAdapter initialized and connected to database.")

    def save_new_invoice_transaction(self, details_data: dict, line_items_list: list):
        """
        Saves a complete new invoice record (details + line items) atomically.
        """
        print(f"Adapter: Attempting to save new invoice {details_data.get('invoice_number')}...")
        # Calls the function we defined in the DBManager earlier
        self.db_manager.insert_full_invoice_record(details_data, line_items_list)

    def process_and_save_extracted_data(self, data: Dict[str, Any], thread_id: str):
        """
        Processes the raw LangGraph result dictionary, prepares data, and saves to DB.
        """
        try :
            print(f"Adapter: Processing extracted data for thread_id: {thread_id}...")
            extracted_data_obj = data.get('extracted_data')

            validation_report_obj = data.get('validation_report') 
            validation_report_json = validation_report_obj.model_dump() if validation_report_obj is not None else {}

            status = data.get('status')

            # Only proceed if we have valid status 
            if status not in ['Approved', 'ManualReview', 'Rejected']:
                print(f"Adapter: Invalid or missing status '{status}'. Aborting DB save.")
                return False
            
            if extracted_data_obj:
                print(f"Adapter: Processing LangGraph result for saving...{extracted_data_obj}")

                # Convert Pydantic models to standard dictionaries
                if type(extracted_data_obj) != dict:
                    invoice_details_dict = extracted_data_obj.model_dump()
                else:
                    invoice_details_dict = extracted_data_obj
                print(f"Adapter: Converted extracted data to dict: {invoice_details_dict}")
                line_items_list = invoice_details_dict.pop('line_items', []) # Extract line items

                print("---------------------------------")
                print(f"Adapter: Prepared invoice details and {invoice_details_dict} for DB save.")
                print("---------------------------------")
                print(f"Adapter: Prepared line items: {line_items_list} for DB save.")
                print("---------------------------------")
                # Add required metadata and default missing fields
                invoice_details_dict['thread_id'] = thread_id
                
                invoice_details_dict['status'] = status

                # Get just the filename (e.g., invoice-001.pdf)
                invoice_details_dict['invoice_name'] = data.get('invoice_name', '')
                invoice_details_dict['invoice_path'] = data.get('invoice_path', '')
                
                invoice_details_dict['user_id'] = data.get('user_id', '') 
                invoice_details_dict['creation_date'] =  datetime.now().isoformat()
                invoice_details_dict['modification_date'] =  datetime.now().isoformat()
                invoice_details_dict['language'] = data.get('language', None)
                invoice_details_dict['recommendation'] = validation_report_json.get('recommendation', None)
                invoice_details_dict['translation_confidence'] = validation_report_json.get('translation_confidence')
                invoice_details_dict['descrepancy_summary'] = validation_report_json.get('discrepancy_summary')
                invoice_details_dict['missing_fields'] = data.get('missing_fields') 
                invoice_details_dict['human_review'] = data.get('human_review', False)
                invoice_details_dict['human_feedback_message'] = data.get('human_feedback_message', None)

                interrupt_object = data.get('__interrupt__', None) # Get the Interrupt object instance
                print(f"Adapter: Retrieved interrupt object: {interrupt_object} for DB save.")
                if interrupt_object and hasattr(interrupt_object, 'value'):
                    invoice_details_dict['interrupt_message'] = interrupt_object.value.get('message', '')
    
                # Final prepared Invoice details dict
                print(f"Adapter: Final invoice details dict for DB: {invoice_details_dict}")
                print("---------------------------------")
                # Call the internal DB manager function
                self.db_manager.upsert_full_invoice_record(
                    details_data=invoice_details_dict, 
                    line_items_list=line_items_list
                )
                return True

            else:
                print(f"DB_Adapter: Skipping DB save due to error in data prepartion.")
                return False
        except Exception as e:
            print(f"Adapter: Exception during processing and saving extracted data for thread_id {thread_id}: {e}")
            return False


    def retrieve_user_invoices(self, user_id: str):
        """
        Fetches all interrupted invoices and line items for a specific user ID 
        and restructures the flat data into a list of grouped invoice objects.
        """
        print(f"Adapter: Retrieving interrupted data for User ID: {user_id}")
        
        # Calls the function in DBManager that returns a flat list of dictionaries/tuples
        flat_records = self.db_manager.fetch_data_for_user(user_id)
        
        if not flat_records:
            return [] # Return an empty list if no records are found

        # Data Restructuring Logic
        invoices_grouped = {}

        for record in flat_records:
            thread_id = record['thread_id']

            if thread_id not in invoices_grouped:
                # First time seeing this invoice ID: initialize the main invoice object
                # Filter out the flat line item keys when creating the header dict
                invoice_header = {
                    key: value for key, value in record.items() 
                    if key not in ['item_code', 'item_description', 'qty', 'unit_price', 'line_total']
                }
                # Rename 'item_description' back to 'description' if your DB uses that key name for the line items
                invoice_header['line_items'] = [] # Add an empty list for nesting items
                invoices_grouped[thread_id] = invoice_header
            
            # Extract line item details for the current record
            line_item = {
                "item_code": record.get('item_code'),
                # Adjust 'item_description' key name to 'description' in the output JSON
                "description": record.get('item_description'), 
                "qty": record.get('qty'),
                "unit_price": record.get('unit_price'),
                # Adjust 'line_total' key name to 'total' in the output JSON
                "total": record.get('line_total') 
            }
            
            # Append the specific line item to the correct invoice's list
            invoices_grouped[thread_id]['line_items'].append(line_item)

        # Convert the grouped dictionary values into a final list format
        final_invoices_list = list(invoices_grouped.values())
        
        # This returns the exact list of dictionaries you can directly jsonify in FastAPI
        return final_invoices_list
    
    def mark_invoice_as_processed(self, user_id, invoice_number):
        """
        Marks a specific invoice record as 'processed'.
        """
        print(f"Adapter: Marking invoice {invoice_number} as 'processed'.")
        # Calls the status update function we defined in the DBManager earlier
        self.db_manager.update_invoice_status(user_id, invoice_number, 'processed')

    def close_adapter_connection(self):
        """
        Closes the underlying database connection via the manager instance.
        """
        print("Adapter: Closing database connection.")
        self.db_manager.close()

    def get_checkpoint_saver(self):
        """
        Retrieves the checkpoint saver from the DB manager.
        """
        return self.db_manager.get_checkpoint_saver()

