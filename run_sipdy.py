"""
run_sipdy.py — Sipdy Unified Launcher
=====================================
Launches both the Sipdy Voice Assistant (terminal) 
and the Sipdy Web UI (browser) simultaneously.
"""

import subprocess
import time
import webbrowser
import sys

def launch():
    print("[Sipdy] Initializing...")
    
    # 1. Start the Web API in the background
    print("[Web API] Launching Web Engine (http://localhost:8000)...")
    web_api = subprocess.Popen([sys.executable, "web_api.py"])
    
    # Wait a moment for server to start
    time.sleep(2)
    
    # 2. Open the browser
    webbrowser.open("http://localhost:8000")
    
    # 3. Start the Voice Assistant (interactive)
    print("[Voice] Launching Voice Core...")
    try:
        subprocess.run([sys.executable, "voice_agent.py"])
    except KeyboardInterrupt:
        print("\n[Sipdy] Shutting down...")
    finally:
        web_api.terminate()

if __name__ == "__main__":
    launch()
