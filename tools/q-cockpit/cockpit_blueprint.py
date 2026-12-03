"""Architecture blueprint HTML fallback renderer for q-cockpit."""

from __future__ import annotations

import html


def render_blueprint_page(project_root_name: str) -> str:
    project_name = html.escape(project_root_name)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>q-cockpit · Blueprint de Arquitectura</title>
  <style>
body {{
  background-color: #0d1117;
  color: #c9d1d9;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  margin: 0;
  padding: 28px;
}}
.blueprint-card {{
  background-color: #161b22;
  border: 1px solid #30363d;
  border-radius: 10px;
  padding: 24px;
  max-width: 820px;
  margin: 0 auto;
}}
.blueprint-header {{
  display: flex;
  align-items: center;
  gap: 12px;
  border-bottom: 1px solid #30363d;
  padding-bottom: 16px;
  margin-bottom: 20px;
}}
.header-text h2 {{
  margin: 0 0 4px 0;
  font-size: 18px;
  color: #f0f6fc;
}}
.header-text p {{
  margin: 0;
  font-size: 12px;
  color: #8b949e;
}}
.grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 14px;
  margin: 20px 0;
}}
.box {{
  background-color: #21262d;
  border: 1px solid #30363d;
  border-radius: 8px;
  padding: 14px;
}}
.box-title {{
  font-size: 13px;
  font-weight: 600;
  color: #58a6ff;
  margin-bottom: 6px;
  display: flex;
  align-items: center;
  gap: 6px;
}}
.box-desc {{
  font-size: 12px;
  color: #8b949e;
  line-height: 1.4;
}}
.hint-container {{
  background-color: rgba(56, 189, 248, 0.08);
  border-left: 3px solid #38bdf8;
  border-radius: 0 6px 6px 0;
  padding: 14px 18px;
  font-size: 13px;
  color: #a5d6ff;
  line-height: 1.5;
  margin-top: 20px;
}}
code {{
  font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
  color: #79c0ff;
  background-color: rgba(110, 118, 129, 0.4);
  padding: 2px 5px;
  border-radius: 4px;
  font-size: 12px;
}}
  </style>
</head>
<body>
  <div class="blueprint-card">
<div class="blueprint-header">
  <div style="font-size: 28px;">🏛️</div>
  <div class="header-text">
    <h2>Vista Arquitectónica & Blueprint</h2>
    <p>Espacio de trabajo: <strong>{project_name}</strong></p>
  </div>
</div>

<p style="font-size: 13px; color: #c9d1d9; line-height: 1.5; margin-bottom: 16px;">
  No se ha generado aún un prototipo visual interactivo (<code>visual.html</code>) ni se detectaron diagramas Mermaid embebidos en la documentación (<code>README.md</code>, <code>odd/tasks/*.md</code>, <code>docs/**/*.md</code>).
</p>

<div class="grid">
  <div class="box">
    <div class="box-title"><span>📜</span> Gobernanza & Specs</div>
    <div class="box-desc">Auditoría atómica, constitución del proyecto y especificaciones técnicas.</div>
  </div>
  <div class="box">
    <div class="box-title"><span>⚡</span> Flujo ODD & Slices</div>
    <div class="box-desc">Bitácoras en <code>odd/tasks/</code> con límites controlados de ~400 LOC.</div>
  </div>
  <div class="box">
    <div class="box-title"><span>🛡️</span> Quality Gates & TDD</div>
    <div class="box-desc">Verificación Reproduction-First en terminal antes de deploy.</div>
  </div>
</div>

<div class="hint-container">
  <strong>💡 Cómo visualizar diagramas automáticamente:</strong><br>
  Agrega bloques <code>```mermaid</code> a cualquier archivo Markdown de tu proyecto (como <code>README.md</code> o bitácoras en <code>odd/tasks/</code>), o genera un prototipo <code>visual.html</code> durante la sesión de elicitación. El Cockpit lo detectará y renderizará en tiempo real.
</div>
  </div>
</body>
</html>"""
