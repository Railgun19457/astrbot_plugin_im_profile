# 个人资料管理插件 (IM Profile)

![:name](https://count.getloli.com/@astrbot_plugin_im_profile?name=astrbot_plugin_im_profile&theme=miku&padding=7&offset=0&align=top&scale=1&pixelated=1&darkmode=auto)

## 让 Bot 可以通过 LLM Tool 管理自身资料

> [!note]
> `aiocqhttp` / NapCat 支持资料修改和头像查询。QQ 官机（WebSocket / Webhook）支持头像查询，官机资料在 QQ 开放平台管理。

***

### 主要特性

- 支持修改 Bot 基础资料：昵称、资料签名、性别
- 支持修改 Bot 头像（远程 URL、本地文件路径、`file://`）
- 支持修改 Bot 在群内的个人群名片
- 支持查询 Bot 自身或指定 QQ 用户的头像 URL
- 头像查询工具会在可用时返回图片内容，便于支持图像输入的模型继续处理
- 支持通过配置项精细控制每个 LLM Tool 的启用状态

### LLM Tool 列表

- `set_profile`
  - 功能：修改基础资料（昵称、资料签名、性别）
  - 参数：`nickname`、`personal_note`、`sex`
  - `sex` 支持：`male` / `female` / `unknown`（也支持常见同义词）

- `set_avatar`
  - 功能：修改头像
  - 参数：`avatar_url`

- `set_group_card`
  - 功能：修改群内个人群名片
  - 参数：`card`、`group_id`（可选，不填默认使用当前群）

- `get_avatar`
  - 功能：查询头像 URL，并在可下载时返回图片内容
  - 参数：`user_id`（可选，可填 QQ 号或当前官机下的用户 OpenID，不填默认查询 Bot 自身）

### 配置项

- `llm_tool_options`
  - 类型：`list`
  - 默认值：`["profile", "avatar", "group_card", "avatar_lookup"]`
  - 可选值：
    - `profile`：启用 `set_profile`
    - `avatar`：启用 `set_avatar`
    - `group_card`：启用 `set_group_card`
    - `avatar_lookup`：启用 `get_avatar`


### 使用示例（自然语言）

- `把你的昵称改成 AstrBot，签名改成 Hello World`
- `把你的头像改成 https://example.com/avatar.png`
- `把你的头像改成这个[图片]`
- `把你在这个群的名片改成 小助手`
- `你的头像是什么`
- `@xxxx的头像是什么`

### 注意事项

- 查询 QQ 官机自身头像或 OpenID 头像，需要 AstrBot 4.30.4 或以上版本，以及已启用的 QQ 官机增强 0.3.0 或以上版本。直接按 QQ 号查询头像仍走原有头像地址。
- 修改群名片需要群上下文，或显式提供 `group_id`
- NapCat 侧权限不足时，相关接口调用可能失败
