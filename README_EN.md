# WorkMemory

Pick up a project in a fresh AI session without retelling its history. Keep a short record of working relationships, decisions, evidence and the next step instead of exporting entire chats.

[中文](README.md) · [Skill instructions (Chinese)](skills/work-memory/SKILL.md)

[Download v1.0.0](https://github.com/waynexiong95-pixel/work-memory/releases/download/v1.0.0/work-memory-v1.0.0.zip) · [MIT](LICENSE) · [Example (Chinese)](examples/exhibition.md)

Unzip the archive and use the `work-memory` folder. No Python is required for the Markdown workflow. The skill and templates are in Chinese; ask the assistant to respond in your preferred language.

Start with a single real task. Give a file-capable assistant access to the `skills/work-memory` folder, or place that folder in your project's `.claude/skills/` directory. Verify discovery in your client; otherwise point it to `SKILL.md` explicitly.

Try: “Help me set up a handoff for one project. Show the plan before writing anything.” After a milestone, ask for confirmed changes, deliverables, open questions and the first step next time. Test in a fresh session. Can it identify the people, understand roles, recall feedback, trace decisions, resume the right file and flag dependencies?

Keep personal records outside this repository. Local files may still be sent to a model provider by your client. No scheduled jobs or background sync are included. The optional Python script only checks simple local links; it cannot verify business facts.
