"""Notification delivery mechanism."""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from opti.core.config import get_settings
from opti.domains.notifications.models import Notification

logger = logging.getLogger(__name__)


class NotificationDeliveryService:
    """Service for delivering notifications via OpenClaw-backed channels."""

    def __init__(self, fallback_log_dir: Optional[Path] = None):
        self.fallback_log_dir = fallback_log_dir or Path("logs")
        self.fallback_log_dir.mkdir(parents=True, exist_ok=True)
        self.settings = get_settings()

    async def deliver(self, notification: Notification) -> tuple[bool, Optional[str]]:
        """
        Deliver notification via OpenClaw.

        Returns:
            (success, error_message)

        Semantics:
        - success=True only when OpenClaw confirms send success
        - success=False when OpenClaw returns an error or confirmation is ambiguous
        - file fallback is best-effort audit logging and does not change failed->success
        """
        if notification.channel not in {"openclaw", "telegram", "discord", "slack", "signal", "whatsapp", "googlechat", "irc", "imessage", "line"}:
            return False, f"Unsupported channel: {notification.channel}"

        payload = json.loads(notification.payload_json)
        message_text = self._format_message(notification.type.value, payload)
        channel = self._resolve_channel(notification)
        target = self._resolve_target(notification)

        success, error_message = await self._deliver_via_openclaw(
            channel=channel,
            target=target,
            message_text=message_text,
        )
        if success:
            return True, None

        fallback_success, fallback_error = await self._fallback_to_file(notification, message_text)
        if fallback_success:
            combined_error = f"{error_message}; fallback logged to file"
        else:
            combined_error = f"{error_message}; fallback logging failed: {fallback_error}"
        return False, combined_error

    def _resolve_channel(self, notification: Notification) -> str:
        if notification.channel == "openclaw":
            return self.settings.notification_channel
        return notification.channel or self.settings.notification_channel

    def _resolve_target(self, notification: Notification) -> str:
        return notification.recipient or self.settings.notification_recipient

    async def _deliver_via_openclaw(self, channel: str, target: str, message_text: str) -> tuple[bool, Optional[str]]:
        """Send a real message through `openclaw message send --json`."""
        cmd = [
            "openclaw",
            "message",
            "send",
            "--channel",
            channel,
            "--target",
            target,
            "--message",
            message_text,
            "--json",
        ]

        logger.info("[NOTIFICATION] Sending via OpenClaw: channel=%s target=%s", channel, target)

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError:
            return False, "OpenClaw command not found. Is OpenClaw installed and in PATH?"
        except Exception as exc:
            logger.error("[NOTIFICATION] Failed to start OpenClaw process", exc_info=True)
            return False, f"Failed to start OpenClaw delivery process: {exc}"

        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30.0)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            return False, "OpenClaw delivery timed out after 30 seconds"

        stdout_str = stdout.decode("utf-8", errors="replace").strip()
        stderr_str = stderr.decode("utf-8", errors="replace").strip()

        if proc.returncode != 0:
            error_detail = stderr_str or stdout_str or "unknown error"
            logger.error(
                "[NOTIFICATION] OpenClaw delivery failed: exit=%s detail=%s",
                proc.returncode,
                error_detail,
            )
            return False, f"OpenClaw delivery failed with exit code {proc.returncode}: {error_detail}"

        parsed_response, parse_error = self._parse_openclaw_json(stdout_str)
        if parse_error:
            logger.error("[NOTIFICATION] OpenClaw success exit but unreadable JSON: %s", parse_error)
            return False, f"OpenClaw delivery returned unparseable JSON: {parse_error}"

        message_id = self._extract_message_id(parsed_response)
        if not message_id:
            logger.error("[NOTIFICATION] OpenClaw success exit but no messageId in response: %s", parsed_response)
            return False, "OpenClaw delivery did not include payload.messageId confirmation"

        logger.info("[NOTIFICATION] OpenClaw delivery confirmed: messageId=%s", message_id)
        return True, None

    def _parse_openclaw_json(self, stdout_str: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        if not stdout_str:
            return None, "empty stdout"

        try:
            data = json.loads(stdout_str)
            if isinstance(data, dict):
                return data, None
            return None, "stdout JSON was not an object"
        except json.JSONDecodeError:
            start = stdout_str.find("{")
            end = stdout_str.rfind("}")
            if start == -1 or end == -1 or end < start:
                return None, "no JSON object found in stdout"
            candidate = stdout_str[start : end + 1]
            try:
                data = json.loads(candidate)
            except json.JSONDecodeError as exc:
                return None, str(exc)
            if not isinstance(data, dict):
                return None, "stdout JSON was not an object"
            return data, None

    def _extract_message_id(self, response: Dict[str, Any]) -> Optional[str]:
        payload = response.get("payload")
        if isinstance(payload, dict):
            message_id = payload.get("messageId") or payload.get("id")
            if message_id is not None:
                return str(message_id)
        message_id = response.get("messageId") or response.get("id")
        if message_id is not None:
            return str(message_id)
        return None

    async def _fallback_to_file(self, notification: Notification, message_text: str) -> tuple[bool, Optional[str]]:
        """Best-effort fallback audit log when OpenClaw delivery fails."""
        try:
            date_str = datetime.now().strftime("%Y%m%d")
            log_file = self.fallback_log_dir / f"notifications-{date_str}.log"
            timestamp = datetime.now().isoformat()
            log_entry = f"[{timestamp}] [{notification.type.value}] {message_text}\n"
            with open(log_file, "a", encoding="utf-8") as file_handle:
                file_handle.write(log_entry)
            logger.warning("[NOTIFICATION] OpenClaw delivery failed; wrote fallback copy to %s", log_file)
            return True, None
        except Exception as exc:
            logger.error("[NOTIFICATION] Fallback file delivery failed", exc_info=True)
            return False, str(exc)

    def _format_message(self, notification_type: str, payload: Dict[str, Any]) -> str:
        """Format notification payload as text message."""
        if notification_type == "morning_brief":
            return self._format_morning_brief(payload)
        return json.dumps(payload, ensure_ascii=False)

    def _format_morning_brief(self, payload: Dict[str, Any]) -> str:
        """Format morning brief payload as text message."""
        summary = payload.get("summary", "Your daily plan is ready.")
        suggestions = payload.get("suggestions", [])
        link = payload.get("link", "")
        date = payload.get("date", "")

        text = "🌅 Good morning!\n\n"
        if date:
            text += f"📅 {date}\n\n"
        text += f"{summary}\n\n"

        if suggestions:
            text += "💡 Top suggestions:\n"
            for index, suggestion in enumerate(suggestions[:3], 1):
                suggestion_text = suggestion.get("text", "") if isinstance(suggestion, dict) else str(suggestion)
                text += f"{index}. {suggestion_text}\n"
            text += "\n"

        if link:
            text += f"👉 View details: {link}"

        return text

