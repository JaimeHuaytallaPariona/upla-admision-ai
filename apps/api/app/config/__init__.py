"""Config package — settings (legacy) + feature flags + adapters (v0.3)."""
from app.config.settings import Settings, get_settings
from app.config.features import (
    feature_flag,
    is_enabled,
    load_adapters_config,
    load_features_config,
    get_flag,
)

__all__ = [
    "Settings",
    "get_settings",
    "feature_flag",
    "is_enabled",
    "load_adapters_config",
    "load_features_config",
    "get_flag",
]
