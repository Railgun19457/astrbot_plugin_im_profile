from __future__ import annotations

from collections.abc import Mapping
from urllib.parse import quote

from astrbot.api.event import AstrMessageEvent
from astrbot.api.star import Context

from ..platforms.base import IMProfilePlatformAdapter
from ..platforms.qq_adapter import QQProfileAdapter

OFFICIAL_PLATFORMS = frozenset({"qq_official", "qq_official_webhook"})
OFFICIAL_PROVIDER = "railgun19457/astrbot_plugin_qq_official_plus"
OFFICIAL_SERVICE = "qq-official-api"
OFFICIAL_UNAVAILABLE = "官机头像查询需要 AstrBot 4.30.4 或以上版本及已启用的 QQ 官机增强 0.3.0 或以上版本。"


class IMProfileService:
    def __init__(
        self,
        adapters: Mapping[str, IMProfilePlatformAdapter] | None = None,
        *,
        context: Context | None = None,
    ) -> None:
        if adapters is None:
            qq_adapter = QQProfileAdapter()
            adapters = {"aiocqhttp": qq_adapter}
        self._adapters = dict(adapters)
        self._context = context

    def _resolve_adapter(self, event: AstrMessageEvent) -> IMProfilePlatformAdapter:
        platform_name = str(event.get_platform_name() or "").strip().lower()
        if not platform_name:
            raise RuntimeError("无法识别当前消息平台。")
        adapter = self._adapters.get(platform_name)
        if adapter is None:
            if platform_name in OFFICIAL_PLATFORMS:
                raise RuntimeError(
                    "QQ 官机支持查询头像，资料修改请在 QQ 开放平台进行。"
                )
            raise RuntimeError(
                f"暂不支持平台 {platform_name}。当前仅支持 QQ(aiocqhttp)。"
            )
        return adapter

    async def set_profile(
        self,
        event: AstrMessageEvent,
        nickname: str,
        personal_note: str,
        sex: str,
    ) -> str:
        adapter = self._resolve_adapter(event)
        await adapter.set_profile(
            event=event,
            nickname=nickname,
            personal_note=personal_note,
            sex=sex,
        )

        changed_items: list[str] = []
        if nickname:
            changed_items.append("昵称")
        if personal_note:
            changed_items.append("资料签名")
        if sex:
            changed_items.append("性别")

        suffix = f"（{', '.join(changed_items)}）" if changed_items else ""
        return f"资料已更新{suffix}。"

    async def set_avatar(self, event: AstrMessageEvent, avatar_url: str) -> str:
        adapter = self._resolve_adapter(event)
        await adapter.set_avatar(event=event, avatar_url=avatar_url)
        return "头像已更新。"

    async def set_signature(self, event: AstrMessageEvent, signature: str) -> str:
        adapter = self._resolve_adapter(event)
        await adapter.set_signature(event=event, signature=signature)
        return "个性签名已更新。"

    async def set_group_card(
        self,
        event: AstrMessageEvent,
        card: str,
        group_id: str | None,
    ) -> str:
        adapter = self._resolve_adapter(event)
        await adapter.set_group_card(event=event, card=card, group_id=group_id)

        target_group_id = (group_id or "").strip() or str(
            event.get_group_id() or ""
        ).strip()
        if not target_group_id:
            raise ValueError("当前消息不在群聊中，且未提供 group_id。")
        return f"个人群名片已更新（群 {target_group_id}）。"

    def resolve_avatar(
        self,
        event: AstrMessageEvent,
        user_id: str | None,
    ) -> tuple[str, str, bool]:
        adapter = self._resolve_adapter(event)
        requested_user_id = (user_id or "").strip()
        target_user_id = requested_user_id or str(event.get_self_id() or "").strip()
        if not target_user_id:
            raise ValueError("无法获取目标用户 ID，请显式传入 user_id。")

        avatar_url = adapter.get_avatar_url(target_user_id)
        return target_user_id, avatar_url, not bool(requested_user_id)

    async def get_avatar_info(
        self, event: AstrMessageEvent, user_id: str | None
    ) -> tuple[str, str, bool]:
        if event.get_platform_name() not in OFFICIAL_PLATFORMS:
            return self.resolve_avatar(event, user_id)

        target = (user_id or "").strip()
        if target and target.isascii() and target.isdecimal() and len(target) <= 12:
            return target, QQProfileAdapter().get_avatar_url(target), False

        services = getattr(self._context, "service", None)
        if services is None:
            raise RuntimeError(OFFICIAL_UNAVAILABLE)
        from astrbot.api.star import ServiceUnavailableError

        platform_id = event.get_platform_id()
        try:
            service = await services.require(
                OFFICIAL_PROVIDER, OFFICIAL_SERVICE, timeout=0
            )
            if target:
                appid = await service.resolve_appid(platform_id)
                if not appid:
                    raise RuntimeError("无法解析当前官机的 AppID。")
                url = f"https://q.qlogo.cn/qqapp/{quote(appid, safe='')}/{quote(target, safe='')}/100"
                return target, url, False

            result = await service.get_bot_info(platform_id)
        except ServiceUnavailableError as exc:
            raise RuntimeError(OFFICIAL_UNAVAILABLE) from exc

        if not result["ok"]:
            raise RuntimeError(
                f"查询官机资料失败：{result['message'] or result['code']}"
            )
        data = result["data"]
        avatar = str(data.get("avatar") or "").strip() if isinstance(data, dict) else ""
        if not avatar.startswith(("https://", "http://")):
            raise RuntimeError("官机资料中没有可用的头像 URL。")
        return str(data.get("id") or platform_id), avatar, True

    async def get_avatar_url(self, event: AstrMessageEvent, user_id: str | None) -> str:
        target_user_id, avatar_url, is_self = await self.get_avatar_info(event, user_id)
        if not is_self:
            return f"用户 {target_user_id} 的头像 URL: {avatar_url}"
        return f"机器人自身头像 URL: {avatar_url}"
