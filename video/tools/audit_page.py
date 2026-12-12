#!/usr/bin/env python3
"""Build the one-page audit of everything that leaves the repo.

    /usr/bin/python3 video/tools/audit_page.py        -> out/audit.html

It renders nothing. It collects what is already built — the channel art in
`out/brand/`, the review stills in `out/audit/` and the scored cuts in `out/` —
and puts them next to the copy that goes with them, so a human can check a
change (a colour, a word, a number) without opening a preview page or a video
editor.

The words are not retyped here. They are read out of
`video/docs/upload-sheet-2024.md`, which is the file the uploader actually
pastes from; if the sheet changes and the page disagrees, the page is wrong.

Frozen-run paths, for reference:

    lab/bots/TrendRiderBot/repro/2024-eurusd-h1      episode 01
    lab/bots/TrendPullbackH4/repro/2025-eurusd-h4    episode 02
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "out")
SHEET = os.path.join(ROOT, "video", "docs", "upload-sheet-2024.md")

ASPECTS = [
    ("9x16", "9:16  ·  1080×1920", "card-vertical"),
    ("4x5", "4:5  ·  1080×1350", "card-feed"),
    ("16x9", "16:9  ·  1920×1080", "card-wide"),
]

EPISODES = [
    {
        "key": "trendrider",
        "title": "Episode 01 — TrendRider, EUR/USD H1, 2024",
        "line": "net −€240.38 · −24.04% · 114 trades · PF 0.67",
        "video": "trendrider_2024_9x16_cut_sound.mp4",
        "dirs": {"9x16": "audit/trendrider_9x16",
                 "4x5": "audit/trendrider_4x5",
                 "16x9": "audit/trendrider_16x9"},
    },
    {
        "key": "pullback",
        "title": "Episode 02 — TrendPullbackH4, EUR/USD H4, 2025",
        "line": "net −€393.11 · −3.93% · 75 trades · PF 0.85",
        "video": "pullback_2025_9x16_sound.mp4",
        "dirs": {"9x16": "audit/pullback_9x16",
                 "4x5": "audit/pullback_4x5",
                 "16x9": "audit/pullback_16x9"},
    },
]

# The stills each card needs, in reading order.
FRAMES = [("hook.png", "hook"), ("chart_50.png", "chart"),
          ("results.png", "results"), ("end.png", "end card")]


def sheet_blocks():
    """The five fenced blocks in the upload sheet: about, title, description,
    tags, pinned comment — in that order."""
    text = open(SHEET, encoding="utf-8").read()
    blocks = re.findall(r"```\n(.*?)\n```", text, re.S)
    names = ["about", "title", "description", "tags", "pinned"]
    if len(blocks) < len(names):
        raise SystemExit(
            f"{SHEET}: expected at least {len(names)} fenced blocks, "
            f"found {len(blocks)} — the page would show the wrong copy")
    return dict(zip(names, blocks))


def card(path, label, cls="", alt=""):
    return (f'<figure class="shot {cls}"><img src="{path}" alt="{alt or label}" '
            f'loading="lazy"><figcaption>{label}</figcaption></figure>')


def aspect_column(ep, tag, caption, cls):
    folder = ep["dirs"][tag]
    shots = "".join(
        card(f"{folder}/{name}", f"{tag} · {label}", cls, f"{ep['key']} {label}")
        for name, label in FRAMES
    )
    return f'<div class="col"><h4>{caption}</h4>{shots}</div>'


def copy_field(name, label, value, rows=6):
    return (f'<label class="copy"><span>{label}</span>'
            f'<textarea readonly rows="{rows}" spellcheck="false" '
            f'onfocus="this.select()">{value}</textarea></label>')


def build():
    blocks = sheet_blocks()
    art = [
        card("brand/banners/banner-bot-lockup-2560x1440.png",
             "banner · 2560×1440 upload", "wide"),
        card("brand/banners/banner-bot-lockup-desktop-2560x423.png",
             "what a desktop browser crops to · 2560×423", "wide"),
        card("brand/banners/banner-bot-lockup-mobile-1546x423.png",
             "what a phone shows · 1546×423", "wide"),
    ]
    avatars = [
        card("brand/avatars/bot-800.png", "800 px upload", "avatar big"),
        card("brand/avatars/bot-128.png", "128 px · channel header", "avatar"),
        card("brand/avatars/bot-48.png", "48 px · a comment", "avatar tiny"),
    ]

    episodes = ""
    for ep in EPISODES:
        cols = "".join(aspect_column(ep, tag, caption, cls)
                       for tag, caption, cls in ASPECTS)
        episodes += f"""
    <section class="ep">
      <h3>{ep['title']}</h3>
      <p class="line">{ep['line']}</p>
      <div class="cols">{cols}</div>
      <div class="player">
        <video src="{ep['video']}" controls preload="metadata" playsinline></video>
        <p class="note">9:16 master with the score · <code>{ep['video']}</code></p>
      </div>
    </section>"""

    glance = "".join(
        card(f"{ep['dirs'][tag]}/results.png", f"{ep['key']} · {tag}", "", "results card")
        for ep in EPISODES for tag, _, _ in ASPECTS
    )

    return f"""<!doctype html>
<meta charset="utf-8">
<title>Bot Autopsy — on-screen audit</title>
<style>
  :root {{
    --bg: #0b0f14; --panel: #131922; --text: #e5e7eb; --muted: #94a3b2;
    --dim: #78828f; --orange: #f59e0b; --line: #2d3746;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 0 20px 60px; background: var(--bg); color: var(--text);
    font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  }}
  h1 {{ font-size: 22px; letter-spacing: .01em; margin: 28px 0 4px; }}
  h1 span {{ color: var(--orange); }}
  h2 {{ font-size: 13px; letter-spacing: .14em; text-transform: uppercase;
        color: var(--orange); margin: 40px 0 10px; border-bottom: 1px solid var(--line);
        padding-bottom: 6px; }}
  h3 {{ font-size: 17px; margin: 0 0 2px; }}
  h4 {{ font-size: 11px; letter-spacing: .12em; text-transform: uppercase;
        color: var(--muted); margin: 0 0 8px; font-weight: 600; }}
  p.lead {{ color: var(--muted); margin: 0 0 8px; max-width: 70ch; }}
  p.line {{ color: var(--dim); font-variant-numeric: tabular-nums; margin: 0 0 16px; }}
  p.note {{ color: var(--dim); font-size: 12px; margin: 6px 0 0; }}
  code {{ font: 12px ui-monospace, SFMono-Regular, Menlo, monospace; color: var(--muted); }}
  .cols {{ display: grid; gap: 14px; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); }}
  .col {{ background: var(--panel); border: 1px solid var(--line); border-radius: 10px;
          padding: 12px; }}
  figure {{ margin: 0 0 12px; }}
  figure img {{ width: 100%; display: block; border-radius: 6px;
                border: 1px solid var(--line); background: #000; }}
  figcaption {{ font-size: 11px; color: var(--dim); margin-top: 5px; }}
  figure.wide img {{ max-height: 260px; object-fit: contain; }}
  .avatars {{ display: flex; gap: 26px; align-items: flex-end; flex-wrap: wrap;
              background: var(--panel); border: 1px solid var(--line);
              border-radius: 10px; padding: 18px; }}
  .avatar img {{ width: 190px; }}
  .avatar.big img {{ width: 190px; }}
  .avatar.tiny img {{ width: 48px; }}
  .ep {{ margin-bottom: 46px; }}
  .glance {{ display: grid; gap: 10px; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); }}
  .glance figure {{ margin: 0; }}
  .glance img {{ height: 210px; object-fit: contain; }}
  .player video {{ width: min(340px, 100%); border-radius: 8px; border: 1px solid var(--line);
                   background: #000; display: block; }}
  .copy {{ display: block; margin: 0 0 14px; }}
  .copy span {{ display: block; font-size: 11px; letter-spacing: .12em;
                text-transform: uppercase; color: var(--muted); margin-bottom: 5px; }}
  .copy textarea {{ width: 100%; background: var(--panel); color: var(--text);
                    border: 1px solid var(--line); border-radius: 8px; padding: 10px;
                    font: 13px/1.55 ui-monospace, SFMono-Regular, Menlo, monospace;
                    resize: vertical; }}
  .copy textarea:focus {{ outline: 1px solid var(--orange); }}
</style>

<h1>Bot Autopsy <span>·</span> on-screen audit</h1>
<p class="lead">Everything that leaves the repo, in one page: the art as YouTube
crops it, one still per card per aspect ratio, both scored cuts, and the exact
copy. Numbers are the frozen runs; the words are read from
<code>video/docs/upload-sheet-2024.md</code>.</p>

<h2>Channel art</h2>
<div class="cols">{''.join(art)}</div>
<div class="avatars">{''.join(avatars)}</div>

<h2>At a glance — the results card of every cut</h2>
<p class="lead">One card per episode per aspect. If something is wrong with the
wording or a number, it is wrong here first.</p>
<div class="glance">{glance}</div>

<h2>Cards — both episodes, three aspects</h2>
<p class="lead">Hook, chart at the halfway point, results, end card. The eyebrow
on each card is the replacement for the old "demo" line.</p>
{episodes}

<h2>Copy that ships with episode 01</h2>
{copy_field("title", "title", blocks["title"], 2)}
{copy_field("description", "description", blocks["description"], 12)}
{copy_field("tags", "tags", blocks["tags"], 2)}
{copy_field("pinned", "pinned comment", blocks["pinned"], 14)}
{copy_field("about", "channel about", blocks["about"], 8)}

<h2>Still says "demo", deliberately</h2>
<p class="lead"><code>AGENTS.md</code>, <code>lab/CONTEXT.md</code>, the cTrader
setup guide and the recapture runbooks. Those govern how a bot is allowed to run;
none of them reaches a viewer.</p>
"""


def main():
    html = build()
    path = os.path.join(OUT, "audit.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
    missing = [p for p in re.findall(r'src="([^":]+)"', html)
               if not os.path.exists(os.path.join(OUT, p))]
    for p in missing:
        print(f"missing asset: out/{p}", file=sys.stderr)
    print(path)
    print(f"{len(missing)} missing asset(s)")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
