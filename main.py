from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, ClassVar

from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star
from astrbot.core.agent.tool import ToolExecResult

from .core.config import IMProfileSettings, load_settings
from .core.profile_service import IMProfileService
from .tools import build_llm_tools


class IMProfilePlugin(Star):
    LLM_TOOL_NAME_BY_OPTION: ClassVar[dict[str, str]] = {
        "profile": "set_profile",
        "avatar": "set_avatar",
        "group_card": "set_group_card",
        "avatar_lookup": "get_avatar",
    }

    def __init__(self, context: Context, config: dict[str, Any] | None = None):
        super().__init__(context)
        self.context = context
        self.config: dict[str, Any] = config or {}

        self.settings: IMProfileSettings = IMProfileSettings(llm_tool_options=set())
        self.llm_tool_options: set[str] = set()
        self.profile_service = IMProfileService(context=context)

        self._load_config()
        self._register_llm_tools()

    def _load_config(self) -> None:
        self.settings = load_settings(self.config)
        self.llm_tool_options = self.settings.llm_tool_options
        logger.info(
            "im_profile 配置加载完成：llm_tool_options=%s",
            sorted(self.llm_tool_options),
        )

    def _unregister_llm_tools(self) -> None:
        """移除本插件注册的函数工具，避免关闭配置后仍出现在工具列表。"""

        tool_mgr = self.context.get_llm_tool_manager()
        im_profile_tool_names = set(self.LLM_TOOL_NAME_BY_OPTION.values())
        tool_mgr.func_list = [
            tool
            for tool in tool_mgr.func_list
            if not (
                tool.name in im_profile_tool_names
                and getattr(tool, "handler_module_path", None) == self.__module__
            )
        ]

    def _register_llm_tools(self) -> None:
        """按配置注册 im_profile 函数工具。"""

        self._unregister_llm_tools()
        if not self.llm_tool_options:
            logger.info("im_profile 函数工具未启用，跳过注册。")
            return

        enabled_tool_names = {
            self.LLM_TOOL_NAME_BY_OPTION[option]
            for option in self.llm_tool_options
            if option in self.LLM_TOOL_NAME_BY_OPTION
        }
        tools = [
            tool for tool in build_llm_tools(self) if tool.name in enabled_tool_names
        ]
        if tools:
            self.context.add_llm_tools(*tools)

        logger.info(
            "im_profile 函数工具配置：选项=%s，已注册=%s",
            sorted(self.llm_tool_options),
            sorted(tool.name for tool in tools),
        )

    @filter.on_astrbot_loaded()
    async def on_astrbot_loaded(self):
        self._register_llm_tools()

    @filter.on_plugin_loaded()
    async def on_plugin_loaded(self, metadata):
        if getattr(metadata, "module_path", None) == self.__module__:
            self._register_llm_tools()

    async def _run_llm_tool(
        self,
        action: str,
        runner: Callable[[], Awaitable[ToolExecResult]],
        failure_message: str,
    ) -> ToolExecResult:
        try:
            return await runner()
        except (ValueError, RuntimeError) as exc:
            logger.warning("im_profile 函数工具 %s 参数或平台检查失败：%s", action, exc)
            return str(exc)
        except Exception:  # noqa: BLE001
            logger.exception("im_profile 函数工具 %s 执行失败", action)
            return failure_message

    async def set_profile(
        self,
        event: AstrMessageEvent,
        nickname: str,
        personal_note: str,
        sex: str,
        platform_id: str | None = None,
    ) -> str:
        return await self.profile_service.set_profile(
            event=event,
            platform_id=platform_id,
            nickname=nickname,
            personal_note=personal_note,
            sex=sex,
        )

    async def set_avatar(
        self, event: AstrMessageEvent, avatar_url: str, platform_id: str | None = None
    ) -> str:
        return await self.profile_service.set_avatar(
            event=event, platform_id=platform_id, avatar_url=avatar_url
        )

    async def set_signature(
        self, event: AstrMessageEvent, signature: str, platform_id: str | None = None
    ) -> str:
        return await self.profile_service.set_signature(
            event=event, platform_id=platform_id, signature=signature
        )

    async def set_group_card(
        self,
        event: AstrMessageEvent,
        card: str,
        group_id: str | None,
        platform_id: str | None = None,
    ) -> str:
        return await self.profile_service.set_group_card(
            event=event,
            platform_id=platform_id,
            card=card,
            group_id=group_id,
        )

    async def get_avatar_url(
        self,
        event: AstrMessageEvent,
        user_id: str | None,
        platform_id: str | None = None,
    ) -> str:
        return await self.profile_service.get_avatar_url(
            event=event, platform_id=platform_id, user_id=user_id
        )

    async def get_avatar_info(
        self,
        event: AstrMessageEvent,
        user_id: str | None,
        platform_id: str | None = None,
    ) -> tuple[str, str, bool]:
        return await self.profile_service.get_avatar_info(
            event=event, platform_id=platform_id, user_id=user_id
        )
