"""
PURPOSE: Thread-safe GUI Log Manager using Tkinter.
CONTEXT: Valis Core Engine / UI Layer.
"""
import threading
import queue
import logging
import os
from datetime import datetime
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class LogWindowManager:
    """
    Manages multiple Tkinter log windows running in a separate daemon thread.
    Communicates via a thread-safe Queue.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(LogWindowManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        self.queue = queue.Queue()
        self.started = False
        self.thread = None
        self.root = None
        self.windows = {} # Title -> TextWidget
        self.enabled = False
        self.closed_event = threading.Event()

    def start(self):
        """Starts the GUI thread if enabled and display is available."""
        # Check for headless environment
        if os.name == 'posix' and 'DISPLAY' not in os.environ:
            logger.warning("No DISPLAY environment variable found. GUI windows disabled.")
            return

        self.enabled = True
        if self.started:
            return

        self.started = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

    def log(self, title: str, message: str, tag: str = "INFO"):
        """Queues a log message for a specific window with a style tag."""
        if self.enabled:
            self.queue.put(("LOG", title, message, tag))

    def separator(self, title: str):
        """Adds a visual separator."""
        if self.enabled:
            self.queue.put(("SEP", title, None, None))

    def keep_alive(self):
        """Blocks the main thread until the GUI window is closed by the user."""
        if self.enabled and self.started:
            print("GUI: Waiting for user to close log windows...")
            self.closed_event.wait()

    def close(self):
        """Signals the GUI to shutdown."""
        if self.enabled:
            self.queue.put(("QUIT", None, None, None))

    def _run_loop(self):
        """Internal Tkinter mainloop."""
        try:
            import tkinter as tk
            from tkinter.scrolledtext import ScrolledText
        except ImportError:
            logger.error("Tkinter not installed. GUI disabled.")
            return

        self.root = tk.Tk()
        self.root.withdraw() # Hide the root window
        
        # Poll queue
        self._process_queue(tk, ScrolledText)
        
        self.root.mainloop()
        self.closed_event.set() # Signal that GUI is done

    def _process_queue(self, tk, ScrolledText):
        """Reads from queue and updates UI."""
        try:
            while True:
                try:
                    # Non-blocking pop
                    item = self.queue.get_nowait()
                    action = item[0]
                except queue.Empty:
                    break

                if action == "QUIT":
                    self.root.quit()
                    return

                if action == "LOG":
                    _, title, message, tag = item
                    self._ensure_window(tk, ScrolledText, title)
                    text_widget = self.windows[title]
                    
                    text_widget.configure(state='normal')
                    text_widget.insert(tk.END, f"[{datetime.now().strftime('%H:%M:%S')}] ", "TIME")
                    text_widget.insert(tk.END, message + "\n", tag)
                    text_widget.see(tk.END)
                    text_widget.configure(state='disabled')
                
                elif action == "SEP":
                    _, title, _, _ = item
                    self._ensure_window(tk, ScrolledText, title)
                    text_widget = self.windows[title]
                    text_widget.configure(state='normal')
                    text_widget.insert(tk.END, "-" * 80 + "\n", "SEP")
                    text_widget.see(tk.END)
                    text_widget.configure(state='disabled')

        except Exception as e:
            logger.error(f"GUI Error: {e}")
        
        # Schedule next check
        if self.root:
            self.root.after(100, lambda: self._process_queue(tk, ScrolledText))

    def _ensure_window(self, tk, ScrolledText, title):
        """Creates a new window if it doesn't exist."""
        if title not in self.windows:
            win = tk.Toplevel(self.root)
            win.title(f"Log: {title}")
            win.geometry("800x600")
            
            # Close handler
            def on_close():
                del self.windows[title]
                win.destroy()
                if not self.windows: # If last window closed, stop app
                    self.root.quit()
            
            win.protocol("WM_DELETE_WINDOW", on_close)
            
            # Simple styling
            text_area = ScrolledText(win, wrap=tk.WORD, font=("Consolas", 10))
            text_area.pack(expand=True, fill='both')
            
            # Dark mode colors
            text_area.configure(bg="#1e1e1e", fg="#d4d4d4", insertbackground="white")
            
            # Define Tags
            text_area.tag_config("TIME", foreground="#808080")
            text_area.tag_config("INFO", foreground="#d4d4d4")
            text_area.tag_config("PROMPT", foreground="#569cd6") # Blueish
            text_area.tag_config("RESPONSE", foreground="#6a9955") # Greenish
            text_area.tag_config("ERROR", foreground="#f44747") # Red
            text_area.tag_config("WARNING", foreground="#cca700") # Orange
            text_area.tag_config("MODEL", foreground="#c586c0", font=("Consolas", 10, "bold")) # Magenta/Pink Bold
            text_area.tag_config("SEP", foreground="#404040") # Dark Grey
            
            text_area.configure(state='disabled')
            
            self.windows[title] = text_area

# Global Access
gui_manager = LogWindowManager()
