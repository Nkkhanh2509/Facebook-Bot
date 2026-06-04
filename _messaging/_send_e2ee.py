
from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any, Optional

from _messaging._listening_e2ee import (
    BridgeError,
    _BridgeProcess,
    _resolve_binary,
    parse_cookie_string,
    listeningE2EEEvent,
    _REQUIRED_COOKIES,
)

E2EE_MESSENGER_SERVER = "msgr"

def _resolve_device_path(device_path: str | None) -> str | None:
    if not device_path:
        return None
    path = Path(device_path).expanduser()
    if not path.is_absolute():
        path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)

def normalize_chat_jid(target: str | int, *, default_server: str = E2EE_MESSENGER_SERVER) -> str:
    target_str = str(target or "").strip()
    if not target_str:
        raise ValueError("Thiếu chat_jid hoặc Facebook user ID để gửi E2EE.")

    if target_str.lower().startswith(("fbid:", "facebook:")):
        target_str = target_str.split(":", 1)[1].strip()

    if "@" in target_str:
        return target_str

    if not target_str.isdigit():
        raise ValueError(
            "chat_jid phải là JID đầy đủ (`<id>@msgr`) hoặc Facebook numeric ID. "
            f"Giá trị nhận được: {target!r}"
        )

    server = (default_server or E2EE_MESSENGER_SERVER).strip().lstrip("@")
    return f"{target_str}@{server}"

def chat_jid_from_user_id(user_id: str | int) -> str:
    return normalize_chat_jid(user_id)

class api:

    def __init__(self,
                 listener: Optional[listeningE2EEEvent] = None,
                 dataFB: Optional[dict] = None,
                 *,
                 log_level: str = "none",
                 device_path: Optional[str] = None,
                 e2ee_memory_only: bool = True,
                 binary_path: Optional[str] = None) -> None:

        if listener is None and dataFB is None:
            raise ValueError(
                "Phải truyền `listener=` (reuse) HOẶC `dataFB=` (standalone)."
            )
        if listener is not None and dataFB is not None:
            raise ValueError(
                "Truyền `listener=` HOẶC `dataFB=`, không được cả hai."
            )

        self._listener = listener
        self._owns_bridge = listener is None

        self.dataFB = dataFB
        self.log_level = log_level
        self.device_path = device_path
        self.e2ee_memory_only = e2ee_memory_only
        self._binary_path_override = binary_path
        self._bridge: Optional[_BridgeProcess] = None
        self._connected = False

        self.results: dict[str, Any] = {}
        self.chat_jid = None
        self.content = None
        self.replyToId = None
        self.replyToSenderJid = None

    @property
    def bridge(self) -> _BridgeProcess:
        if self._listener is not None:
            br = self._listener._bridge
            if br is None:
                raise RuntimeError(
                    "Listener chưa connect — gọi listener.connect_mqtt() "
                    "(thường trong daemon thread) trước khi send."
                )
            return br
        if self._bridge is None:
            raise RuntimeError(
                "Standalone sender chưa connect — gọi sender.connect() trước."
            )
        return self._bridge

    def connect(self, *, enable_e2ee: bool = True, timeout: float = 120.0) -> dict[str, Any]:
        if self._listener is not None:
            raise RuntimeError("connect() chỉ dùng cho standalone mode.")
        if self._connected:
            return {"already": True}

        binary = (
            Path(self._binary_path_override)
            if self._binary_path_override else _resolve_binary()
        )
        self._bridge = _BridgeProcess(binary)

        cks = parse_cookie_string(self.dataFB["cookieFacebook"])
        missing = [c for c in _REQUIRED_COOKIES if c not in cks]
        if missing:
            self._bridge.close()
            self._bridge = None
            raise ValueError(f"Thiếu cookie bắt buộc cho E2EE: {missing}")
        keep = {"c_user", "xs", "datr", "fr", "sb", "wd", "presence"}
        cookies = {k: v for k, v in cks.items() if k in keep}

        cfg: dict[str, Any] = {
            "cookies": cookies,
            "platform": "facebook",
            "logLevel": self.log_level,
            "e2eeMemoryOnly": self.e2ee_memory_only,
        }
        device_path = _resolve_device_path(self.device_path)
        if device_path:
            cfg["devicePath"] = device_path

        self._bridge.call("newClient", cfg)
        info = self._bridge.call("connect", timeout=timeout)
        if enable_e2ee:
            self._bridge.call("connectE2EE", timeout=timeout)
        self._connected = True
        print(f"[{datetime.datetime.now()}] E2EE sender ready "
              f"(user={(info.get('user') or {}).get('id')})")
        return info

    def send(self, chat_jid: str | int, contentSend: str,
             replyMessage: str = "",
             replySenderJid: str | int = "",
             timeout: float = 180.0) -> dict[str, Any]:
        try:
            normalized_chat_jid = normalize_chat_jid(chat_jid)
            normalized_reply_sender_jid = (
                normalize_chat_jid(replySenderJid) if replySenderJid else ""
            )
        except ValueError as exc:
            self.results = {
                "error": 1,
                "payload": {
                    "error-decription": str(exc),
                    "error-code": "invalid_chat_jid",
                },
            }
            return self.results

        self.chat_jid = normalized_chat_jid
        self.content = str(contentSend)
        self.replyToId = replyMessage or ""
        self.replyToSenderJid = normalized_reply_sender_jid

        try:
            data = self.bridge.call("sendE2EEMessage", {
                "chatJid": self.chat_jid,
                "text": self.content,
                "replyToId": self.replyToId,
                "replyToSenderJid": self.replyToSenderJid,
            }, timeout=timeout)
        except BridgeError as exc:
            self.results = {
                "error": 1,
                "payload": {
                    "error-decription": str(exc),
                    "error-code": "bridge_error",
                },
            }
            return self.results
        except RuntimeError as exc:
            self.results = {
                "error": 1,
                "payload": {
                    "error-decription": str(exc),
                    "error-code": "not_connected",
                },
            }
            return self.results

        self.results = {
            "success": 1,
            "payload": {
                "messageID": data.get("messageId") or data.get("id"),
                "timestamp": data.get("timestampMs") or data.get("timestamp") or 0,
            },
        }
        return self.results

    def send_to_user(self, user_id: str | int, contentSend: str,
                     replyMessage: str = "",
                     replySenderJid: str | int = "",
                     timeout: float = 180.0) -> dict[str, Any]:
        return self.send(
            chat_jid=chat_jid_from_user_id(user_id),
            contentSend=contentSend,
            replyMessage=replyMessage,
            replySenderJid=replySenderJid,
            timeout=timeout,
        )

    def reply(self, evt_data: dict, contentSend: str) -> dict[str, Any]:
        return self.send(
            chat_jid=evt_data.get("chatJid", ""),
            contentSend=contentSend,
            replyMessage=evt_data.get("id", ""),
            replySenderJid=evt_data.get("senderJid", ""),
        )

    def close(self) -> None:
        if self._owns_bridge and self._bridge is not None:
            self._bridge.close()
            self._bridge = None
            self._connected = False

    def __enter__(self) -> "api":
        if self._owns_bridge and not self._connected:
            self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()