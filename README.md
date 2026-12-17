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

### 指定平台实例与未来任务

四个工具都接受可选参数 `platform_id`，填写 AstrBot 中配置的平台实例 ID。省略时使用当前会话所属的实例。普通用户只能操作当前实例，管理员可以指定其他实例。找不到指定实例时，插件会停止操作。

例如，管理员可以让 Bot “每天早上 8 点把实例 qq_work 的昵称改成值班中”。对应的工具调用为 `set_profile(platform_id="qq_work", nickname="值班中")`。

未来任务只要保留了有效的平台实例和会话，即使私聊目标为 `None`，插件也能从该实例获取 QQ 客户端。任务完全缺少目标会话时，AstrBot 无法唤醒工具。跨实例权限以任务执行时的管理员身份为准。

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
  - 参数：`card`、`group_id`（默认使用当前群，跨实例或没有群聊上下文时必须填写群号）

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
- NapCat 侧权限不足时，相关接口调用可能失败
