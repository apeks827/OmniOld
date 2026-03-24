"""
Opti Application Factory

This module contains the FastAPI application factory and core configuration.
"""
from fastapi import FastAPI


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title="Opti", version="0.1.0")
    
    # Routes will be added by the router module
    
    return app