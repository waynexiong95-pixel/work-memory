# 参与试用与开发

请用虚构场景复现。欢迎报告不同客户端接手表现、路径兼容问题和易误解的流程，不要上传真实档案或未脱敏日志。请基于 Beta 标签建分支，PR 说明改动范围、兼容性、测试与回退办法。不要提交生成的工作区。

```text
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 build_beta.py NEW_OUTPUT_FOLDER
```

需 Python 3.9+ 和 Git 2.30+。默认只读、明确写授权、拒绝覆盖、身份隔离和来源可追溯是合并条件。敏感问题见[安全说明](SECURITY.md)。
