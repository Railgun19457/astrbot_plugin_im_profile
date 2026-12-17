from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from astrbot.api.event import AstrMessageEvent
from astrbot.api.platform import Platform


@dataclass(frozen=True, slots=True)
class ProfileTarget:
    platform_id: str
    platform_name: str
    # 仅当前实例可使用来源事件的客户端、机器人 ID 和群号。
    event: AstrMessageEvent | None
    platform: Platform | None


class IMProfilePlatformAdapter(ABC):
    platform_name: str

    @abstractmethod
    async def set_profile(
        self,
        target: ProfileTarget,
        nickname: str,
        personal_note: str,
        sex: str,
    ) -> None:
        pass

    @abstractmethod
    async def set_avatar(self, target: ProfileTarget, avatar_url: str) -> None:
        pass

    @abstractmethod
    async def set_signature(self, target: ProfileTarget, signature: str) -> None:
        pass

    @abstractmethod
    async def set_group_card(
        self,
        target: ProfileTarget,
        card: str,
        group_id: str,
    ) -> None:
        pass

    @abstractmethod
    async def get_self_id(self, target: ProfileTarget) -> str:
        pass

    @abstractmethod
    def get_avatar_url(self, user_id: str) -> str:
        pass
