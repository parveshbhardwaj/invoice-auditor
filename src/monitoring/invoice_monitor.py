import time
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class FileMonitor(FileSystemEventHandler):

    def __init__(self,queue):
        super().__init__()
        self.detected_files_queue = queue

    """
    A FileMonitor that is triggered when a new file is created (or overwritten).
    It prints the complete path and waits for the file to be fully written.
    """
    def on_created(self, event):
        # We only care about files, not directory creation events
        # if not event.is_directory:
        full_path = os.path.abspath(event.src_path)
        print(f"Detected new file creation: {full_path}")
        # Wait briefly to ensure the file handle is released and writing is likely complete
        is_file_stable = self.wait_for_file_completion(full_path)
        extension = os.path.splitext(full_path)[1]
        if is_file_stable and extension.lower() in ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.docx']:
            # Only put the path in the queue if the file is confirmed stable/complete and matches supported types
            self.detected_files_queue.put(full_path)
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

class InvoiceMonitor():
    def __init__(self,path_to_watch,detected_files_queue):
        self.path_to_watch = path_to_watch
        self.detected_files_queue = detected_files_queue
        self.observer = None

    def start_invoice_monitor(self):
        """
        Sets up the watchdog observer and runs it in a background thread and return it.
        """
        # Check if the specified monitor path exists
        if not os.path.isdir(self.path_to_watch):
            print(f"Error: Directory not found at {os.path.abspath(self.path_to_watch)}")
            return None
        
        file_monitor = FileMonitor(self.detected_files_queue)
        self.observer = Observer()
        # Schedule the monitor for the path, recursive=True means all sub folders are monitored
        self.observer.schedule(file_monitor, self.path_to_watch, recursive=True)
        
        # Start the observer in its own thread
        self.observer.start()
        print(f"Invoice monitoring incoming folder ... : {os.path.abspath(self.path_to_watch)} (Press Ctrl+C to stop)")
        return self.observer
    
    def stop(self):
        if self.observer: self.observer.stop()

    def join(self):
        if self.observer: self.observer.join()