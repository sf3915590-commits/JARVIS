# JARVIS Quality Watch

This is an offline gate for JARVIS source changes. A failure returns a nonzero exit code and the output names the area to investigate. It does not edit code, deploy, restart JARVIS, connect to WhatsApp, or call a paid AI provider.

## Run before pushing

Use a Git checkout, Python 3.12, and Node 24. From the root:

```text
python -m pip install --only-binary=:all: Pillow==12.1.1
npm ci --ignore-scripts --no-audit --no-fund --prefix JARVIS_HUD_V2
npm ci --ignore-scripts --no-audit --no-fund --prefix JARVIS_CHAT_WORKSPACE
python -B tools/quality_check.py
```

Run just one area with `python -B tools/quality_check.py python`, `hud`, or `chat`. The Python path checks syntax without importing runtime modules, then runs the offline tests. The web paths compile the production frontends into temporary directories, and the Chat Workspace also checks TypeScript. Existing npm lockfiles determine the installed packages; installer scripts are disabled and Electron itself is not launched.

## Enable continuous checks

Review the patch first. Use a development branch and a pull request; inspect the checks in GitHub before merging. After the workflow is on the default branch and GitHub Actions is enabled, it runs on main changes, on pull requests targeting main, and daily around 03:17 UTC (08:47 IST). The Actions tab records results, with the failing area and a local reproduction command in each job summary. For quick alerts, enable **Actions → Send notifications for failed workflows only** in your GitHub notification settings (GitHub controls delivery and recipients). No alert subscription is configured by this patch. Require successful checks in the repository’s merge rules if available. GitHub can delay or suppress scheduled runs; the daily job is a fallback, not a real-time monitor. No repository settings or notifications are changed by this patch itself.

Keep a separate human-attended Windows checklist for real focus/click/typing, microphone, and the WhatsApp bridge: three dummy calls in a row, two-way audio, no stuck/delayed turns, and correct summary. A green offline gate does not prove any of those, production uptime, or that all bugs are absent. Website uptime belongs in a separate monitor against known deployed URLs. Do not put credentials or customer data in any test or workflow.
