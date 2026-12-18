# Public research dashboard

`template.html` is the static template. `python scripts/build_dashboard.py`
reads repository memory and writes:

- `dashboard/index.html` - self-contained page (inline CSS/JS, embedded data)
- `dashboard/data.json` - the same data as JSON

`dashboard.yml` uploads this folder as a GitHub Pages artifact and deploys it.
One-time repository setting: **Settings -> Pages -> Build and deployment ->
Source: GitHub Actions**.

Data sources: `memory/research_state.json`, `memory/task_queue.json`,
`memory/verified_results.json`, `memory/failed_approaches.json`,
`memory/resource_usage.json`, `memory/checkpoint.json`, `memory/next_prompt.md`,
`hypotheses/registry.json`, `reports/cycle-*.md`, `theories/*.md` and
`models/registry.json`.

Safety: data is embedded as JSON with `<`, `>` and `&` escaped, and the page
escapes every value before inserting it into HTML. No external scripts, fonts,
cookies or analytics are used.
