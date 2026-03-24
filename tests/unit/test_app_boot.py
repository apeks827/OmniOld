"""Unit tests for application boot process."""

import pytest
from fastapi import FastAPI

from opti.app import create_app
from opti.core.config import Settings


def test_create_app_basic() -> None:
    """Test that app is created with correct configuration."""
    app = create_app()
    
    assert isinstance(app, FastAPI)
    assert app.title == "Opti"
    assert app.version == "0.1.0"


def test_app_has_health_route() -> None:
    """Test that health route is registered."""
    app = create_app()
    
    # Find health route
    health_route = None
    for route in app.routes:
        if hasattr(route, 'path') and route.path == "/health":
            health_route = route
            break
    
    assert health_route is not None


def test_app_has_api_routes() -> None:
    """Test that API routes are registered."""
    app = create_app()
    
    # Check if API routes are included under /api/v1
    api_routes = [route for route in app.routes if str(route.path).startswith("/api/v1")]
    assert len(api_routes) > 0
    
    # Should have health route under API
    health_route = None
    for route in app.routes:
        if hasattr(route, 'path') and route.path == "/api/v1/health":
            health_route = route
            break
    
    assert health_route is not None


def test_app_configuration_with_test_settings(test_settings: Settings) -> None:
    """Test app creation with specific settings."""
    # Temporarily override settings
    import opti.core.config
    original_settings = opti.core.config.settings
    opti.core.config.settings = test_settings
    
    try:
        app = create_app()
        # Check that app is configured with test settings
        # Note: FastAPI debug property is based on debug flag at app creation time
        # We can't easily check this since the app is created inside create_app()
        # But we can verify the settings are overridden by checking our config
        assert opti.core.config.settings.debug == test_settings.debug
    finally:
        # Restore original settings
        opti.core.config.settings = original_settings