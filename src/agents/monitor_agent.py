import time
import os
import queue
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# A thread-safe queue to store detected file paths
detected_files_queue = queue.Queue()

class InvoiceMonitor(FileSystemEventHandler):
    """
    A InvoiceMonitor that is triggered when a new file is created (or overwritten).
    It prints the complete path and waits for the file to be fully written.
    """
    def on_created(self, event):
        # We only care about files, not directory creation events
        if not event.is_directory:
            full_path = os.path.abspath(event.src_path)
            # Wait briefly to ensure the file handle is released and writing is likely complete
            is_file_stable = self.wait_for_file_completion(full_path)

            if is_file_stable:
                # Only put the path in the queue if the file is confirmed stable/complete
                detected_files_queue.put(full_path)
                print(f"New or overwritten file detected: {full_path}")
            else:
                # Log that we skipped the file because it was deleted during the copy process
                print(f"[Skipped] File was deleted during writing: {full_path}")
            

    def wait_for_file_completion(self, filepath):
        """
        Pauses the script until the file size stabilizes. The trade-off 
        here is made for reliability and safety over raw speed.
        This helps ensure the file is fully written before processing it.
        """
        last_size = -1
        while True:
            # Check if the file still exists (it might be deleted quickly)
            if not os.path.exists(filepath):
                print(f"Warning: File disappeared during write process: {filepath}")
                return False 
            
            try:
                current_size = os.path.getsize(filepath)
                if current_size == last_size:
                    # Size hasn't changed in the last 0.5 seconds, assume writing is done
                    return True
                else:
                    last_size = current_size
                    # Wait half a second before checking again to ensure the stability
                    time.sleep(0.5)
            except OSError:
                # Handle cases where file is momentarily inaccessible during an OS operation
                time.sleep(0.1)


def start_invoice_monitor(path_to_watch):
    """
    Sets up the watchdog observer and runs it in a background thread and return it.
    """
    # Check if the specified monitor path exists
    if not os.path.isdir(folder_to_watch):
        print(f"Error: Directory not found at {os.path.abspath(folder_to_watch)}")
        return None
    
    invoice_monitor = InvoiceMonitor()
    observer = Observer()
    # Schedule the monitor for the path, recursive=False means only the specified folder is monitored
    observer.schedule(invoice_monitor, path_to_watch, recursive=False)
    
    # Start the observer in its own thread
    observer.start()
    print(f"Invoice monitoring incoming folder ... : {os.path.abspath(path_to_watch)} (Press Ctrl+C to stop)")
    return observer

if __name__ == "__main__":
    
    folder_to_watch = r'./data/incoming' 
    
    # Start the monitor in the background
    observer_instance = start_invoice_monitor(folder_to_watch)

    # Check if the observer started successfully
    if observer_instance is None:
        print("Failed to start the invoice monitor. Exiting.")
        exit(1)

    try:
        print("\nMain application loop is running. Waiting for files in the queue...")
        while True:
            # Check the queue for new file paths every 100ms
            try:
                # This call waits up to 0.1 seconds (timeout)
                new_file_path = detected_files_queue.get(block=True, timeout=0.1)
                
                print(f"[Main Process] Retrieved file path from queue: {new_file_path}")
        
                # TODO : Call LangGraph extraction workflow here

            except queue.Empty:
                # This happens every 0.1s when no new files are detected
                pass 
            
            # TODO : Call Langgraph workflow here
            time.sleep(0.5) 

    except KeyboardInterrupt:
        print("\nProgram stopped by user. Shutting down observer.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        # Ensure the observer is cleanly shut down when the main program exits
        observer_instance.stop()
        observer_instance.join()