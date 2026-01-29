"""
PURPOSE: Manages dynamic configuration overlays and hot-reloading.
CONTEXT: Valis Core Engine / Configuration Layer.
COMPONENTS: DynamicSettingsManager, get_dynamic_settings.
PHASE: Phase 5.1 (Model Management)
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from python_engine.core.config import Settings, settings as base_settings

logger = logging.getLogger(__name__)

def deep_merge(base: Dict[str, Any], overlay: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively merge two dictionaries.
    Overlay values overwrite base values.
    """
    for key, value in overlay.items():
        if isinstance(value, dict) and key in base and isinstance(base[key], dict):
            deep_merge(base[key], value)
        else:
            base[key] = value
    return base

class DynamicSettingsManager:
    """
    Manages settings with support for a dynamic JSON overlay and hot-reloading.
    """
    _instance = None
    _cached_settings: Optional[Settings] = None
    _last_mtime: float = 0
    _overlay_path: Path = Path.home() / ".python_engine" / "settings_overlay.json"

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DynamicSettingsManager, cls).__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        """
        Initializes the DynamicSettingsManager and ensures the overlay directory exists.
        """
        self._overlay_path.parent.mkdir(parents=True, exist_ok=True)

    def get_settings(self) -> Settings:
        """
        Returns the current settings, reloading from overlay if it has changed.
        """
        current_base = base_settings # The singleton from config.py
        
        if not self._overlay_path.exists():
            return current_base
            
        try:
            mtime = os.path.getmtime(self._overlay_path)
            if mtime > self._last_mtime:
                logger.info(f"Reloading settings from overlay: {self._overlay_path}")
                with open(self._overlay_path, "r") as f:
                    overlay_data = json.load(f)
                
                # We need to apply overlay_data to a copy of the base settings
                # Conversion to dict and back to Settings (if using dataclass fields)
                # Or just directly updating the object attributes.
                # Since Settings is a dataclass, we can use vars()
                
                # Create a fresh copy/instance if possible, or just update the cache
                # To be safe and clean, we'll merge into a dict representation
                import dataclasses
                base_dict = dataclasses.asdict(current_base)
                merged_dict = deep_merge(base_dict, overlay_data)
                
                # Convert back to Settings object
                # Note: Path objects in Settings might need special handling if changed in JSON
                # but usually JSON has strings.
                
                # Fix Path fields if they were overridden as strings in JSON
                for field in dataclasses.fields(Settings):
                    if field.type == Path and field.name in merged_dict:
                        merged_dict[field.name] = Path(merged_dict[field.name])
                
                self._cached_settings = Settings(**merged_dict)
                self._last_mtime = mtime
                
            return self._cached_settings or current_base
            
        except Exception as e:
            logger.error(f"Error loading settings overlay: {e}")
            return current_base

    def update_overlay(self, new_settings: Dict[str, Any]) -> None:
        """
        Manually update the overlay file with new values.
        Creates a backup of the existing overlay if it exists.
        """
        existing_overlay = {}
        if self._overlay_path.exists():
            try:
                # Create backup
                bak_path = self._overlay_path.with_suffix(".json.bak")
                import shutil
                shutil.copy2(self._overlay_path, bak_path)
                logger.info(f"Created backup of settings overlay: {bak_path}")

                with open(self._overlay_path, "r") as f:
                    existing_overlay = json.load(f)
            except Exception as e:
                logger.warning(f"Failed to create backup or load existing overlay: {e}")
        
        updated_overlay = deep_merge(existing_overlay, new_settings)
        
        with open(self._overlay_path, "w") as f:
            json.dump(updated_overlay, f, indent=4)
        
        # Trigger reload on next get_settings
        self._last_mtime = 0 

    def rollback(self) -> bool:
        """
        Restores the previous stable settings from the .bak file.
        Returns True if successful.
        """
        bak_path = self._overlay_path.with_suffix(".json.bak")
        if not bak_path.exists():
            logger.warning("No backup file found for rollback.")
            return False
            
        try:
            import shutil
            shutil.copy2(bak_path, self._overlay_path)
            logger.info("Successfully rolled back to previous settings.")
            self._last_mtime = 0 # Trigger reload
            return True
        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return False
# Global instance
config_manager = DynamicSettingsManager()

def get_dynamic_settings() -> Settings:
    """Convenience function to get the latest dynamic settings."""
    return config_manager.get_settings()
