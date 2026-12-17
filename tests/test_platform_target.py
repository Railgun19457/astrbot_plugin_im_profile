import asyncio
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, call

from astrbot.api.platform import PlatformMetadata
from astrbot.core.agent_wakeup import wake_main_agent
from astrbot_plugin_im_profile.core.profile_service import IMProfileService
from astrbot_plugin_im_profile.main import IMProfilePlugin
from astrbot_plugin_im_profile.tools import build_llm_tools


def make_platform(instance_id, name="aiocqhttp"):
    platform = Mock()
    platform.meta.return_value = PlatformMetadata(name, "", instance_id)
    platform.get_client.return_value.api.call_action = AsyncMock()
    return platform


class PlatformTargetTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.platforms = {
            "first": make_platform("first"),
            "second": make_platform("second"),
            "official": make_platform("official", "qq_official"),
        }
        self.context = Mock()
        self.context.get_platform_inst.side_effect = self.platforms.get
        self.context.get_event_queue.return_value = asyncio.Queue()
        self.service = IMProfileService(context=self.context)
        self.first = self.platforms["first"].get_client.return_value.api.call_action
        self.second = self.platforms["second"].get_client.return_value.api.call_action
        await wake_main_agent(
            self.context,
            umo="second:FriendMessage:None",
            user_prompt="修改昵称",
            source="cron",
        )
        self.event = self.context.get_event_queue().get_nowait()

        plugin = IMProfilePlugin.__new__(IMProfilePlugin)
        plugin.profile_service = self.service
        self.tools = {tool.name: tool for tool in build_llm_tools(plugin)}

    async def test_cron_uses_session_platform_without_event_bot(self):
        for tool in self.tools.values():
            self.assertIn("platform_id", tool.parameters["properties"])
            self.assertNotIn("platform_id", tool.parameters.get("required", []))
        wrapper = SimpleNamespace(context=SimpleNamespace(event=self.event))
        await self.tools["set_profile"].call(wrapper, nickname="夜班")
        self.second.assert_awaited_once_with("set_qq_profile", nickname="夜班")
        self.first.assert_not_awaited()

    async def test_empty_recipient_and_admin_override(self):
        await wake_main_agent(
            self.context,
            umo="second:FriendMessage:",
            user_prompt="修改昵称",
            source="cron",
            role="admin",
        )
        event = self.context.get_event_queue().get_nowait()
        wrapper = SimpleNamespace(context=SimpleNamespace(event=event))
        await self.tools["set_profile"].call(wrapper, nickname="白班")
        await self.tools["set_profile"].call(
            wrapper, nickname="夜班", platform_id="first"
        )
        self.second.assert_awaited_once_with("set_qq_profile", nickname="白班")
        self.first.assert_awaited_once_with("set_qq_profile", nickname="夜班")

    async def test_member_cannot_switch_instances(self):
        self.context.get_platform_inst.reset_mock()
        with self.assertRaisesRegex(RuntimeError, "仅管理员"):
            await self.service.set_profile(self.event, "夜班", "", "", "first")
        with self.assertRaisesRegex(RuntimeError, "仅管理员"):
            await self.service.get_avatar_info(self.event, None, "official")
        self.context.get_platform_inst.assert_not_called()
        self.first.assert_not_awaited()
        self.second.assert_not_awaited()

    async def test_same_instance_prefers_event_client(self):
        self.event.bot = SimpleNamespace(api=SimpleNamespace(call_action=AsyncMock()))
        await self.service.set_avatar(self.event, "https://example.org/a.png", "second")
        self.event.bot.api.call_action.assert_awaited_once_with(
            "set_qq_avatar", file="https://example.org/a.png"
        )
        self.second.assert_not_awaited()

    async def test_admin_cross_instance_does_not_reuse_source_identity(self):
        self.event.role = "admin"
        self.event.bot = self.platforms["second"].get_client()
        self.event.message_obj.self_id = "222"
        self.event.message_obj.group_id = "888"
        self.first.return_value = {"data": {"user_id": 111, "nickname": "A"}}
        with self.assertRaisesRegex(ValueError, "group_id"):
            await self.service.set_group_card(self.event, "卡片", None, "first")
        await self.service.set_group_card(self.event, "卡片", "777", "first")
        await self.service.set_profile(self.event, "", "签名", "", "first")
        self.assertEqual(
            self.first.await_args_list,
            [
                call("get_login_info"),
                call("set_group_card", group_id=777, user_id=111, card="卡片"),
                call("get_login_info"),
                call("set_qq_profile", nickname="A", personal_note="签名"),
            ],
        )
        self.second.assert_not_awaited()

    async def test_cron_self_avatar_uses_login_id(self):
        self.second.return_value = {"user_id": 222}
        uid, url, is_self = await self.service.get_avatar_info(self.event, None)
        self.assertTrue(is_self)
        self.assertEqual(uid, "222")
        self.assertIn("dst_uin=222", url)

    async def test_invalid_or_read_only_target_never_falls_back(self):
        self.event.role = "admin"
        for target in ("missing", "official"):
            with self.assertRaises(RuntimeError):
                await self.service.set_profile(self.event, "测试", "", "", target)
        del self.platforms["second"]
        with self.assertRaises(RuntimeError):
            await self.service.set_profile(self.event, "测试", "", "")
        self.first.assert_not_awaited()
        self.second.assert_not_awaited()

    async def test_admin_official_avatar_uses_target_platform_id(self):
        self.event.role = "admin"
        official = Mock()
        official.resolve_appid = AsyncMock(return_value="test-app")
        self.context.service.require = AsyncMock(return_value=official)
        _, url, _ = await self.service.get_avatar_info(self.event, "openid", "official")
        official.resolve_appid.assert_awaited_once_with("official")
        self.assertIn("test-app/openid", url)
