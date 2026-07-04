# LAN Speed Monitor Widget

A beautiful, premium, and lightweight desktop widget to monitor your LAN port speed (10 Mbps, 100 Mbps, or 1 Gbps) in real-time. Fully compatible with **Windows 7, 8, 10, and 11**.

---

## 🎨 Features

- **Frameless Glassmorphic Dark Card**: Modern UI designed with a sleek `#1C1C1E` dark background, rounded borders, and clean typography.
- **Glowing LED Indicators**:
  - 🟢 **Green Glow** (`#30D158`): Connected at **1 Gbps (1G)**
  - 🟡 **Yellow Glow** (`#FFD60A`): Connected at **100 Mbps**
  - 🟠 **Orange Glow** (`#FF9F0A`): Connected at **10 Mbps**
  - 🔴 **Blinking Red Glow** (`#FF453A`): **Disconnected / No Cable**
- **Double-Click to Collapse (Interactive Bubble)**:
  - Double-click the widget to shrink it into a tiny circular bubble (`50x50` pixels) showing just the speed shorthand (`1G`, `100`, `10`, `✕`) and a glowing outline matching the speed.
  - Double-click the bubble to expand it back to the full information card.
- **Drag-and-Drop Positioning**: Click and hold anywhere on the widget or bubble to move it around your desktop.
- **State Persistence**: The widget remembers its coordinates, "Always on Top" pin status, and collapse state, saving them in a local `config.json` file.
- **Always on Top (Toggleable)**: Click the pin icon (`📌`) in the top-right corner to toggle whether the widget stays floating above other windows.

---

## 📂 Project Contents

- **`LANMonitor_x64.exe`**: Standalone 64-bit executable. Runs directly without console window or Python installation.
- **`LANMonitor_x86.exe`**: Standalone 32-bit executable. Runs directly on older 32-bit systems (commonly Windows 7).
- **`enable_startup.bat`**: Double-click this script on the target computer to configure the widget to launch automatically every time Windows boots.
- **`disable_startup.bat`**: Double-click this script to remove the widget from Windows Startup.
- **`lan_monitor.py`**: The raw Python source code of the widget.
- **`run_hidden.vbs`**: The VBScript runner used to run the Python script silently without showing a console window.
- **`start.bat`**: A simple helper script to start the VBScript runner.

---

## 🚀 How to Run

### Standalone Executable (Recommended - No Python Needed)
1. Download either **`LANMonitor_x64.exe`** (for 64-bit systems) or **`LANMonitor_x86.exe`** (for 32-bit systems).
2. Double-click the executable to launch it immediately.
3. (Optional) Run **`enable_startup.bat`** to make it run automatically on Windows boot.

---

## 🛠️ Windows 7 Compatibility details
- Uses standard WMI queries (`Win32_NetworkAdapter`) instead of modern Windows 8+ PowerShell modules (`Get-NetAdapter`).
- Does not depend on JSON parsing utilities like `ConvertTo-Json` (which is missing in default Windows 7 PowerShell 2.0).
- Standard Tkinter components ensure compatibility across Windows 7, 8, 10, and 11.
