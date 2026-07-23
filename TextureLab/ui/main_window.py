#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Main window GUI module using CustomTkinter for modern dark theme interface.
"""

import os
import threading
from typing import Optional, Dict, Callable
from PIL import Image, ImageTk
import numpy as np

import customtkinter as ctk
from tkinter import filedialog, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD

from TextureLab.core.image_processor import ImageProcessor, ChannelSource, OutputFormat
from TextureLab.utils.config_manager import get_config


# Set appearance mode and color theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class CollapsibleChannelFrame(ctk.CTkFrame):
    """
    Collapsible frame for a single channel input.
    Layout: Left side = thumbnail, Right side = info and settings
    """
    
    CHANNEL_COLORS = {
        'R': '#FF6B6B',
        'G': '#69DB7C',
        'B': '#74C0FC',
        'A': '#B197FC'
    }
    
    CHANNEL_NAMES = {
        'R': 'Red Channel (R)',
        'G': 'Green Channel (G)',
        'B': 'Blue Channel (B)',
        'A': 'Alpha Channel (A)'
    }
    
    def __init__(self, master, channel_name: str, 
                 on_file_changed: Optional[Callable] = None,
                 on_settings_changed: Optional[Callable] = None,
                 start_collapsed: bool = True,
                 **kwargs):
        super().__init__(master, **kwargs)
        
        self.channel_name = channel_name
        self.file_path = ""
        self.on_file_changed = on_file_changed
        self.on_settings_changed = on_settings_changed
        self.thumbnail_image = None
        self.is_collapsed = start_collapsed
        
        self._setup_ui()
        self._setup_drag_drop()
        
        # Apply initial collapse state
        if self.is_collapsed:
            self.content_frame.grid_remove()
    
    def _setup_ui(self):
        """Setup the UI components."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        
        # Header frame (always visible) - clickable to expand/collapse
        self.header_frame = ctk.CTkFrame(self, fg_color="#2B2B2B", corner_radius=6)
        self.header_frame.grid(row=0, column=0, padx=5, pady=(5, 0), sticky="ew")
        self.header_frame.grid_columnconfigure(1, weight=1)
        
        # Expand/collapse indicator
        self.toggle_label = ctk.CTkLabel(
            self.header_frame,
            text="▶" if self.is_collapsed else "▼",
            font=ctk.CTkFont(size=12),
            width=20
        )
        self.toggle_label.grid(row=0, column=0, padx=(10, 5), pady=10)
        
        # Channel label with color
        color = self.CHANNEL_COLORS.get(self.channel_name, '#FFFFFF')
        self.header_label = ctk.CTkLabel(
            self.header_frame,
            text=self.CHANNEL_NAMES.get(self.channel_name, self.channel_name),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=color
        )
        self.header_label.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        
        # File status indicator
        self.status_label = ctk.CTkLabel(
            self.header_frame,
            text="未选择",
            font=ctk.CTkFont(size=11),
            text_color="#888888"
        )
        self.status_label.grid(row=0, column=2, padx=10, pady=10, sticky="e")
        
        # Bind click events to header
        self.header_frame.bind("<Button-1>", self._toggle_collapse)
        self.toggle_label.bind("<Button-1>", self._toggle_collapse)
        self.header_label.bind("<Button-1>", self._toggle_collapse)
        self.status_label.bind("<Button-1>", self._toggle_collapse)
        
        # Content frame (collapsible) - horizontal layout
        self.content_frame = ctk.CTkFrame(self, fg_color="#252525", corner_radius=6)
        self.content_frame.grid(row=1, column=0, padx=5, pady=(2, 5), sticky="ew")
        self.content_frame.grid_columnconfigure(1, weight=1)
        
        # LEFT SIDE: Thumbnail preview
        self.preview_frame = ctk.CTkFrame(self.content_frame, width=100, height=100, 
                                          fg_color="#1A1A1A", corner_radius=4)
        self.preview_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nw")
        self.preview_frame.grid_propagate(False)
        
        self.preview_label = ctk.CTkLabel(
            self.preview_frame,
            text="Drag the image here",
            font=ctk.CTkFont(size=10),
            text_color="#666666"
        )
        self.preview_label.place(relx=0.5, rely=0.5, anchor="center")
        self.preview_label.bind("<Button-1>", lambda e: self._select_file())
        self.preview_frame.bind("<Button-1>", lambda e: self._select_file())
        
        # RIGHT SIDE: Info and settings
        right_panel = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        right_panel.grid(row=0, column=1, padx=(0, 10), pady=10, sticky="nsew")
        right_panel.grid_columnconfigure(0, weight=1)
        
        # File path display
        self.path_label = ctk.CTkLabel(
            right_panel,
            text="No File Selected",
            font=ctk.CTkFont(size=11),
            text_color="#888888",
            anchor="w"
        )
        self.path_label.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        
        # Buttons row
        btn_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        btn_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        
        self.select_btn = ctk.CTkButton(
            btn_frame,
            text="Select File",
            command=self._select_file,
            height=28,
            width=90,
            font=ctk.CTkFont(size=11)
        )
        self.select_btn.pack(side="left", padx=(0, 8))
        
        self.clear_btn = ctk.CTkButton(
            btn_frame,
            text="Clean",
            command=self._clear_file,
            height=28,
            width=60,
            font=ctk.CTkFont(size=11),
            fg_color="#444444",
            hover_color="#555555"
        )
        self.clear_btn.pack(side="left")
        
        # Settings row: Channel source and Invert
        settings_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        settings_frame.grid(row=2, column=0, columnspan=2, sticky="ew")
        
        # Channel source dropdown
        ctk.CTkLabel(
            settings_frame,
            text="Select Channel:",
            font=ctk.CTkFont(size=11)
        ).pack(side="left", padx=(0, 5))
        
        self.source_var = ctk.StringVar(value=self.channel_name)
        self.source_dropdown = ctk.CTkComboBox(
            settings_frame,
            values=["R", "G", "B", "A", "灰度"],
            variable=self.source_var,
            command=self._on_source_changed,
            width=80,
            height=28,
            font=ctk.CTkFont(size=11)
        )
        self.source_dropdown.pack(side="left", padx=(0, 15))
        
        # Invert checkbox
        self.invert_var = ctk.BooleanVar(value=False)
        self.invert_check = ctk.CTkCheckBox(
            settings_frame,
            text="Clip",
            variable=self.invert_var,
            command=self._on_invert_changed,
            font=ctk.CTkFont(size=11),
            checkbox_width=18,
            checkbox_height=18
        )
        self.invert_check.pack(side="left")
    
    def _toggle_collapse(self, event=None):
        """Toggle the collapse state of the content frame."""
        self.is_collapsed = not self.is_collapsed
        
        if self.is_collapsed:
            self.content_frame.grid_remove()
            self.toggle_label.configure(text="▶")
        else:
            self.content_frame.grid()
            self.toggle_label.configure(text="▼")
    
    def expand(self):
        """Expand the content frame."""
        if self.is_collapsed:
            self._toggle_collapse()
    
    def collapse(self):
        """Collapse the content frame."""
        if not self.is_collapsed:
            self._toggle_collapse()
    
    def _setup_drag_drop(self):
        """Setup drag and drop functionality."""
        try:
            self.preview_frame.drop_target_register(DND_FILES)
            self.preview_frame.dnd_bind('<<Drop>>', self._on_drop)
            
            # Also register the header for drag and drop
            self.header_frame.drop_target_register(DND_FILES)
            self.header_frame.dnd_bind('<<Drop>>', self._on_drop)
        except Exception as e:
            print(f"Drag and drop setup failed: {e}")
    
    def _on_drop(self, event):
        """Handle file drop event."""
        file_path = event.data
        # Clean up the path (remove braces if present on Windows)
        if file_path.startswith('{') and file_path.endswith('}'):
            file_path = file_path[1:-1]
        
        # Expand the panel when file is dropped
        if self.is_collapsed:
            self._toggle_collapse()
        
        self._set_file(file_path)
    
    def _select_file(self):
        """Open file dialog to select an image file."""
        config = get_config()
        initial_dir = config.get('last_input_directory', '')
        
        file_path = filedialog.askopenfilename(
            title=f"Select {self.CHANNEL_NAMES.get(self.channel_name, self.channel_name)} Image",
            initialdir=initial_dir if os.path.isdir(initial_dir) else "",
            filetypes=[
                ("Image Files", "*.png *.jpg *.jpeg *.tga *.tiff *.tif *.bmp *.exr *.psd *.hdr"),
                ("PNG", "*.png"),
                ("JPEG", "*.jpg *.jpeg"),
                ("TGA", "*.tga"),
                ("TIFF", "*.tiff *.tif"),
                ("EXR", "*.exr"),
                ("All Files", "*.*")
            ]
        )
        
        if file_path:
            self._set_file(file_path)
            # Save directory to config
            config.set('last_input_directory', os.path.dirname(file_path))
    
    def _set_file(self, file_path: str):
        """Set the file path and update UI."""
        if not os.path.exists(file_path):
            # Get the toplevel window as parent for messagebox
            parent = self.winfo_toplevel()
            messagebox.showerror("Error", f"File not found: {file_path}", parent=parent)
            return
        
        self.file_path = file_path
        
        # Update path label
        filename = os.path.basename(file_path)
        self.path_label.configure(text=filename, text_color="#CCCCCC")
        self.status_label.configure(text=filename[:20] + "..." if len(filename) > 20 else filename, 
                                    text_color="#AAFFAA")
        
        # Update thumbnail
        self._update_thumbnail()
        
        # Callback
        if self.on_file_changed:
            self.on_file_changed(self.channel_name, file_path)
    
    def _clear_file(self):
        """Clear the selected file."""
        self.file_path = ""
        self.path_label.configure(text="No File Selected", text_color="#888888")
        self.status_label.configure(text="Not Selected", text_color="#888888")
        self.preview_label.configure(image=None, text="Drag the image here")
        self.thumbnail_image = None
        
        if self.on_file_changed:
            self.on_file_changed(self.channel_name, "")
    
    def _update_thumbnail(self):
        """Update the thumbnail preview."""
        if not self.file_path:
            return
        
        try:
            # Load and resize image for thumbnail
            img = Image.open(self.file_path)
            
            # Convert to RGB for display
            if img.mode in ['RGBA', 'LA']:
                # Create background
                bg = Image.new('RGB', img.size, (40, 40, 40))
                if img.mode == 'RGBA':
                    bg.paste(img, mask=img.split()[3])
                else:
                    bg.paste(img.convert('RGB'))
                img = bg
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Resize to thumbnail
            img.thumbnail((90, 90), Image.Resampling.LANCZOS)
            
            # Convert to CTkImage
            self.thumbnail_image = ctk.CTkImage(
                light_image=img,
                dark_image=img,
                size=(img.width, img.height)
            )
            
            self.preview_label.configure(image=self.thumbnail_image, text="")
            
        except Exception as e:
            print(f"Failed to create thumbnail: {e}")
            self.preview_label.configure(image=None, text="Preview\n失败")
    
    def _on_source_changed(self, value):
        """Handle channel source change."""
        if self.on_settings_changed:
            self.on_settings_changed(self.channel_name)
    
    def _on_invert_changed(self):
        """Handle invert checkbox change."""
        if self.on_settings_changed:
            self.on_settings_changed(self.channel_name)
    
    def get_settings(self) -> Dict:
        """Get current channel settings."""
        source_map = {
            'R': ChannelSource.R,
            'G': ChannelSource.G,
            'B': ChannelSource.B,
            'A': ChannelSource.A,
            'Grayscale': ChannelSource.GRAYSCALE
        }
        
        return {
            'file_path': self.file_path,
            'source_channel': source_map.get(self.source_var.get(), ChannelSource.R),
            'inverted': self.invert_var.get()
        }
    
    def set_settings(self, file_path: str = "", source: str = "", inverted: bool = False):
        """Set channel settings."""
        if file_path:
            self._set_file(file_path)
        
        if source:
            self.source_var.set(source)
        
        self.invert_var.set(inverted)


class PreviewFrame(ctk.CTkFrame):
    """
    Frame for displaying the combined image preview with zoom controls.
    """
    
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        self.preview_image = None
        self.zoom_level = 0  # 0 = fit mode (default)
        self.image_data = None
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the UI components."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header with info
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        header_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            header_frame,
            text="Preview",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, sticky="w")
        
        self.info_label = ctk.CTkLabel(
            header_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="#888888"
        )
        self.info_label.grid(row=0, column=1, padx=10, sticky="e")
        
        # Preview canvas area
        self.canvas_frame = ctk.CTkFrame(self, fg_color="#1A1A1A", corner_radius=8)
        self.canvas_frame.grid(row=1, column=0, padx=10, pady=5, sticky="nsew")
        self.canvas_frame.grid_columnconfigure(0, weight=1)
        self.canvas_frame.grid_rowconfigure(0, weight=1)
        
        self.preview_label = ctk.CTkLabel(
            self.canvas_frame,
            text="The preview will be displayed here.\n\nPlease select the channel image first.",
            font=ctk.CTkFont(size=12),
            text_color="#666666"
        )
        self.preview_label.grid(row=0, column=0, padx=20, pady=20)
        
        # Zoom controls
        zoom_frame = ctk.CTkFrame(self, fg_color="transparent")
        zoom_frame.grid(row=2, column=0, padx=10, pady=10, sticky="ew")
        
        ctk.CTkButton(
            zoom_frame,
            text="-",
            width=30,
            height=28,
            command=self._zoom_out
        ).pack(side="left", padx=2)
        
        self.zoom_label = ctk.CTkLabel(
            zoom_frame,
            text="Adapt",
            font=ctk.CTkFont(size=11),
            width=50
        )
        self.zoom_label.pack(side="left", padx=5)
        
        ctk.CTkButton(
            zoom_frame,
            text="+",
            width=30,
            height=28,
            command=self._zoom_in
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            zoom_frame,
            text="Adapt",
            width=50,
            height=28,
            command=self._zoom_fit,
            font=ctk.CTkFont(size=11)
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            zoom_frame,
            text="1:1",
            width=50,
            height=28,
            command=self._zoom_100,
            font=ctk.CTkFont(size=11)
        ).pack(side="left", padx=2)
    
    def update_preview(self, image: np.ndarray):
        """
        Update the preview with a new image.
        
        Args:
            image: Image as numpy array (H, W, C) in float32 [0, 1]
        """
        self.image_data = image
        
        if image is None:
            self.preview_label.configure(image=None, text="The preview will be displayed here.\n\nPlease select the channel image first.")
            self.info_label.configure(text="")
            return
        
        # Update info label
        h, w = image.shape[:2]
        channels = image.shape[2] if len(image.shape) > 2 else 1
        self.info_label.configure(text=f"{w} × {h} | {channels} channels")
        
        self._render_preview()
    
    def _render_preview(self):
        """Render the preview at current zoom level."""
        if self.image_data is None:
            return
        
        try:
            # Convert to uint8
            image_uint8 = (np.clip(self.image_data, 0, 1) * 255).astype(np.uint8)
            
            # Create PIL image
            if image_uint8.shape[2] == 4:
                pil_image = Image.fromarray(image_uint8, mode='RGBA')
            else:
                pil_image = Image.fromarray(image_uint8, mode='RGB')
            
            # Get canvas size
            self.canvas_frame.update_idletasks()
            canvas_w = max(self.canvas_frame.winfo_width() - 40, 100)
            canvas_h = max(self.canvas_frame.winfo_height() - 40, 100)
            
            # Calculate display size
            img_w, img_h = pil_image.size
            
            if self.zoom_level == 0:  # Fit mode
                scale = min(canvas_w / img_w, canvas_h / img_h)
                display_w = int(img_w * scale)
                display_h = int(img_h * scale)
            else:
                display_w = int(img_w * self.zoom_level)
                display_h = int(img_h * self.zoom_level)
            
            # Resize image
            display_image = pil_image.resize(
                (display_w, display_h),
                Image.Resampling.LANCZOS
            )
            
            # Create CTkImage
            self.preview_image = ctk.CTkImage(
                light_image=display_image,
                dark_image=display_image,
                size=(display_w, display_h)
            )
            
            self.preview_label.configure(image=self.preview_image, text="")
            
        except Exception as e:
            print(f"Failed to render preview: {e}")
            self.preview_label.configure(image=None, text="Failed to render preview")
    
    def _zoom_in(self):
        """Zoom in."""
        if self.zoom_level == 0:
            self.zoom_level = 0.5
        else:
            self.zoom_level = min(self.zoom_level * 1.25, 4.0)
        self._update_zoom_label()
        self._render_preview()
    
    def _zoom_out(self):
        """Zoom out."""
        if self.zoom_level == 0:
            self.zoom_level = 0.5
        else:
            self.zoom_level = max(self.zoom_level / 1.25, 0.1)
        self._update_zoom_label()
        self._render_preview()
    
    def _zoom_fit(self):
        """Fit image to canvas."""
        self.zoom_level = 0
        self.zoom_label.configure(text="Adapt")
        self._render_preview()
    
    def _zoom_100(self):
        """Set zoom to 100%."""
        self.zoom_level = 1.0
        self._update_zoom_label()
        self._render_preview()
    
    def _update_zoom_label(self):
        """Update zoom percentage label."""
        if self.zoom_level == 0:
            self.zoom_label.configure(text="Adapt")
        else:
            self.zoom_label.configure(text=f"{int(self.zoom_level * 100)}%")


class OutputSettingsFrame(ctk.CTkFrame):
    """
    Frame for output settings including format, resolution, and path.
    """
    
    def __init__(self, master, on_export: Callable, **kwargs):
        super().__init__(master, **kwargs)
        
        self.on_export = on_export
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the UI components."""
        self.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        # Format selection
        format_frame = ctk.CTkFrame(self, fg_color="transparent")
        format_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        
        ctk.CTkLabel(
            format_frame,
            text="Output Format:",
            font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=(0, 5))
        
        self.format_var = ctk.StringVar(value="PNG")
        self.format_dropdown = ctk.CTkComboBox(
            format_frame,
            values=["PNG", "TGA", "TIFF", "BMP"],
            variable=self.format_var,
            width=100,
            font=ctk.CTkFont(size=11)
        )
        self.format_dropdown.pack(side="left")
        
        # Resolution settings
        res_frame = ctk.CTkFrame(self, fg_color="transparent")
        res_frame.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        
        ctk.CTkLabel(
            res_frame,
            text="Resolution:",
            font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=(0, 5))
        
        self.width_var = ctk.StringVar(value="2048")
        self.width_entry = ctk.CTkEntry(
            res_frame,
            textvariable=self.width_var,
            width=70,
            font=ctk.CTkFont(size=11)
        )
        self.width_entry.pack(side="left")
        
        ctk.CTkLabel(
            res_frame,
            text="×",
            font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=5)
        
        self.height_var = ctk.StringVar(value="2048")
        self.height_entry = ctk.CTkEntry(
            res_frame,
            textvariable=self.height_var,
            width=70,
            font=ctk.CTkFont(size=11)
        )
        self.height_entry.pack(side="left")
        
        # Include alpha checkbox
        self.alpha_var = ctk.BooleanVar(value=True)
        self.alpha_check = ctk.CTkCheckBox(
            self,
            text="Include Alpha Channel",
            variable=self.alpha_var,
            font=ctk.CTkFont(size=11)
        )
        self.alpha_check.grid(row=0, column=2, padx=10, pady=10, sticky="w")
        
        # Export button
        self.export_btn = ctk.CTkButton(
            self,
            text="Export Image",
            command=self.on_export,
            width=120,
            height=36,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#2E7D32",
            hover_color="#388E3C"
        )
        self.export_btn.grid(row=0, column=3, padx=10, pady=10, sticky="e")
    
    def get_settings(self) -> Dict:
        """Get current output settings."""
        format_map = {
            'PNG': OutputFormat.PNG,
            'TGA': OutputFormat.TGA,
            'TIFF': OutputFormat.TIFF,
            'BMP': OutputFormat.BMP
        }
        
        try:
            width = int(self.width_var.get())
            height = int(self.height_var.get())
        except ValueError:
            width = 1024
            height = 1024
        
        return {
            'format': format_map.get(self.format_var.get(), OutputFormat.PNG),
            'width': width,
            'height': height,
            'include_alpha': self.alpha_var.get()
        }
    
    def set_settings(self, format_str: str = "", width: int = 0, height: int = 0,
                     include_alpha: bool = True):
        """Set output settings."""
        if format_str:
            self.format_var.set(format_str)
        if width > 0:
            self.width_var.set(str(width))
        if height > 0:
            self.height_var.set(str(height))
        self.alpha_var.set(include_alpha)


class MainWindow(ctk.CTk, TkinterDnD.DnDWrapper):
    """
    Main application window.
    """
    
    def __init__(self):
        # Initialize TkinterDnD before CTk
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)
        
        self.title("TextureLab - Texture channel compositing tool")
        
        # Set window icon
        icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "icons", "TextureLab.ico")
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)
            print(f"Window icon loaded: {icon_path}")
        else:
            print(f"Icon file not found: {icon_path}")
        
        # Initialize components
        self.image_processor = ImageProcessor()
        self.config = get_config()
        
        # Load saved window geometry
        geometry = self.config.get_window_geometry()
        self.geometry(f"{geometry['width']}x{geometry['height']}")
        if geometry['x'] is not None and geometry['y'] is not None:
            self.geometry(f"+{geometry['x']}+{geometry['y']}")
        
        self.minsize(900, 650)
        
        self._setup_menu()
        self._setup_ui()
        self._load_settings()
        
        # Bind close event
        self.protocol("WM_DELETE_WINDOW", self._on_close)
    
    def _setup_menu(self):
        """Setup the menu bar."""
        self.menu_bar = ctk.CTkFrame(self, height=32, fg_color="#2B2B2B")
        self.menu_bar.pack(fill="x", side="top")
        
        # App title/logo
        title_label = ctk.CTkLabel(
            self.menu_bar,
            text="TextureLab",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#74C0FC"
        )
        title_label.pack(side="left", padx=15, pady=5)
        
        # Separator
        ctk.CTkLabel(
            self.menu_bar,
            text="|",
            text_color="#444444"
        ).pack(side="left", padx=5)
        
        # Help button
        help_btn = ctk.CTkButton(
            self.menu_bar,
            text="Help",
            width=60,
            height=26,
            fg_color="transparent",
            hover_color="#404040",
            command=self._show_help
        )
        help_btn.pack(side="left", padx=2, pady=3)
        
        # Reset button
        reset_btn = ctk.CTkButton(
            self.menu_bar,
            text="Reset",
            width=60,
            height=26,
            fg_color="transparent",
            hover_color="#404040",
            command=self._reset_settings
        )
        reset_btn.pack(side="left", padx=2, pady=3)
    
    def _setup_ui(self):
        """Setup the main UI layout."""
        # Main container
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=10, pady=10)
        self.main_container.grid_columnconfigure(1, weight=1)
        self.main_container.grid_rowconfigure(0, weight=1)
        
        # Left panel - Channel inputs (wider)
        self.left_panel = ctk.CTkScrollableFrame(self.main_container, width=380, label_text="Input Channels")
        self.left_panel.grid(row=0, column=0, padx=(0, 10), pady=0, sticky="ns")
        self.left_panel._parent_frame.configure(width=380)
        self.left_panel.grid_columnconfigure(0, weight=1)
        
        # Create collapsible channel input frames
        self.channel_frames: Dict[str, CollapsibleChannelFrame] = {}
        
        for i, channel in enumerate(['R', 'G', 'B', 'A']):
            frame = CollapsibleChannelFrame(
                self.left_panel,
                channel_name=channel,
                on_file_changed=self._on_channel_file_changed,
                on_settings_changed=self._on_channel_settings_changed,
                start_collapsed=True  # Start collapsed by default
            )
            frame.grid(row=i, column=0, padx=5, pady=3, sticky="ew")
            self.channel_frames[channel] = frame
        
        # Right panel - Preview
        self.right_panel = ctk.CTkFrame(self.main_container)
        self.right_panel.grid(row=0, column=1, padx=0, pady=0, sticky="nsew")
        self.right_panel.grid_columnconfigure(0, weight=1)
        self.right_panel.grid_rowconfigure(0, weight=1)
        
        self.preview_frame = PreviewFrame(self.right_panel)
        self.preview_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        # Bottom panel - Output settings
        self.bottom_panel = OutputSettingsFrame(
            self.main_container,
            on_export=self._export_image
        )
        self.bottom_panel.grid(row=1, column=0, columnspan=2, padx=0, pady=(10, 0), sticky="ew")
    
    def _show_help(self):
        """Show help dialog."""
        help_text = """TextureLab - Texture channel compositing tool

Function Description:
• Combines independent R, G, B, and A channel images into a complete texture.
• Supports extracting data from any channel of the source image.
• Supports channel inversion.
• Supports drag-and-drop image import.

How to Use:
1. Click to expand the channel panels.
2. Select or drag the source image for each channel.
3. Select the data source for each channel (R/G/B/A/Grayscale).
4. Set the channel inversion as needed.
5. Set the output format and resolution.
6. Click "Export Image" to save the results.

Supported Formats:
Input: PNG, JPEG, TGA, TIFF, EXR, BMP, PSD, HDR
Output: PNG, TGA, TIFF, EXR, BMP, JPEG

Quick Operations:
• Drag and drop images to the channel title bar to import directly.
• Click the channel title to expand/collapse the panel."""
        
        messagebox.showinfo("Help", help_text, parent=self)
    
    def _on_channel_file_changed(self, channel: str, file_path: str):
        """Handle channel file change."""
        self.image_processor.set_channel_config(
            channel=channel,
            file_path=file_path if file_path else None
        )
        
        # Update preview
        self._update_preview()
    
    def _on_channel_settings_changed(self, channel: str):
        """Handle channel settings change."""
        settings = self.channel_frames[channel].get_settings()
        
        self.image_processor.set_channel_config(
            channel=channel,
            source_channel=settings['source_channel'],
            inverted=settings['inverted']
        )
        
        # Update preview
        self._update_preview()
    
    def _update_preview(self):
        """Update the preview image."""
        output_settings = self.bottom_panel.get_settings()
        
        # Combine channels
        combined = self.image_processor.combine_channels(
            output_width=output_settings['width'],
            output_height=output_settings['height'],
            include_alpha=output_settings['include_alpha']
        )
        
        self.preview_frame.update_preview(combined)
    
    def _export_image(self):
        """Export the combined image."""
        output_settings = self.bottom_panel.get_settings()
        
        # Get output path from dialog
        config = get_config()
        initial_dir = config.get('last_output_directory', '')
        
        ext_map = {
            OutputFormat.PNG: ('PNG File', '*.png'),
            OutputFormat.TGA: ('TGA File', '*.tga'),
            OutputFormat.TIFF: ('TIFF File', '*.tiff'),
            OutputFormat.BMP: ('BMP File', '*.bmp')
        }
        
        file_type = ext_map.get(output_settings['format'], ('PNG File', '*.png'))
        
        output_path = filedialog.asksaveasfilename(
            title="Save Combined Image",
            initialdir=initial_dir if os.path.isdir(initial_dir) else "",
            defaultextension=file_type[1][1:],
            filetypes=[file_type, ("All Files", "*.*")],
            parent=self  # Ensure dialog is parented to main window
        )
        
        if not output_path:
            return
        
        # Save directory to config
        config.set('last_output_directory', os.path.dirname(output_path))
        
        # Combine channels
        combined = self.image_processor.combine_channels(
            output_width=output_settings['width'],
            output_height=output_settings['height'],
            include_alpha=output_settings['include_alpha']
        )
        
        if combined is None:
            messagebox.showerror("Error", "Failed to combine channels, please check the input images", parent=self)
            self.lift()  # Bring main window to front
            self.focus_force()  # Force focus back to main window
            return
        
        # Save image
        success = self.image_processor.save_image(
            image=combined,
            output_path=output_path,
            output_format=output_settings['format']
        )
        
        if success:
            messagebox.showinfo("Success", f"Image saved to:\n{output_path}", parent=self)
        else:
            messagebox.showerror("Error", "Failed to save image", parent=self)
        
        # Ensure main window stays active after messagebox
        self.lift()  # Bring main window to front
        self.focus_force()  # Force focus back to main window
    
    def _reset_settings(self):
        """Reset all settings to defaults."""
        if messagebox.askyesno("Confirm", "Are you sure you want to reset all settings?", parent=self):
            self.config.reset_to_defaults()
            
            # Reset channel frames
            for channel, frame in self.channel_frames.items():
                frame._clear_file()
                frame.source_var.set(channel)
                frame.invert_var.set(False)
                frame.collapse()  # Collapse all panels
            
            # Reset output settings
            self.bottom_panel.set_settings(
                format_str="PNG",
                width=1024,
                height=1024,
                include_alpha=True
            )
            
            self._update_preview()
    
    def _load_settings(self):
        """Load saved settings from config."""
        # Load channel settings
        for channel in ['R', 'G', 'B', 'A']:
            source = self.config.get_channel_setting(channel, 'source_channel')
            inverted = self.config.get_channel_setting(channel, 'inverted')
            
            if source:
                self.channel_frames[channel].source_var.set(source)
            if inverted is not None:
                self.channel_frames[channel].invert_var.set(inverted)
        
        # Load output settings
        output_format = self.config.get('last_output_format', 'PNG')
        width = self.config.get('output_width', 1024)
        height = self.config.get('output_height', 1024)
        
        self.bottom_panel.set_settings(
            format_str=output_format,
            width=width,
            height=height
        )
    
    def _save_settings(self):
        """Save current settings to config."""
        # Save channel settings
        for channel, frame in self.channel_frames.items():
            settings = frame.get_settings()
            self.config.set_channel_setting(channel, 'source_channel', 
                                           settings['source_channel'].value)
            self.config.set_channel_setting(channel, 'inverted', 
                                           settings['inverted'])
        
        # Save output settings
        output_settings = self.bottom_panel.get_settings()
        self.config.set('last_output_format', output_settings['format'].value, auto_save=False)
        self.config.set('output_width', output_settings['width'], auto_save=False)
        self.config.set('output_height', output_settings['height'], auto_save=False)
        
        # Save window geometry
        self.config.set_window_geometry(
            self.winfo_width(),
            self.winfo_height(),
            self.winfo_x(),
            self.winfo_y()
        )
        
        self.config.save()
    
    def _on_close(self):
        """Handle window close event."""
        self._save_settings()
        self.destroy()


def create_app() -> MainWindow:
    """
    Create and return the main application window.
    
    Returns:
        MainWindow instance
    """
    return MainWindow()