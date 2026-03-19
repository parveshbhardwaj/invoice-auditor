import sqlite3

create_script = """
-- Table to store the state of invoice processing
        CREATE TABLE IF NOT EXISTS invoice_details (
                thread_id TEXT PRIMARY KEY,
                user_id TEXT,
                invoice_path TEXT,
                invoice_name TEXT,
                invoice_date TEXT,
                status TEXT,  
                vendor_name TEXT,
                po_number TEXT,
                currency TEXT, 
                total_amount REAL,
                interrupt_message TEXT,
                human_feedback_message TEXT,
                human_review BOOLEAN,
                recommendation TEXT,
                language TEXT,
                translation_confidence REAL, 
                descrepancy_summary TEXT,
                missing_fields TEXT,
                creation_date TEXT ,
                modification_date TEXT
            );
        CREATE TABLE IF NOT EXISTS invoice_line_items (
                user_id TEXT,
                invoice_name TEXT,
                item_code TEXT,  
                description TEXT ,
                qty REAL,
                unit_price REAL,
                total REAL,
                FOREIGN KEY (user_id, invoice_name) REFERENCES invoice_details(user_id, invoice_name)
            );
            """
try:
    with sqlite3.connect('invoice_auditor.db') as conn:
        cursor = conn.cursor()
        cursor.executescript(create_script)
        print("Database and tables : 'invoice_details' and 'invoice_line_items' created successfully.")
        conn.commit()
except sqlite3.OperationalError as e:
    print(f"Error connecting to or creating database: {e}")