# src/utils/db_manager.py (Synchronous DB Manager - Final Version with Try-Catch)
import sqlite3
import pickle
import msgpack
import json
import traceback # Import traceback
from langgraph.checkpoint.sqlite import SqliteSaver 

class DBManager:
    def __init__(self, db_path="invoice_auditor.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.commit()
        self.checkpointer = SqliteSaver(self.conn)
        print(f"Synchronous DBManager initialized for {db_path} in WAL mode.")

    def close(self):
        self.conn.close()

    def fetch_data_for_user(self, user_id):
        """
        Fetches combined details and line items for a specific user where status is 'interrupted'.
        Returns a list of dictionaries.
        """
        # instruct to return the data in the form of row
        self.conn.row_factory = sqlite3.Row 
        cursor = self.conn.cursor()

        query = """
        SELECT 
            -- Fields from invoice_details (id)
            id.thread_id,
            id.user_id,
            id.invoice_path,
            id.invoice_name,
            id.invoice_date,
            id.status,  
            id.vendor_name,
            id.po_number,
            id.currency,
            id.total_amount,
            id.interrupt_message,
            id.human_feedback_message,
            id.human_review,
            id.recommendation,
            id.language,
            id.translation_confidence, 
            id.descrepancy_summary,
            id.missing_fields,
            id.creation_date,
            id.modification_date,
            li.item_code, 
            li.description AS item_description, -- Aliased to avoid conflict with id.description
            li.qty, 
            li.unit_price, 
            li.total AS line_total -- Aliased to avoid conflict with id.total_amount
        FROM 
            invoice_details id
        INNER JOIN 
            invoice_line_items li 
        ON 
            id.user_id = li.user_id AND id.invoice_name = li.invoice_name
        WHERE 
            id.user_id = ?
        """
        
        try:
            # user id is passed as a tuple using a trailing comma
            cursor.execute(query, (user_id,))
            records = cursor.fetchall()
            
            result_list = [dict(row) for row in records]
            return result_list
            
        except sqlite3.Error as e:
            print(f"A database error occurred while fetching combined invoice data for user {user_id}: {e}")
            return []
        finally:
            self.conn.row_factory = None 
            cursor.close()

    def upsert_full_invoice_record(self, details_data: dict, line_items_list: list):
        """
        Performs an UPSERT operation for the invoice record and its associated line items 
        within a single transaction. It deletes old line items before inserting new ones.
        """
        cursor = self.conn.cursor()
        
        # Determine the unique identifier for the invoice
        thread_id = details_data.get('thread_id')
        invoice_name = details_data.get('invoice_name')
        user_id = details_data.get('user_id')

        if not thread_id or not invoice_name or not user_id:
            print("Error: Missing thread_id or invoice_name or user_id for UPSERT operation.")
            return

        try:
            # Data Preparation for details_data
            details_data['descrepancy_summary'] = json.dumps(details_data.get('descrepancy_summary'))
            details_data['missing_fields'] = json.dumps(details_data.get('missing_fields'))

            raw_total = details_data['total_amount']
            if raw_total is not None:
                try:
                    details_data['total_amount'] = float(str(raw_total)) 
                except (ValueError, TypeError) as e:
                    print(f"Error converting total_amount '{raw_total}' to float: {e}")
                    details_data['total_amount'] = None 
            
            current_message = details_data.get('interrupt_message')
            if isinstance(current_message, dict):
                details_data['interrupt_message'] = json.dumps(current_message)
            elif current_message is None:
                 details_data['interrupt_message'] = None
            
            # Dynamic Query Generation for invoice_details (Master Record)
            details_cols_to_insert = [
                'thread_id', 'user_id','invoice_path', 'invoice_name', 'invoice_date', 'status', 
                'vendor_name', 'po_number', 'currency', 'total_amount', 'interrupt_message',
                'human_feedback_message','human_review', 'recommendation', 'language', 
                'translation_confidence', 'descrepancy_summary', 'missing_fields', 'creation_date',
                'modification_date' 
            ]
            details_values = tuple([details_data[col] for col in details_cols_to_insert])
            details_cols_str = ', '.join(details_cols_to_insert)
            details_placeholders_str = ', '.join(['?'] * len(details_cols_to_insert))

            # Generate the UPSERT clause for invoice_details
            update_cols = [col for col in details_cols_to_insert if col != 'thread_id' and col != 'creation_date']
            update_set_clause = ', '.join([f"{col}=EXCLUDED.{col}" for col in update_cols])
            
            details_query = f"""
                INSERT INTO invoice_details ({details_cols_str}) 
                VALUES ({details_placeholders_str})
                ON CONFLICT(thread_id) DO UPDATE SET 
                {update_set_clause}
            """

            cursor.execute(details_query, details_values)
            
            # To handle updates reliably we delete all existing line items for this invoice and re-insert the current list.
            # Delete existing line items for this invoice
            delete_li_query = "DELETE FROM invoice_line_items WHERE invoice_name = ? AND user_id = ?"
            cursor.execute(delete_li_query, (invoice_name,user_id))
            print(f"Deleted existing line items for invoice {invoice_name} and user {user_id} before re-inserting.")
            
            # Re-insert the new, updated list of line items
            line_item_cols_to_insert = [
                'user_id', 'invoice_name', 'item_code', 'description', 'qty', 'unit_price', 'total'
            ]
            li_cols_str = ', '.join(line_item_cols_to_insert)
            li_placeholders_str = ', '.join(['?'] * len(line_item_cols_to_insert))
            line_item_query = f"INSERT INTO invoice_line_items ({li_cols_str}) VALUES ({li_placeholders_str})"

            items_to_insert = []
            for item in line_items_list:
                items_to_insert.append(
                    (
                        details_data['user_id'], 
                        details_data['invoice_name'], 
                        item['item_code'], 
                        item['description'], 
                        float(str(item.get('qty', 0))), 
                        float(str(item.get('unit_price', 0.0))), 
                        float(str(item.get('total', 0.0)))
                    )
                )
            
            cursor.executemany(line_item_query, items_to_insert)
            self.conn.commit()
            print(f"DB_Manager: Successfully UPSERTED Invoice {invoice_name} (Thread {thread_id}) and {len(line_items_list)} line items.")

        except sqlite3.Error as e:
            print(f"DB_Manager: A database error occurred. Transaction rolled back: {e}")
            self.conn.rollback()
        finally:
            cursor.close()

    def get_checkpoint_saver(self):
        return self.checkpointer
