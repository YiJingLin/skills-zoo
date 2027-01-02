# skills-zoo

A collection of Claude skills I build, plus links to skills that live in their
own repositories.

## Skills in this repo

| Skill | What it does | Status |
| --- | --- | --- |
| [project-manager](skills/project-manager/SKILL.md) | Turns a session into a project's manager: loads its context, turns on Remote Control so you can reach it from your phone, hands subtasks to subagents and keeps a searchable task log | Experimental |
| [secretary](skills/secretary/SKILL.md) | Turns a session into your secretary across all projects: records what every Claude Code session on the computer does without using tokens, reports when you ask, and keeps one prioritized list of what needs your decision | Experimental |

## Skills in other repos

Each has a folder here with a README that links to its own repository.

| Skill | What it does |
| --- | --- |
| [leetcode-coach](skills/leetcode-coach/README.md) | Explains LeetCode problems with diagrams, or coaches you step by step |

## Install

With the [skills](https://github.com/vercel-labs/skills) CLI:

```bash
npx skills add YiJingLin/skills-zoo --skill project-manager
npx skills add YiJingLin/skills-zoo --skill secretary
```

Or by hand, for Claude Code:

```bash
git clone https://github.com/YiJingLin/skills-zoo.git
cp -R skills-zoo/skills/project-manager skills-zoo/skills/secretary ~/.claude/skills/
```

Start a new session afterwards.

## Using project-manager

- `/project-manager` in a project's session makes that session the manager.
- `/project-manager <project folder>` starts one for another project.

It is written for the Claude desktop app on macOS. It is experimental: phone
use, subagent work and the task log have not been fully tried on a real project.

The task log is kept in `.task-log/` in your project. Git ignores it through
`.git/info/exclude`, so it stays on your computer and has no remote backup.

## Using secretary

- `/secretary` in a new session makes that session the secretary. Run only one.
- Ask it what is going on when you want a report. It does not message you when a
  session finishes.
- Reply with the item numbers, such as "1 is fine" or "2 then 3", and it passes
  your decision to the right session.

It is written for the Claude desktop app on macOS and needs `python3`. It is
experimental: the watcher script has been tested with simulated sessions, but
the whole skill has not been fully tried yet. It sees only sessions on this
computer, by reading status files that are internal to Claude Code and may
change. Its list of decisions is kept in `~/.secretary/`, outside any repository.

## License

[MIT](LICENSE). Linked skills have their own licenses.
