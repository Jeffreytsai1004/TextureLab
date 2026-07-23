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


def check_dependencies_quick():
    """
    Quick check for critical dependencies only.
    Uses importlib to avoid actually loading heavy modules.
    
    Returns:
        Tuple of (all_installed: bool, missing: list)
    """
    import importlib.util
    
    missing = []
    critical_deps = [
        ("customtkinter", "customtkinter"),
        ("PIL", "Pillow"),
        ("cv2", "opencv-python"),
        ("numpy", "numpy"),
        ("tkinterdnd2", "tkinterdnd2"),
    ]
    
    for module_name, package_name in critical_deps:
        spec = importlib.util.find_spec(module_name)
        if spec is None:
            missing.append(package_name)
    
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
    # Quick dependency check using importlib (fast)
    deps_ok, missing = check_dependencies_quick()
    if not deps_ok:
        show_dependency_error(missing)
        sys.exit(1)
    
    # Import and create the application
    try:
        from TextureLab.ui.main_window import create_app
        
        app = create_app()
        app.mainloop()
        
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