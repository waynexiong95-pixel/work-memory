# 记忆历史｜自愿启用，本地手动保存

需要 Python 3.9+、Git 2.30+。普通阅读、演练不用安装。请先确认数据留存政策，只选可信、本机独享、非同步且不在任何项目内的新目录。不要让其他进程同时写源文件或历史库。以下示例从技能目录运行，`../demo` 是源工作区，`../history-demo` 是独立历史库，按实际路径替换。

```text
python scripts/history.py ../demo ../history-demo init 工作区导航.md AGENTS.md
python scripts/history.py ../demo ../history-demo init 工作区导航.md AGENTS.md --apply
python scripts/history.py ../demo ../history-demo save
python scripts/history.py ../demo ../history-demo log
python scripts/history.py ../demo ../history-demo diff 工作区导航.md COMMIT_ID
python scripts/history.py ../demo ../history-demo restore 工作区导航.md COMMIT_ID
python scripts/history.py ../demo ../history-demo restore 工作区导航.md COMMIT_ID --confirm PREVIEW_TOKEN
```

1. 先预览明确列出的相对路径，经用户确认文件和历史位置后才 `--apply`。限 1–100 个简单 UTF-8 Markdown 相对路径（子目录用 `/`，可用文字、数字、空格、短横、下划线），单文件 ≤2 MB。不要选含凭据、私人策略、未经授权的个人资料。原始文件不会被 Git 接管。文件名按哈希存为树键，存储目录中的 scope.json 映射路径，不是加密。
2. `save` 主动快照，没变化不提交。`log` 只给最近 15 条提交摘要；时间是保存时间，不是业务时间。仅有真实需要时看单文件 `diff`，不要把完整输出发给外部模型。
3. 用 `log` 的 ID 替换 COMMIT_ID。恢复必须先展示差异，用户单独确认后再用预览码执行。预览码用于检查版本，不代替授权。先快照全部未保存变化，再原子替换一份文件并记录结果；不保证保留自定义权限、备用数据流等元数据，勿用于特殊文件。若写后提交失败，停止并核对当前文件及 before-restore 历史，不盲目重试。仅适用受信、单写入的本机目录；锁只协调使用同一历史库的本工具。异常退出后须确认无任务正在运行才能人工处理 busy 锁。
4. 未保存的修改不受保护，文件缺失时先核对移动情况，不自动删除或重建。源目录改名、清单变更需人工复核，推荐保留旧库另建基线。停止调用即可停用，已有明文历史仍保留，删原件不会清除历史。需遗忘时另行核实历史库和备份处置范围。没有远端、后台服务、定时保存或独立灾备。
