# audectra-change

A Claude Code plugin that takes one engineering change from a sentence to a
reviewed branch in one session: shape, plan, build, close.

## Install

```text
/plugin marketplace add Audectra/agent-plugins
/plugin install audectra-change@audectra
```

It needs Python 3.10 or later and Git on the machine. Start a change with
`/audectra-change:open`.
