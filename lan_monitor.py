import tkinter as tk
import subprocess
import re
import threading
import time
import json
import os
import queue

# Config file path
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "x": 100,
        "y": 100,
        "always_on_top": True,
        "collapsed": False
    }

def save_config(config_data):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(config_data, f, indent=4)
    except Exception:
        pass

def get_speed_info(speed_bps, status):
    """
    Returns text, color, label, and glow parameters based on negotiated speed.
    Compatible with Windows 7 WMI output.
    """
    # WMI returns 9223372036854775807 or 0 or status != 2 when disconnected
    if status != 2 or speed_bps == 9223372036854775807 or speed_bps <= 0:
        return {
            "text": "Disconnected",
            "color": "#FF453A",  # Apple Red
            "label": "✕"
        }
    
    mbps = speed_bps / 1_000_000
    
    if mbps >= 900:  # 1 Gbps or higher
        gbps = mbps / 1000
        speed_text = f"{gbps:.1f} Gbps" if gbps % 1 != 0 else f"{int(gbps)} Gbps"
        return {
            "text": speed_text,
            "color": "#30D158",  # Apple Green
            "label": "1G"
        }
    elif mbps >= 90:  # 100 Mbps
        return {
            "text": f"{int(mbps)} Mbps",
            "color": "#FFD60A",  # Apple Yellow
            "label": "100"
        }
    else:  # 10 Mbps
        return {
            "text": f"{int(mbps)} Mbps",
            "color": "#FF9F0A",  # Apple Orange
            "label": "10"
        }

def get_glow_colors(color):
    """Pre-calculated color blends on `#1C1C1E` dark background to simulate transparency-free glow."""
    if color == "#30D158":  # Green
        return {"ring1": "#26763B", "ring2": "#204027"}
    elif color == "#FFD60A":  # Yellow
        return {"ring1": "#8D7914", "ring2": "#49411A"}
    elif color == "#FF9F0A":  # Orange
        return {"ring1": "#8D5D14", "ring2": "#49361A"}
    else:  # Red
        return {"ring1": "#8D302C", "ring2": "#492423"}


class NetworkMonitorThread(threading.Thread):
    def __init__(self, data_queue):
        super().__init__()
        self.data_queue = data_queue
        self.daemon = True
        self.running = True
        # Regex to parse Custom WMI output line: NAME:Intel...|SPEED:1000000000|STATUS:2
        self.pattern = re.compile(r"NAME:(?P<name>.*?)\|SPEED:(?P<speed>\d*?)\|STATUS:(?P<status>\d*)")

    def run(self):
        while self.running:
            try:
                # WMI query through powershell (Windows 7 Compatible)
                # We filter out virtual adapters, bluetooth, wireless, and WAN miniports
                cmd = [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "Get-WmiObject Win32_NetworkAdapter | "
                    "Where-Object { $_.AdapterType -eq 'Ethernet 802.3' -and "
                    "$_.Description -notmatch 'VMware|Virtual|VirtualBox|Bluetooth|Loopback|Wireless|Wi-Fi|WLAN|802.11|Miniport' } | "
                    "ForEach-Object { write-host ('NAME:' + $_.Name + '|SPEED:' + $_.Speed + '|STATUS:' + $_.NetConnectionStatus) }"
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                
                adapters = []
                for line in result.stdout.splitlines():
                    match = self.pattern.match(line)
                    if match:
                        name = match.group("name")
                        speed_str = match.group("speed")
                        status_str = match.group("status")
                        
                        speed = int(speed_str) if speed_str else 0
                        status = int(status_str) if status_str else 7
                        adapters.append({
                            "name": name,
                            "speed": speed,
                            "status": status
                        })
                
                # Selection logic:
                # 1. Prefer connected adapter (status == 2)
                # 2. Otherwise, first detected physical adapter
                selected = None
                for adapter in adapters:
                    if adapter["status"] == 2:
                        selected = adapter
                        break
                
                if not selected and adapters:
                    selected = adapters[0]
                
                if selected:
                    self.data_queue.put((selected["name"], selected["speed"], selected["status"]))
                else:
                    self.data_queue.put(("No Physical LAN Adapter Found", 0, 7))
                    
            except Exception as e:
                self.data_queue.put((f"Error: {str(e)}", 0, 7))
                
            time.sleep(3)


class LanMonitorApp:
    def __init__(self, root):
        self.root = root
        
        # Load configuration
        self.config = load_config()
        self.x = self.config.get("x", 100)
        self.y = self.config.get("y", 100)
        self.always_on_top = self.config.get("always_on_top", True)
        self.collapsed = self.config.get("collapsed", False)
        
        # Setup frameless and transparent key properties
        self.root.overrideredirect(True)
        self.root.attributes("-transparentcolor", "#123456")
        self.root.config(bg="#123456")
        self.root.attributes("-topmost", self.always_on_top)
        
        # Keep window in screen bounds
        self.x, self.y = self.validate_coords(self.x, self.y)
        
        # Initialize UI state variables
        self.current_name = "Detecting LAN Adapter..."
        self.current_speed = 0
        self.current_status = 7
        
        # Blink states for disconnected red indicator
        self.blink_visible = True
        self.blink_items = []
        self.is_red_state = False
        
        # Setup Canvas
        self.canvas = tk.Canvas(root, bg="#123456", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        
        # Dragging variables
        self.drag_start_x = 0
        self.drag_start_y = 0
        
        # Event binds for drag and drop & double click
        self.canvas.bind("<Button-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.stop_drag)
        self.canvas.bind("<Double-Button-1>", self.toggle_collapse)
        
        # Queue for thread-safe UI updates
        self.data_queue = queue.Queue()
        
        # Initial geometry set
        self.apply_geometry()
        
        # Start WMI network query thread
        self.monitor_thread = NetworkMonitorThread(self.data_queue)
        self.monitor_thread.start()
        
        # Start event loops
        self.check_queue()
        self.blink_loop()

    def validate_coords(self, x, y):
        """Ensures the window coordinates stay on the user's screen."""
        try:
            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()
            w = 240 if not self.collapsed else 50
            h = 120 if not self.collapsed else 50
            if x < 0 or x > screen_w - 50 or y < 0 or y > screen_h - 50:
                return 100, 100
            return x, y
        except Exception:
            return x, y

    def apply_geometry(self):
        """Updates window size and position based on state."""
        width = 50 if self.collapsed else 240
        height = 50 if self.collapsed else 120
        self.root.geometry(f"{width}x{height}+{self.x}+{self.y}")
        self.canvas.config(width=width, height=height)
        self.draw_ui()

    def start_drag(self, event):
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def drag(self, event):
        deltax = event.x - self.drag_start_x
        deltay = event.y - self.drag_start_y
        self.x = self.root.winfo_x() + deltax
        self.y = self.root.winfo_y() + deltay
        self.root.geometry(f"+{self.x}+{self.y}")

    def stop_drag(self, event):
        self.config["x"] = self.x
        self.config["y"] = self.y
        save_config(self.config)

    def toggle_collapse(self, event=None):
        self.collapsed = not self.collapsed
        self.config["collapsed"] = self.collapsed
        save_config(self.config)
        self.apply_geometry()

    def toggle_always_on_top(self, event=None):
        self.always_on_top = not self.always_on_top
        self.config["always_on_top"] = self.always_on_top
        save_config(self.config)
        self.root.attributes("-topmost", self.always_on_top)
        self.draw_ui()

    def draw_rounded_card(self, x1, y1, x2, y2, radius, fill, outline, width=1):
        """Draws a custom rounded rectangle on the canvas using arcs and rectangles."""
        # Corners
        self.canvas.create_arc(x1, y1, x1 + 2*radius, y1 + 2*radius, start=90, extent=90, fill=fill, outline=outline, width=width)
        self.canvas.create_arc(x2 - 2*radius, y1, x2, y1 + 2*radius, start=0, extent=90, fill=fill, outline=outline, width=width)
        self.canvas.create_arc(x1, y2 - 2*radius, x1 + 2*radius, y2, start=180, extent=90, fill=fill, outline=outline, width=width)
        self.canvas.create_arc(x2 - 2*radius, y2 - 2*radius, x2, y2, start=270, extent=90, fill=fill, outline=outline, width=width)
        
        # Inner fills
        self.canvas.create_rectangle(x1 + radius, y1, x2 - radius, y2, fill=fill, outline=fill)
        self.canvas.create_rectangle(x1, y1 + radius, x2, y2 - radius, fill=fill, outline=fill)
        
        # Borders
        self.canvas.create_line(x1 + radius, y1, x2 - radius, y1, fill=outline, width=width)
        self.canvas.create_line(x1 + radius, y2, x2 - radius, y2, fill=outline, width=width)
        self.canvas.create_line(x1, y1 + radius, x1, y2 - radius, fill=outline, width=width)
        self.canvas.create_line(x2, y1 + radius, x2, y2 - radius, fill=outline, width=width)

    def draw_ui(self):
        """Renders the appropriate interface based on collapse state."""
        self.canvas.delete("all")
        self.blink_items = []
        
        state_info = get_speed_info(self.current_speed, self.current_status)
        glow = get_glow_colors(state_info["color"])
        
        if self.collapsed:
            # Collapsed UI: Circular Bubble
            # Outer boundary circle with speed color
            self.canvas.create_oval(3, 3, 45, 45, fill="#1C1C1E", outline=state_info["color"], width=2)
            
            # Subtle inner glow
            self.canvas.create_oval(6, 6, 42, 42, fill="", outline=glow["ring1"], width=1)
            
            # Speed label inside bubble
            txt_id = self.canvas.create_text(24, 24, text=state_info["label"], fill=state_info["color"], font=("Segoe UI", 9, "bold"))
            
            # Blink if disconnected
            if state_info["color"] == "#FF453A":
                self.blink_items = [txt_id]
                self.is_red_state = True
            else:
                self.is_red_state = False
                
        else:
            # Expanded UI: Rounded Card
            self.draw_rounded_card(2, 2, 238, 118, 12, fill="#1C1C1E", outline="#2C2C2E", width=1)
            
            # Section Header Text
            self.canvas.create_text(16, 22, text="LAN SPEED MONITOR", fill="#8E8E93", font=("Segoe UI", 8, "bold"), anchor="w")
            
            # Glowing indicator circles
            r2 = self.canvas.create_oval(14, 50, 30, 66, fill=glow["ring2"], outline="")
            r1 = self.canvas.create_oval(16, 52, 28, 64, fill=glow["ring1"], outline="")
            led = self.canvas.create_oval(18, 54, 26, 62, fill=state_info["color"], outline="")
            
            # Main Speed Value Display
            self.canvas.create_text(38, 57, text=state_info["text"], fill="#FFFFFF", font=("Segoe UI", 18, "bold"), anchor="w")
            
            # Adapter description at bottom
            clean_name = self.current_name
            if len(clean_name) > 34:
                clean_name = clean_name[:31] + "..."
            self.canvas.create_text(16, 96, text=clean_name, fill="#8E8E93", font=("Segoe UI", 8), anchor="w")
            
            # Control button: Pin (Always on top)
            pin_color = "#30D158" if self.always_on_top else "#8E8E93"
            pin_btn = self.canvas.create_text(176, 21, text="📌", fill=pin_color, font=("Segoe UI", 8))
            self.canvas.tag_bind(pin_btn, "<Button-1>", self.toggle_always_on_top)
            
            # Control button: Collapse
            collapse_btn = self.canvas.create_text(198, 20, text="–", fill="#8E8E93", font=("Segoe UI", 10, "bold"))
            self.canvas.tag_bind(collapse_btn, "<Button-1>", self.toggle_collapse)
            
            # Control button: Close
            close_btn = self.canvas.create_text(220, 21, text="×", fill="#8E8E93", font=("Segoe UI", 12, "bold"))
            self.canvas.tag_bind(close_btn, "<Button-1>", lambda e: self.root.destroy())
            
            # Config hover-like effects for button text color highlights
            self.canvas.tag_bind(close_btn, "<Enter>", lambda e: self.canvas.itemconfig(close_btn, fill="#FF453A"))
            self.canvas.tag_bind(close_btn, "<Leave>", lambda e: self.canvas.itemconfig(close_btn, fill="#8E8E93"))
            self.canvas.tag_bind(collapse_btn, "<Enter>", lambda e: self.canvas.itemconfig(collapse_btn, fill="#FFFFFF"))
            self.canvas.tag_bind(collapse_btn, "<Leave>", lambda e: self.canvas.itemconfig(collapse_btn, fill="#8E8E93"))
            
            if state_info["color"] == "#FF453A":
                self.blink_items = [r2, r1, led]
                self.is_red_state = True
            else:
                self.is_red_state = False

    def check_queue(self):
        """Polls queue for network data updates sent by background thread."""
        try:
            name, speed, status = None, None, None
            # Fetch latest item in queue (discarding older updates if thread ran faster than UI loop)
            while True:
                name, speed, status = self.data_queue.get_nowait()
        except queue.Empty:
            pass
        
        if name is not None:
            # If properties changed, redraw UI
            if (self.current_name != name or 
                self.current_speed != speed or 
                self.current_status != status):
                self.current_name = name
                self.current_speed = speed
                self.current_status = status
                self.draw_ui()
                
        self.root.after(100, self.check_queue)

    def blink_loop(self):
        """Blinks red indicator when state is Disconnected."""
        if self.is_red_state and self.blink_items:
            self.blink_visible = not self.blink_visible
            state = "normal" if self.blink_visible else "hidden"
            for item in self.blink_items:
                self.canvas.itemconfig(item, state=state)
        elif not self.is_red_state and self.blink_items:
            # Make sure it's visible when not in red state
            for item in self.blink_items:
                self.canvas.itemconfig(item, state="normal")
                
        self.root.after(600, self.blink_loop)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("LAN Monitor")
    app = LanMonitorApp(root)
    root.mainloop()
