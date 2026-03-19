import sqlite3
import msgpack
import json

db_path = 'invoice_auditor.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Execute a query to fetch the BLOB data from a specific table/column
cursor.execute("SELECT checkpoint FROM checkpoints")

print("Starting results iteration")
count = 0
for row in cursor:
    # Each 'row' is a tuple. The first (and only) element is the BLOB data.
    msgpack_blob = row[0]

    try:
        # Decode the msgpack bytes into a readable Python object
        # Use raw=False if you expect standard UTF-8 strings
        decoded_data = msgpack.unpackb(msgpack_blob, raw=False)

        # Print the decoded data in a readable JSON format, separated for clarity
        print(f"\n--- Result {count + 1} ---")
        print(json.dumps(decoded_data, indent=4))
        count += 1

    except msgpack.exceptions.UnpackException as e:
        print(f"\nError decoding msgpack data for row: {e}")

print(f"\n--- Finished. Total items printed: {count} ---")

conn.close()