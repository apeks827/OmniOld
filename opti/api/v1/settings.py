"""Settings API router (HTTP only)."""

from fastapi import APIRouter, Depends, Response, status

from opti.api.deps import get_settings_service
from opti.domains.settings.models import Setting
from opti.domains.settings.schemas import SettingResponse, SettingsListResponse, SettingUpdate
from opti.domains.settings.service import SettingsService

router = APIRouter(prefix="/settings", tags=["settings"])


def _to_setting_response(setting: Setting) -> SettingResponse:
    """Convert Setting model to API response."""
    return SettingResponse(
        key=setting.key,
        value=setting.value,
        updated_at=setting.updated_at.isoformat()
    )


@router.get(
    "",
    response_model=SettingsListResponse,
    summary="List all settings",
    description="Retrieve all user settings.",
    responses={
        200: {"description": "Successful settings list response"},
    }
)
async def list_settings(
    service: SettingsService = Depends(get_settings_service),
) -> SettingsListResponse:
    """Get all settings."""
    settings = await service.get_all_settings()
    return SettingsListResponse(
        settings=[_to_setting_response(setting) for setting in settings],
        total=len(settings)
    )


@router.get(
    "/{key}",
    response_model=SettingResponse,
    summary="Get setting",
    description="Retrieve a specific setting by key.",
    responses={
        200: {"description": "Setting found"},
        404: {"description": "Setting not found"}
    }
)
async def get_setting(
    key: str,
    service: SettingsService = Depends(get_settings_service),
) -> SettingResponse:
    """Get setting by key."""
    setting = await service.get_setting(key)
    return _to_setting_response(setting)


@router.patch(
    "/{key}",
    response_model=SettingResponse,
    summary="Update setting",
    description="Update a specific setting value.",
    responses={
        200: {"description": "Setting updated successfully"},
        404: {"description": "Setting not found"},
        422: {"description": "Invalid update data"}
    }
)
async def update_setting(
    key: str,
    payload: SettingUpdate,
    service: SettingsService = Depends(get_settings_service),
) -> SettingResponse:
    """Update setting value."""
    setting = await service.update_setting(key, payload)
    return _to_setting_response(setting)


@router.delete(
    "/{key}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete setting",
    description="Permanently delete a setting by key.",
    responses={
        204: {"description": "Setting deleted successfully"},
        404: {"description": "Setting not found"}
    }
)
async def delete_setting(
    key: str,
    service: SettingsService = Depends(get_settings_service),
) -> Response:
    """Delete setting by key."""
    await service.repository.delete_setting(key)
    return Response(status_code=status.HTTP_204_NO_CONTENT)