"""Merge the session transcripts (jsonl) into one readable Markdown file: user and assistant text only."""
import json
import sys

out_path, *paths = sys.argv[1:]
seen, rows = set(), []
for p in paths:
    with open(p, encoding="utf-8") as f:
        for line in f:
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("type") not in ("user", "assistant") or o.get("isMeta"):
                continue
            u = o.get("uuid")
            if u in seen:
                continue
            seen.add(u)
            msg = o.get("message") or {}
            content = msg.get("content")
            texts, tools = [], []
            if isinstance(content, str):
                texts.append(content)
            elif isinstance(content, list):
                for c in content:
                    if c.get("type") == "text" and not c.get("text", "").lstrip().startswith("<system-reminder>"):
                        texts.append(c.get("text", ""))
                    elif c.get("type") == "tool_use":
                        inp = c.get("input") or {}
                        hint = inp.get("description") or inp.get("file_path") or inp.get("content", "")[:0] or ""
                        tools.append(f"{c.get('name')}" + (f" – {hint}" if hint else ""))
            text = "\n\n".join(t for t in texts if t.strip())
            if o["type"] == "user" and text.lstrip().startswith(("<system-reminder>", "<command-", "<local-command", "<task-notification>")):
                continue
            if not text.strip() and not tools:
                continue
            rows.append((o.get("timestamp", ""), o["type"], text, tools, o.get("isCompactSummary")))
rows.sort(key=lambda r: r[0])
with open(out_path, "w", encoding="utf-8") as f:
    f.write("# השיחה המלאה – סדר לימוד 2\n\n(טקסט ההודעות בלבד; פעולות הכלים מסוכמות בשורה אחת)\n\n")
    for ts, kind, text, tools, summary in rows:
        who = "סיכום אוטומטי של החלק הקודם" if summary else ("משתמש" if kind == "user" else "Claude")
        f.write(f"---\n\n### {who}  ·  {ts[:16].replace('T', ' ')}\n\n")
        if text.strip():
            f.write(text.strip() + "\n\n")
        if tools:
            f.write("<sub>כלים: " + " · ".join(t.replace("\n", " ")[:120] for t in tools) + "</sub>\n\n")
print(len(rows), "messages")
