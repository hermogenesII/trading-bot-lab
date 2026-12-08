# Strategy dashboard

This static page reads `../index.md` and `../strategies.md` directly. Those
Markdown files remain the source of truth; the dashboard has no copied result
dataset, backend, build step, or external dependency.

## Open it locally

From the repository root, run:

```sh
python3 -m http.server 8000
```

Then open <http://localhost:8000/lab/research/dashboard/>. Leave the server
running while you use the page. Opening `index.html` directly with a `file://`
URL will block its Markdown data requests in the browser.

## Host on GitHub Pages later

The dashboard uses relative paths and can be served from the repository's
`main` branch root. Once GitHub Pages is enabled with **Deploy from a branch**
and branch `main` / folder `/ (root)`, the dashboard path will be:

<https://hermogenesii.github.io/trading-bot-lab/lab/research/dashboard/>

GitHub Pages has not been enabled or published as part of this change. The
site will reflect the Markdown and bot source files included in the published
branch; frozen repro folders are local unless separately tracked by the repo.
