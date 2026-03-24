"""
UI Router for Opti Application - Handles web interface routes
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from typing import Optional
import os

router = APIRouter()
templates = Jinja2Templates(directory="opti/api/templates")

@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """
    Main dashboard page with quick task capture and calendar slots
    """
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "title": "Dashboard",
            "active_page": "dashboard"
        }
    )

@router.get("/tasks", response_class=HTMLResponse)
async def tasks_list(request: Request):
    """
    Tasks list page with CRUD functionality
    """
    return templates.TemplateResponse(
        request=request,
        name="tasks.html",
        context={
            "title": "Tasks",
            "active_page": "tasks"
        }
    )

@router.get("/calendar", response_class=HTMLResponse)
async def calendar_view(request: Request):
    """
    Calendar view with visual slot display and drag-and-drop
    """
    return templates.TemplateResponse(
        request=request,
        name="calendar.html",
        context={
            "title": "Calendar",
            "active_page": "calendar"
        }
    )

@router.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    """
    Settings page for advanced options
    """
    return templates.TemplateResponse(
        request=request,
        name="settings.html",
        context={
            "title": "Settings",
            "active_page": "settings"
        }
    )