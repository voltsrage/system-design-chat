"""Render Mermaid diagrams as HTML for Gradio (Markdown does not execute Mermaid.js)."""

from __future__ import annotations

import base64
import html

from sysdesign_forge.parser import normalize_mermaid_diagram


def render_mermaid_diagram_html(diagram: str) -> str:
    """Return a self-contained HTML snippet that renders ``diagram`` with Mermaid in an iframe.

    Uses a sandboxed iframe + CDN Mermaid so the main Gradio page does not need Mermaid.
    Diagram text is passed via base64 to avoid ``</script>`` and quoting issues.
    """
    text = normalize_mermaid_diagram(diagram or "").strip()
    if not text:
        return '<p class="sf-mermaid-empty" style="color:#666;margin:0">—</p>'

    b64 = base64.b64encode(text.encode("utf-8")).decode("ascii")
    # Single-file HTML: decode diagram, inject into div.mermaid, run mermaid.run().
    inner = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
<style>body{{margin:0;padding:8px;font-family:system-ui,sans-serif;background:#fafafa}} .err{{color:#b00;font-size:12px;white-space:pre-wrap}}</style>
</head><body>
<div id="root"></div>
<script>
(function() {{
  var diagram = atob("{b64}");
  var el = document.createElement("div");
  el.className = "mermaid";
  el.textContent = diagram;
  document.getElementById("root").appendChild(el);
  mermaid.initialize({{ startOnLoad: false, theme: "neutral", securityLevel: "loose" }});
  mermaid.run({{ nodes: [el] }}).catch(function(err) {{
    var p = document.createElement("pre");
    p.className = "err";
    p.textContent = "Mermaid: " + (err && err.message ? err.message : String(err)) + "\\n\\n" + diagram;
    document.body.innerHTML = "";
    document.body.appendChild(p);
  }});
}})();
</script>
</body></html>"""
    # srcdoc must escape & and " for use in double-quoted attribute.
    esc = inner.replace("&", "&amp;").replace('"', "&quot;")
    return (
        f'<iframe title="Architecture diagram" sandbox="allow-scripts allow-same-origin" '
        f'srcdoc="{esc}" '
        'style="width:100%;min-height:280px;border:1px solid #e0e0e0;border-radius:8px;background:#fff">'
        "</iframe>"
    )


def render_mermaid_diagram_fallback_pre(diagram: str) -> str:
    """Plain preformatted diagram for accessibility / copy-paste (optional companion)."""
    text = (diagram or "").strip()
    if not text:
        return ""
    safe = html.escape(text)
    return f'<details style="margin-top:8px"><summary style="cursor:pointer">Source</summary><pre style="overflow:auto;font-size:12px">{safe}</pre></details>'
