"""
Page Router for Opti Application - Renders page templates for HTMX updates
"""
from datetime import date
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from opti.api.deps import get_task_service, get_calendar_service, get_current_user_id
from opti.domain.tasks.service import TaskService
from opti.domain.calendar.service import CalendarSlotService

templates = Jinja2Templates(directory="opti/api/templates")
router = APIRouter()

@router.get("/partials/tasks", response_class=HTMLResponse)
async def tasks_partial(
    request: Request,
    task_service: TaskService = Depends(get_task_service),
    user_id: str = Depends(get_current_user_id)
):
    tasks = await task_service.list_tasks(user_id=user_id)
    return templates.TemplateResponse(
        request=request,
        name="partials/tasks_list.html",
        context={"tasks": tasks}
    )

@router.get("/partials/calendar", response_class=HTMLResponse)
async def calendar_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/calendar_view.html"
    )

@router.get("/partials/dashboard-slots", response_class=HTMLResponse)
async def dashboard_slots_partial(
    request: Request,
    calendar_service: CalendarSlotService = Depends(get_calendar_service),
    user_id: str = Depends(get_current_user_id)
):
    from datetime import datetime, timedelta
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today + timedelta(days=1)
    slots = await calendar_service.get_slots_by_time_range(
        user_id=user_id, 
        start_time=today, 
        end_time=tomorrow
    )
    return templates.TemplateResponse(
        request=request,
        name="partials/dashboard_slots.html",
        context={"slots": slots}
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
async def dashboard_stats_partial(
    request: Request,
    task_service: TaskService = Depends(get_task_service),
    user_id: str = Depends(get_current_user_id)
):
    tasks = await task_service.list_tasks(user_id=user_id)
    total = len(tasks)
    completed = sum(1 for task in tasks if task.status == "completed")
    pending = total - completed
    
    return templates.TemplateResponse(
        request=request,
        name="partials/dashboard_stats.html",
        context={
            "total_tasks": total,
            "completed_tasks": completed,
            "pending_tasks": pending
        }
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


# P1: Form submission endpoints

@router.post("/partials/tasks/create", response_class=HTMLResponse)
async def create_task_partial(
    request: Request,
    title: str = Form(...),
    description: str = Form(None),
    task_service: TaskService = Depends(get_task_service),
    user_id: str = Depends(get_current_user_id)
):
    from opti.domain.tasks.models import TaskCreate
    
    task_data = TaskCreate(
        title=title,
        description=description
    )
    await task_service.create_task(user_id=user_id, task_data=task_data)
    tasks = await task_service.list_tasks(user_id=user_id)
    return templates.TemplateResponse(
        request=request,
        name="partials/tasks_list.html",
        context={"tasks": tasks}
    )


@router.post("/partials/tasks/{task_id}/complete", response_class=HTMLResponse)
async def complete_task_partial(
    request: Request,
    task_id: str,
    task_service: TaskService = Depends(get_task_service),
    user_id: str = Depends(get_current_user_id)
):
    await task_service.complete_task(task_id=task_id, user_id=user_id)
    task = await task_service.get_task(task_id=task_id, user_id=user_id)
    return templates.TemplateResponse(
        request=request,
        name="partials/task_item.html",
        context={"task": task}
    )


@router.delete("/partials/tasks/{task_id}", response_class=HTMLResponse)
async def delete_task_partial(
    task_id: str,
    task_service: TaskService = Depends(get_task_service),
    user_id: str = Depends(get_current_user_id)
):
    await task_service.delete_task(task_id=task_id, user_id=user_id)
    return HTMLResponse(content="", status_code=200)


@router.get("/partials/tasks/{task_id}/edit", response_class=HTMLResponse)
async def edit_task_form_partial(
    request: Request,
    task_id: str,
    task_service: TaskService = Depends(get_task_service),
    user_id: str = Depends(get_current_user_id)
):
    task = await task_service.get_task(task_id=task_id, user_id=user_id)
    return templates.TemplateResponse(
        request=request,
        name="partials/task_edit_form.html",
        context={"task": task}
    )


@router.post("/partials/tasks/{task_id}/update", response_class=HTMLResponse)
async def update_task_partial(
    request: Request,
    task_id: str,
    title: str = Form(...),
    description: str = Form(None),
    task_service: TaskService = Depends(get_task_service),
    user_id: str = Depends(get_current_user_id)
):
    from opti.domain.tasks.models import TaskUpdate
    
    task_data = TaskUpdate(
        title=title,
        description=description
    )
    await task_service.update_task(task_id=task_id, user_id=user_id, task_data=task_data)
    task = await task_service.get_task(task_id=task_id, user_id=user_id)
    return templates.TemplateResponse(
        request=request,
        name="partials/task_item.html",
        context={"task": task}
    )
