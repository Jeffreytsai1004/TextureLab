#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
TextureLab - Texture channel compositing tool
Main entry point for the application.

A Windows desktop application for combining separate texture channels (R, G, B, A)
into a complete RGB or RGBA texture map.
"""

import sys
import os

# Ensure the application directory is in the path
APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)


def check_dependencies():
    """
    Check if all required dependencies are installed.
    
    Returns:
        Tuple of (all_installed: bool, missing: list)
    """
    missing = []
    
    try:
        import customtkinter
    except ImportError:
        missing.append("customtkinter")
    
    try:
        from PIL import Image
    except ImportError:
        missing.append("Pillow")
    
    try:
        import cv2
    except ImportError:
        missing.append("opencv-python")
    
    try:
        import numpy
    except ImportError:
        missing.append("numpy")
    
    try:
        from tkinterdnd2 import TkinterDnD
    except ImportError:
        missing.append("tkinterdnd2")
    
    # Optional dependencies
    try:
        import imageio
    except ImportError:
        print("Warning: imageio not installed. EXR support will be limited.")
    
    try:
        import psd_tools
    except ImportError:
        print("Warning: psd_tools not installed. PSD reading support will be limited.")
    
    return len(missing) == 0, missing


def show_dependency_error(missing: list):
    """
    Show error message for missing dependencies.
    
    Args:
        missing: List of missing package names
    """
    error_msg = f"""
TextureLab is missing necessary dependencies:

{chr(10).join('  - ' + pkg for pkg in missing)}

Please run the following command to install the dependencies:

  pip install {' '.join(missing)}

Or install all dependencies using:

  pip install -r requirements.txt
"""
    
    print(error_msg)
    
    # Try to show a GUI error dialog
    try:
        import tkinter as tk
        from tkinter import messagebox
        
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Missing Dependencies", error_msg)
        root.destroy()
    except:
        pass


def main():
    """
    Main entry point for the TextureLab application.
    """
    print("Starting TextureLab...")
    print(f"Python version: {sys.version}")
    print(f"Application directory: {APP_DIR}")
    
    # Check dependencies
    deps_ok, missing = check_dependencies()
    if not deps_ok:
        show_dependency_error(missing)
        sys.exit(1)
    
    print("All dependencies satisfied.")
    
    # Import and create the application
    try:
        from ui.main_window import create_app
        
        print("Creating application window...")
        app = create_app()
        
        print("Application started successfully.")
        app.mainloop()
        
        print("Application closed.")
        
    except Exception as e:
        print(f"Error starting application: {e}")
        import traceback
        traceback.print_exc()
        
        # Show error dialog
        try:
            import tkinter as tk
            from tkinter import messagebox
            
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Startup Error", f"Failed to start application:\n\n{str(e)}")
            root.destroy()
        except:
            pass
        
        sys.exit(1)


if __name__ == "__main__":
    main()