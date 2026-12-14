# WorkMemory · 长期工作记忆

让新会话从上次停下的地方继续。记录人、关系、决定和依据，而不是把全部聊天交给下一个模型。

[English](README_EN.md) · [使用说明](skills/work-memory/README.md) · [开工卡](skills/work-memory/references/start.md) · [复盘卡](skills/work-memory/references/review.md)

## 首次使用，推荐 Beta 1 · v1.1.0-beta.1（公开试用）

[普通用户下载 Starter](https://github.com/waynexiong95-pixel/work-memory/releases/download/v1.1.0-beta.1/work-memory-starter-v1.1.0-beta.1.zip) · [只下载 Skill](https://github.com/waynexiong95-pixel/work-memory/releases/download/v1.1.0-beta.1/work-memory-skill-v1.1.0-beta.1.zip)

解压 Starter，单独打开 `01_演示工作区`，新开会话问下方那句话。若入口没有自动加载，手动指定工作区导航。无需 Python 或 Git。轻量版用一张项目卡，标准版拆成六册；旧目录仅支持无冲突挂接。先用虚构资料，勿在唯一业务副本上试验。

[创建与检查](skills/work-memory/references/workspace.md) · [可选本地 Git 快照](skills/work-memory/references/history.md) · [贡献](CONTRIBUTING.md) · [隐私](SECURITY.md) · [规划](ROADMAP.md)

只复制技能目录也能创建工作区。历史保护默认关闭，明确选定核心 Markdown 后手动保存；恢复须先预览。日常不加载 Git 历史。Python 3.9+ 用于自动建区，Git 2.30+ 仅用于版本保护。Beta 基于 Windows 本地测试，其他平台和客户端仍需验证。

## 一句话，试试能不能接上

> “接着上次那份手册，跟小林说两句。”

如果档案里最后一条反馈是“封面日期待场馆确认”，合格的助手应该找到那条反馈和对应版本，帮你起草一条平级沟通消息，而不是声称日期已改、文件已送印。

## 从一件真实工作开始

使用 Starter 时，把一份空白工作区复制到私有位置；技能目录在 `04_Agent技能/work-memory`。使用独立 Skill 包时，解压即可取得 `work-memory`。

把 [work-memory](skills/work-memory/) 目录交给有权读本地资料的助手，或将其复制到项目的 `.claude/skills/` 下。检查客户端是否已识别；不能自动加载就手动指定 [SKILL.md](skills/work-memory/SKILL.md)。

> 按这个 Skill 帮我接一个真实项目。先了解我最不想反复解释什么，给出最小方案，不搬文件。

日常直接提出需求。重要工作结束时说“留四行接手点，先给我看”。定期说“按初心复盘，指出最影响工作的三处偏差，不改文件”。

## 怎么判断它有没有用？

新开会话，不给旧聊天：能否认出相关人员、理解协作边界、记得最后反馈、追溯当时选择、接续正确版本、预见受影响的材料？以真实任务检验，没测过就不算通过。

## 记忆可以长期积累，每次工作只加载必要的信息

本地工具负责定位，AI 负责理解和判断。问手册能否送印，先看最后反馈和相关决定，不必读整个项目或 Git 历史。[按任务选择读取范围](docs/guide.md)。

## 隐私边界

工具可按授权新建工作区、保存快照和恢复指定文档。将真实档案留在另一个私有工作区，切勿提交个人记录、凭据、原始对话和审计结果。模型是否联网取决于实际客户端；本地文件不等于离线处理。此技能不提供后台监听或云同步。

## 参考与历史版本

[客户端接入与六层验收](docs/guide.md) · [空白模板](templates/start.md) · [虚构示例](examples/exhibition.md) · [更新记录](CHANGELOG.md) · [MIT](LICENSE)

[v1.0.0 初版](https://github.com/waynexiong95-pixel/work-memory/releases/tag/v1.0.0) 保留供旧用户兼容、对照和回退。首次体验无需先安装旧版。
