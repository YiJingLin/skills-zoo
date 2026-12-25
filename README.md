# skills-zoo

A collection of Claude skills I build, plus links to skills that live in their
own repositories.

## Skills in this repo

| Skill | What it does | Status |
| --- | --- | --- |
| [project-manager](skills/project-manager/SKILL.md) | Turns a session into a project's manager: loads its context, turns on Remote Control so you can reach it from your phone, hands subtasks to subagents and keeps a searchable task log | Experimental |

## Skills in other repos

Each has a folder here with a README that links to its own repository.

| Skill | What it does |
| --- | --- |
| [leetcode-coach](skills/leetcode-coach/README.md) | Explains LeetCode problems with diagrams, or coaches you step by step |

## Install

With the [skills](https://github.com/vercel-labs/skills) CLI:

```bash
npx skills add YiJingLin/skills-zoo --skill project-manager
```

Or by hand, for Claude Code:

```bash
git clone https://github.com/YiJingLin/skills-zoo.git
cp -R skills-zoo/skills/project-manager ~/.claude/skills/
```

Start a new session afterwards.

## Using project-manager

- `/project-manager` in a project's session makes that session the manager.
- `/project-manager <project folder>` starts one for another project.

It is written for the Claude desktop app on macOS. It is experimental: phone
use, subagent work and the task log have not been fully tried on a real project.

The task log is kept in `.task-log/` in your project. Git ignores it through
`.git/info/exclude`, so it stays on your computer and has no remote backup.

## License

[MIT](LICENSE). Linked skills have their own licenses.
