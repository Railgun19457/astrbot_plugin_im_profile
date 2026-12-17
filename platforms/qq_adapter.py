from __future__ import annotations

import base64
from pathlib import Path
from typing import ClassVar
from urllib.parse import unquote, urlparse

from .base import IMProfilePlatformAdapter, ProfileTarget


class QQProfileAdapter(IMProfilePlatformAdapter):
    platform_name = "aiocqhttp"
    _AVATAR_URL_TEMPLATE = "https://q4.qlogo.cn/headimg_dl?dst_uin={user_id}&spec=640"
    _SEX_MAP: ClassVar[dict[str, str]] = {
        "male": "male",
        "m": "male",
        "男": "male",
        "female": "female",
        "f": "female",
        "女": "female",
        "unknown": "unknown",
        "unk": "unknown",
        "未知": "unknown",
    }

    @staticmethod
    def _get_client(target: ProfileTarget):
        bot = getattr(target.event, "bot", None)
        if getattr(bot, "api", None) is None and target.platform is not None:
            bot = target.platform.get_client()
        if getattr(bot, "api", None) is None:
            raise RuntimeError(
                f"无法获取平台实例 {target.platform_id} 的 QQ 客户端，请检查 NapCat 连接。"
            )
        return bot

    @staticmethod
    async def _login_field(client, field: str) -> str:
        info = await client.api.call_action("get_login_info")
        if isinstance(info, dict):
            for record in (info, info.get("data")):
                if isinstance(record, dict):
                    value = str(record.get(field) or "").strip()
                    if value:
                        return value
        return ""

    async def get_self_id(self, target: ProfileTarget) -> str:
        self_id = str(target.event.get_self_id() or "").strip() if target.event else ""
        if not self_id.isdecimal() or int(self_id) == 0:
            self_id = await self._login_field(self._get_client(target), "user_id")
        if not self_id.isdecimal() or int(self_id) == 0:
            raise RuntimeError("无法获取目标机器人登录的 QQ 号。")
        return self_id

    @classmethod
    def _normalize_sex(cls, sex: str) -> str:
        normalized = sex.strip().lower()
        if not normalized:
            return ""
        mapped = cls._SEX_MAP.get(normalized)
        if mapped is None:
            raise ValueError("sex 仅支持 male/female/unknown。")
        return mapped

    @staticmethod
    def _parse_numeric_id(value: str | int | None, field_name: str) -> int:
        text = str(value or "").strip()
        if not text:
            raise ValueError(f"{field_name} 不能为空。")
        if not text.isdigit():
            raise ValueError(f"{field_name} 必须为数字。")
        return int(text)

    @staticmethod
    def _normalize_windows_drive_prefix(path_text: str) -> str:
        normalized = path_text.strip()
        if (
            len(normalized) > 2
            and normalized[0] == "/"
            and normalized[1].isalpha()
            and normalized[2] == ":"
        ):
            return normalized[1:]
        return normalized

    @classmethod
    def _resolve_local_avatar_path(cls, avatar_url: str) -> Path | None:
        text = avatar_url.strip()
        if not text:
            return None

        lowered = text.lower()
        if lowered.startswith(("http://", "https://")):
            return None
        if lowered.startswith("base64://"):
            return None

        parsed = urlparse(text)
        if parsed.scheme == "file":
            raw_path = unquote(parsed.path or "")
            raw_path = cls._normalize_windows_drive_prefix(raw_path)
            if parsed.netloc and parsed.netloc.lower() != "localhost":
                if (
                    len(parsed.netloc) == 2
                    and parsed.netloc[0].isalpha()
                    and parsed.netloc[1] == ":"
                ):
                    raw_path = cls._normalize_windows_drive_prefix(
                        f"{parsed.netloc}{raw_path}"
                    )
                else:
                    raw_path = f"//{parsed.netloc}{raw_path}"
            return Path(raw_path).expanduser().resolve()

        if "://" in text:
            return None

        raw_path = cls._normalize_windows_drive_prefix(text)
        return Path(raw_path).expanduser().resolve()

    async def set_profile(
        self,
        target: ProfileTarget,
        nickname: str,
        personal_note: str,
        sex: str,
    ) -> None:
        nickname_text = nickname.strip()
        personal_note_text = personal_note.strip()
        sex_text = sex.strip()

        if not (nickname_text or personal_note_text or sex_text):
            raise ValueError("请至少提供一个待更新字段：nickname/personal_note/sex。")

        client = self._get_client(target)
        required_nickname = nickname_text or await self._login_field(client, "nickname")
        if not required_nickname:
            raise ValueError("nickname 不能为空，且无法自动获取当前昵称。")

        payload: dict[str, str] = {"nickname": required_nickname}
        if personal_note_text:
            payload["personal_note"] = personal_note_text
        if sex_text:
            payload["sex"] = self._normalize_sex(sex_text)

        await client.api.call_action("set_qq_profile", **payload)

    async def set_avatar(self, target: ProfileTarget, avatar_url: str) -> None:
        url_text = avatar_url.strip()
        if not url_text:
            raise ValueError("avatar_url 不能为空。")

        client = self._get_client(target)
        local_path = self._resolve_local_avatar_path(url_text)

        if local_path is None:
            await client.api.call_action("set_qq_avatar", file=url_text)
            return

        if not local_path.is_file():
            raise ValueError(f"头像文件不存在：{local_path.as_posix()}")

        encoded = base64.b64encode(local_path.read_bytes()).decode("ascii")
        await client.api.call_action("set_qq_avatar", file=f"base64://{encoded}")

    async def set_signature(self, target: ProfileTarget, signature: str) -> None:
        long_nick = signature.strip()
        if not long_nick:
            raise ValueError("signature 不能为空。")

        client = self._get_client(target)
        await client.api.call_action("set_self_longnick", longNick=long_nick)

    async def set_group_card(
        self,
        target: ProfileTarget,
        card: str,
        group_id: str,
    ) -> None:
        card_text = card.strip()
        if not card_text:
            raise ValueError("card 不能为空。")

        group_id_num = self._parse_numeric_id(group_id, "group_id")
        self_id_num = int(await self.get_self_id(target))

        client = self._get_client(target)
        await client.api.call_action(
            "set_group_card",
            group_id=group_id_num,
            user_id=self_id_num,
            card=card_text[:60],
        )

    def get_avatar_url(self, user_id: str) -> str:
        qq_user_id = str(user_id).strip()
        if not qq_user_id:
            raise ValueError("user_id 不能为空。")
        if not qq_user_id.isdigit():
            raise ValueError("QQ user_id 必须为数字。")
        return self._AVATAR_URL_TEMPLATE.format(user_id=qq_user_id)
