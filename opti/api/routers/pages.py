"""
Page Router for Opti Application - Renders page templates for HTMX updates
"""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="opti/api/templates")
router = APIRouter()

@router.get("/partials/tasks", response_class=HTMLResponse)
async def tasks_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/tasks_list.html"
    )

@router.get("/partials/calendar", response_class=HTMLResponse)
async def calendar_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/calendar_view.html"
    )

@router.get("/partials/dashboard-slots", response_class=HTMLResponse)
async def dashboard_slots_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/dashboard_slots.html"
    )

@router.get("/partials/quick-task-form", response_class=HTMLResponse)
async def quick_task_form_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/quick_task_form.html"
    )

@router.get("/partials/settings", response_class=HTMLResponse)
async def settings_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/settings_sections.html"
    )

@router.get("/partials/navigation", response_class=HTMLResponse)
async def navigation_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/navigation.html",
        context={
            "active_page": request.query_params.get("active_page", "dashboard")
        }
    )

@router.get("/partials/theme-toggle", response_class=HTMLResponse)
async def theme_toggle_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/theme_toggle.html"
    )

@router.get("/partials/dashboard-stats", response_class=HTMLResponse)
async def dashboard_stats_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/dashboard_stats.html"
    )

@router.get("/partials/task-item/{task_id}", response_class=HTMLResponse)
async def task_item_partial(request: Request, task_id: int):
    return templates.TemplateResponse(
        request=request,
        name="partials/task_item.html",
        context={
            "task": {
                "id": task_id,
                "title": f"Task {task_id}",
                "completed": False
            }
        }
    )

@router.get("/partials/calendar-slot/{slot_id}", response_class=HTMLResponse)
async def calendar_slot_partial(request: Request, slot_id: int):
    return templates.TemplateResponse(
        request=request,
        name="partials/calendar_slot.html",
        context={
            "slot": {
                "id": slot_id,
                "time": "10:00 AM",
                "task": "Slot Task"
            }
        }
    )
