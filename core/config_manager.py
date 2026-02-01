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

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DynamicSettingsManager, cls).__new__(cls)
        return cls._instance

    @property
    def overlay_path(self) -> Path:
        """Returns the overlay path from base settings."""
        return base_settings.overlay_path

    def __init__(self) -> None:
        """
        Initializes the DynamicSettingsManager.
        """
        pass

    def get_settings(self) -> Settings:
        """
        Returns the current settings, reloading from overlay if it has changed.
        """
        current_base = base_settings # The singleton from config.py
        path = self.overlay_path
        
        if not path.exists():
            return current_base
            
        try:
            mtime = os.path.getmtime(path)
            if mtime > self._last_mtime:
                logger.info(f"Reloading settings from overlay: {path}")
                with open(path, "r") as f:
                    overlay_data = json.load(f)
                
                # Validation: Prevent dangerous overrides in overlay
                # These settings should only be changed in .env or config.py
                protected = ['repl_security_profile', 'shell_allowed_commands', 'web_blocked_domains']
                for key in protected:
                    if key in overlay_data:
                        logger.warning(f"Overlay tried to override protected setting '{key}'. Ignored.")
                        del overlay_data[key]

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
        path = self.overlay_path
        existing_overlay = {}
        if path.exists():
            try:
                # Create backup
                bak_path = path.with_suffix(".json.bak")
                import shutil
                shutil.copy2(path, bak_path)
                logger.info(f"Created backup of settings overlay: {bak_path}")

                with open(path, "r") as f:
                    existing_overlay = json.load(f)
            except Exception as e:
                logger.warning(f"Failed to create backup or load existing overlay: {e}")
        
        updated_overlay = deep_merge(existing_overlay, new_settings)
        
        with open(path, "w") as f:
            json.dump(updated_overlay, f, indent=4)
        
        # Trigger reload on next get_settings
        self._last_mtime = 0 

    def rollback(self) -> bool:
        """
        Restores the previous stable settings from the .bak file.
        Returns True if successful.
        """
        path = self.overlay_path
        bak_path = path.with_suffix(".json.bak")
        if not bak_path.exists():
            logger.warning("No backup file found for rollback.")
            return False
            
        try:
            import shutil
            shutil.copy2(bak_path, path)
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
