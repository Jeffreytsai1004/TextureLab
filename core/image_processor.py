#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Image processing core module for texture channel combining.
Supports multiple image formats including PNG, TGA, TIFF, EXR, BMP, JPEG, PSD.
"""

import os
from typing import Optional, Tuple, Dict, Any, Union
from enum import Enum
from dataclasses import dataclass
import numpy as np

# Image processing libraries
from PIL import Image
import cv2

# For EXR format support
try:
    import imageio
    IMAGEIO_AVAILABLE = True
except ImportError:
    IMAGEIO_AVAILABLE = False
    print("Warning: imageio not available, EXR support will be limited")

# For PSD format support
try:
    from psd_tools import PSDImage
    PSD_TOOLS_AVAILABLE = True
except ImportError:
    PSD_TOOLS_AVAILABLE = False
    print("Warning: psd_tools not available, PSD reading support will be limited")


class ChannelSource(Enum):
    """Enumeration of possible channel sources."""
    R = "R"
    G = "G"
    B = "B"
    A = "A"
    GRAYSCALE = "灰度"


class OutputFormat(Enum):
    """Supported output formats."""
    PNG = "PNG"
    TGA = "TGA"
    TIFF = "TIFF"
    EXR = "EXR"
    BMP = "BMP"
    JPEG = "JPEG"
    PSD = "PSD"


@dataclass
class ChannelConfig:
    """Configuration for a single channel."""
    file_path: Optional[str] = None
    source_channel: ChannelSource = ChannelSource.R
    inverted: bool = False


@dataclass
class ImageInfo:
    """Information about an image."""
    width: int
    height: int
    channels: int
    bit_depth: int
    file_path: str
    format: str


class ImageProcessor:
    """
    Core image processing class for combining texture channels.
    """
    
    SUPPORTED_INPUT_FORMATS = [
        '.png', '.jpg', '.jpeg', '.tga', '.tiff', '.tif',
        '.bmp', '.exr', '.psd', '.hdr'
    ]
    
    def __init__(self):
        """Initialize the image processor."""
        self.channel_configs: Dict[str, ChannelConfig] = {
            'R': ChannelConfig(source_channel=ChannelSource.R),
            'G': ChannelConfig(source_channel=ChannelSource.G),
            'B': ChannelConfig(source_channel=ChannelSource.B),
            # Alpha channel defaults to grayscale (most common use case for alpha maps)
            'A': ChannelConfig(source_channel=ChannelSource.GRAYSCALE),
        }
        self._image_cache: Dict[str, np.ndarray] = {}
        self._image_info_cache: Dict[str, ImageInfo] = {}
    
    def clear_cache(self) -> None:
        """Clear the image cache."""
        self._image_cache.clear()
        self._image_info_cache.clear()
        print("Image cache cleared")
    
    def is_supported_format(self, file_path: str) -> bool:
        """
        Check if the file format is supported.
        
        Args:
            file_path: Path to the image file
            
        Returns:
            True if format is supported
        """
        ext = os.path.splitext(file_path)[1].lower()
        return ext in self.SUPPORTED_INPUT_FORMATS
    
    def load_image(self, file_path: str, use_cache: bool = True) -> Optional[np.ndarray]:
        """
        Load an image file and return as numpy array.
        
        Args:
            file_path: Path to the image file
            use_cache: Whether to use cached image if available
            
        Returns:
            Image as numpy array (H, W, C) in float32 format [0, 1]
        """
        if not os.path.exists(file_path):
            print(f"File not found: {file_path}")
            return None
        
        # Check cache
        if use_cache and file_path in self._image_cache:
            print(f"Using cached image: {file_path}")
            return self._image_cache[file_path]
        
        ext = os.path.splitext(file_path)[1].lower()
        image = None
        
        try:
            if ext == '.exr':
                image = self._load_exr(file_path)
            elif ext == '.psd':
                image = self._load_psd(file_path)
            elif ext == '.hdr':
                image = self._load_hdr(file_path)
            elif ext in ['.tga', '.tiff', '.tif']:
                image = self._load_with_opencv(file_path)
            else:
                image = self._load_with_pillow(file_path)
            
            if image is not None:
                # Normalize to float32 [0, 1]
                if image.dtype == np.uint8:
                    image = image.astype(np.float32) / 255.0
                elif image.dtype == np.uint16:
                    image = image.astype(np.float32) / 65535.0
                elif image.dtype != np.float32:
                    image = image.astype(np.float32)
                
                # Ensure at least 3 channels
                if len(image.shape) == 2:
                    image = np.stack([image, image, image], axis=-1)
                
                # Cache the image
                if use_cache:
                    self._image_cache[file_path] = image
                
                print(f"Loaded image: {file_path}, shape: {image.shape}")
                return image
                
        except Exception as e:
            print(f"Error loading image {file_path}: {e}")
            return None
        
        return None
    
    def _load_with_pillow(self, file_path: str) -> Optional[np.ndarray]:
        """Load image using Pillow."""
        try:
            with Image.open(file_path) as img:
                # Convert to RGBA if possible
                if img.mode == 'RGBA':
                    pass
                elif img.mode == 'RGB':
                    pass
                elif img.mode in ['L', 'LA']:
                    if img.mode == 'L':
                        img = img.convert('RGB')
                    else:
                        img = img.convert('RGBA')
                elif img.mode == 'P':
                    img = img.convert('RGBA')
                else:
                    img = img.convert('RGBA')
                
                return np.array(img)
        except Exception as e:
            print(f"Pillow load error: {e}")
            return None
    
    def _load_with_opencv(self, file_path: str) -> Optional[np.ndarray]:
        """Load image using OpenCV (supports TGA, TIFF with high bit depth)."""
        try:
            # Load with unchanged flag to preserve bit depth and alpha
            image = cv2.imread(file_path, cv2.IMREAD_UNCHANGED)
            if image is None:
                return None
            
            # Convert BGR to RGB
            if len(image.shape) == 3:
                if image.shape[2] == 3:
                    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                elif image.shape[2] == 4:
                    image = cv2.cvtColor(image, cv2.COLOR_BGRA2RGBA)
            
            return image
        except Exception as e:
            print(f"OpenCV load error: {e}")
            return None
    
    def _load_exr(self, file_path: str) -> Optional[np.ndarray]:
        """Load EXR image using imageio."""
        if not IMAGEIO_AVAILABLE:
            print("imageio not available for EXR loading")
            return None
        
        try:
            image = imageio.imread(file_path)
            return image
        except Exception as e:
            print(f"EXR load error: {e}")
            return None
    
    def _load_hdr(self, file_path: str) -> Optional[np.ndarray]:
        """Load HDR image using OpenCV."""
        try:
            image = cv2.imread(file_path, cv2.IMREAD_UNCHANGED)
            if image is not None:
                image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            return image
        except Exception as e:
            print(f"HDR load error: {e}")
            return None
    
    def _load_psd(self, file_path: str) -> Optional[np.ndarray]:
        """Load PSD image using psd_tools."""
        if not PSD_TOOLS_AVAILABLE:
            # Fallback to Pillow
            return self._load_with_pillow(file_path)
        
        try:
            psd = PSDImage.open(file_path)
            image = psd.composite()
            return np.array(image)
        except Exception as e:
            print(f"PSD load error: {e}")
            return self._load_with_pillow(file_path)
    
    def get_image_info(self, file_path: str) -> Optional[ImageInfo]:
        """
        Get information about an image file.
        
        Args:
            file_path: Path to the image file
            
        Returns:
            ImageInfo object or None if failed
        """
        if file_path in self._image_info_cache:
            return self._image_info_cache[file_path]
        
        image = self.load_image(file_path)
        if image is None:
            return None
        
        height, width = image.shape[:2]
        channels = image.shape[2] if len(image.shape) > 2 else 1
        
        # Determine bit depth from original file
        ext = os.path.splitext(file_path)[1].lower()
        bit_depth = 8  # Default
        
        if ext in ['.exr', '.hdr']:
            bit_depth = 32
        elif ext in ['.tiff', '.tif']:
            # Try to get actual bit depth
            try:
                img = cv2.imread(file_path, cv2.IMREAD_UNCHANGED)
                if img is not None:
                    if img.dtype == np.uint16:
                        bit_depth = 16
                    elif img.dtype == np.float32:
                        bit_depth = 32
            except:
                pass
        
        info = ImageInfo(
            width=width,
            height=height,
            channels=channels,
            bit_depth=bit_depth,
            file_path=file_path,
            format=ext[1:].upper()
        )
        
        self._image_info_cache[file_path] = info
        return info
    
    def extract_channel(self, image: np.ndarray, source: ChannelSource) -> np.ndarray:
        """
        Extract a specific channel from an image.
        
        Args:
            image: Input image as numpy array
            source: Which channel to extract
            
        Returns:
            Single channel as 2D numpy array
        """
        if source == ChannelSource.GRAYSCALE:
            # Convert to grayscale using luminance formula
            if len(image.shape) == 3 and image.shape[2] >= 3:
                return 0.2126 * image[:, :, 0] + 0.7152 * image[:, :, 1] + 0.0722 * image[:, :, 2]
            else:
                return image[:, :, 0] if len(image.shape) == 3 else image
        
        channel_map = {'R': 0, 'G': 1, 'B': 2, 'A': 3}
        channel_idx = channel_map.get(source.value, 0)
        
        if len(image.shape) == 3:
            if channel_idx < image.shape[2]:
                return image[:, :, channel_idx]
            else:
                # If requested channel doesn't exist (e.g., A on RGB image)
                if channel_idx == 3:
                    return np.ones((image.shape[0], image.shape[1]), dtype=np.float32)
                return image[:, :, 0]
        else:
            return image
    
    def set_channel_config(self, channel: str, file_path: Optional[str] = None,
                          source_channel: Optional[ChannelSource] = None,
                          inverted: Optional[bool] = None) -> None:
        """
        Set configuration for a specific output channel.
        
        Args:
            channel: Output channel name (R, G, B, A)
            file_path: Path to the source image
            source_channel: Which channel to extract from source
            inverted: Whether to invert the channel
        """
        if channel not in self.channel_configs:
            print(f"Invalid channel: {channel}")
            return
        
        config = self.channel_configs[channel]
        
        if file_path is not None:
            config.file_path = file_path
        if source_channel is not None:
            config.source_channel = source_channel
        if inverted is not None:
            config.inverted = inverted
        
        print(f"Channel {channel} config updated: path={config.file_path}, source={config.source_channel.value}, inverted={config.inverted}")
    
    def combine_channels(self, output_width: Optional[int] = None,
                        output_height: Optional[int] = None,
                        include_alpha: bool = True) -> Optional[np.ndarray]:
        """
        Combine all configured channels into a single image.
        
        Args:
            output_width: Output image width (None = use first image's width)
            output_height: Output image height (None = use first image's height)
            include_alpha: Whether to include alpha channel in output
            
        Returns:
            Combined image as numpy array
        """
        channels_to_process = ['R', 'G', 'B']
        if include_alpha:
            channels_to_process.append('A')
        
        # Determine output size
        if output_width is None or output_height is None:
            for channel in channels_to_process:
                config = self.channel_configs[channel]
                if config.file_path:
                    info = self.get_image_info(config.file_path)
                    if info:
                        output_width = output_width or info.width
                        output_height = output_height or info.height
                        break
        
        if output_width is None or output_height is None:
            print("Cannot determine output size - no valid input images")
            return None
        
        # Process each channel
        result_channels = []
        
        for channel_name in channels_to_process:
            config = self.channel_configs[channel_name]
            
            if config.file_path:
                image = self.load_image(config.file_path)
                if image is not None:
                    # Extract the specified channel
                    channel_data = self.extract_channel(image, config.source_channel)
                    
                    # Resize if necessary
                    if channel_data.shape[0] != output_height or channel_data.shape[1] != output_width:
                        channel_data = cv2.resize(channel_data, (output_width, output_height),
                                                 interpolation=cv2.INTER_LINEAR)
                    
                    # Invert if requested
                    if config.inverted:
                        channel_data = 1.0 - channel_data
                    
                    result_channels.append(channel_data)
                else:
                    # Failed to load image, use default
                    if channel_name == 'A':
                        result_channels.append(np.ones((output_height, output_width), dtype=np.float32))
                    else:
                        result_channels.append(np.zeros((output_height, output_width), dtype=np.float32))
            else:
                # No file specified for this channel
                if channel_name == 'A':
                    result_channels.append(np.ones((output_height, output_width), dtype=np.float32))
                else:
                    result_channels.append(np.zeros((output_height, output_width), dtype=np.float32))
        
        # Stack channels
        result = np.stack(result_channels, axis=-1)
        print(f"Combined image created: {result.shape}")
        
        return result
    
    def save_image(self, image: np.ndarray, output_path: str,
                   output_format: OutputFormat = OutputFormat.PNG,
                   quality: int = 95) -> bool:
        """
        Save the combined image to file.
        
        Args:
            image: Image to save as numpy array
            output_path: Output file path
            output_format: Output format
            quality: JPEG quality (1-100)
            
        Returns:
            True if successful
        """
        try:
            # Ensure correct extension
            ext_map = {
                OutputFormat.PNG: '.png',
                OutputFormat.TGA: '.tga',
                OutputFormat.TIFF: '.tiff',
                OutputFormat.EXR: '.exr',
                OutputFormat.BMP: '.bmp',
                OutputFormat.JPEG: '.jpg',
                OutputFormat.PSD: '.psd',
            }
            
            expected_ext = ext_map.get(output_format, '.png')
            base, current_ext = os.path.splitext(output_path)
            if current_ext.lower() != expected_ext:
                output_path = base + expected_ext
            
            # Create output directory if needed
            os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
            
            if output_format == OutputFormat.EXR:
                return self._save_exr(image, output_path)
            elif output_format == OutputFormat.PSD:
                return self._save_psd(image, output_path)
            elif output_format == OutputFormat.TIFF:
                return self._save_with_opencv(image, output_path, output_format)
            elif output_format == OutputFormat.TGA:
                return self._save_tga(image, output_path)
            else:
                return self._save_with_pillow(image, output_path, output_format, quality)
                
        except Exception as e:
            print(f"Error saving image: {e}")
            return False
    
    def _save_with_pillow(self, image: np.ndarray, output_path: str,
                          output_format: OutputFormat, quality: int) -> bool:
        """Save image using Pillow."""
        try:
            # Convert to uint8
            image_uint8 = (np.clip(image, 0, 1) * 255).astype(np.uint8)
            
            # Determine mode
            if image_uint8.shape[2] == 4:
                mode = 'RGBA'
            else:
                mode = 'RGB'
            
            # JPEG doesn't support alpha
            if output_format == OutputFormat.JPEG and mode == 'RGBA':
                image_uint8 = image_uint8[:, :, :3]
                mode = 'RGB'
            
            pil_image = Image.fromarray(image_uint8, mode=mode)
            
            save_kwargs = {}
            if output_format == OutputFormat.JPEG:
                save_kwargs['quality'] = quality
            elif output_format == OutputFormat.PNG:
                save_kwargs['compress_level'] = 6
            
            pil_image.save(output_path, **save_kwargs)
            print(f"Image saved with Pillow: {output_path}")
            return True
            
        except Exception as e:
            print(f"Pillow save error: {e}")
            return False
    
    def _save_with_opencv(self, image: np.ndarray, output_path: str,
                          output_format: OutputFormat) -> bool:
        """Save image using OpenCV."""
        try:
            # Convert to uint8 or uint16
            if output_format == OutputFormat.TIFF:
                # TIFF can handle 16-bit
                image_out = (np.clip(image, 0, 1) * 65535).astype(np.uint16)
            else:
                image_out = (np.clip(image, 0, 1) * 255).astype(np.uint8)
            
            # Convert RGB(A) to BGR(A)
            if image_out.shape[2] == 4:
                image_out = cv2.cvtColor(image_out, cv2.COLOR_RGBA2BGRA)
            else:
                image_out = cv2.cvtColor(image_out, cv2.COLOR_RGB2BGR)
            
            cv2.imwrite(output_path, image_out)
            print(f"Image saved with OpenCV: {output_path}")
            return True
            
        except Exception as e:
            print(f"OpenCV save error: {e}")
            return False
    
    def _save_tga(self, image: np.ndarray, output_path: str) -> bool:
        """Save image as TGA using Pillow."""
        try:
            # Convert to uint8
            image_uint8 = (np.clip(image, 0, 1) * 255).astype(np.uint8)
            
            # Determine mode
            if image_uint8.shape[2] == 4:
                mode = 'RGBA'
            else:
                mode = 'RGB'
            
            pil_image = Image.fromarray(image_uint8, mode=mode)
            pil_image.save(output_path, format='TGA')
            print(f"Image saved as TGA: {output_path}")
            return True
            
        except Exception as e:
            print(f"TGA save error: {e}")
            return False
    
    def _save_exr(self, image: np.ndarray, output_path: str) -> bool:
        """Save image as EXR using imageio."""
        if not IMAGEIO_AVAILABLE:
            print("imageio not available for EXR saving")
            return False
        
        try:
            # EXR expects float32
            image_float = image.astype(np.float32)
            imageio.imwrite(output_path, image_float)
            print(f"Image saved as EXR: {output_path}")
            return True
        except Exception as e:
            print(f"EXR save error: {e}")
            return False
    
    def _save_psd(self, image: np.ndarray, output_path: str) -> bool:
        """Save image as PSD (fallback to TIFF if psd_tools not available)."""
        # PSD writing is complex, use TIFF as fallback
        print("PSD writing not fully supported, saving as TIFF instead")
        tiff_path = output_path.rsplit('.', 1)[0] + '.tiff'
        return self._save_with_opencv(image, tiff_path, OutputFormat.TIFF)
    
    def create_thumbnail(self, image: np.ndarray, max_size: int = 256) -> np.ndarray:
        """
        Create a thumbnail of an image.
        
        Args:
            image: Input image
            max_size: Maximum dimension for thumbnail
            
        Returns:
            Thumbnail image
        """
        height, width = image.shape[:2]
        
        if width > height:
            new_width = max_size
            new_height = int(height * max_size / width)
        else:
            new_height = max_size
            new_width = int(width * max_size / height)
        
        thumbnail = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
        return thumbnail
    
    def get_channel_preview(self, channel: str, max_size: int = 128) -> Optional[np.ndarray]:
        """
        Get a preview image for a specific channel configuration.
        
        Args:
            channel: Channel name (R, G, B, A)
            max_size: Maximum size for preview
            
        Returns:
            Preview image as numpy array
        """
        config = self.channel_configs.get(channel)
        if not config or not config.file_path:
            return None
        
        image = self.load_image(config.file_path)
        if image is None:
            return None
        
        # Extract channel
        channel_data = self.extract_channel(image, config.source_channel)
        
        # Apply inversion if needed
        if config.inverted:
            channel_data = 1.0 - channel_data
        
        # Convert to RGB for display
        preview = np.stack([channel_data, channel_data, channel_data], axis=-1)
        
        # Create thumbnail
        thumbnail = self.create_thumbnail(preview, max_size)
        
        return thumbnail