#!/usr/bin/env python3
"""
Canvas Docs Generator - SUPNUM AI COMMAND
==========================================

Generates beautiful, professional documentation and reports from structured data.
Supports multiple output formats: HTML, PDF, Markdown, Notion, Confluence.

Features:
- Jinja2 templating with custom filters
- Mermaid diagram support
- Automatic table of contents
- Syntax highlighting
- Responsive HTML with print CSS for PDF
- Chart.js integration for metrics
- Dark/light theme support

Usage:
    python canvas-docs-generator.py --template sprint-report --data sprint-data.json --output report.html
    python canvas-docs-generator.py --template acceptance-report --data acceptance.json --output report.pdf
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
except ImportError:
    print("Jinja2 not installed. Run: pip install jinja2")
    sys.exit(1)

try:
    import markdown
except ImportError:
    markdown = None

try:
    from weasyprint import HTML, CSS
except ImportError:
    HTML = None
    CSS = None

# =============================================================================
# Data Models
# =============================================================================

@dataclass
class ReportMetadata:
    title: str
    subtitle: str = ""
    version: str = "1.0"
    date: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    author: str = "SUPNUM AI COMMAND"
    classification: str = "INTERNAL"
    logo_path: Optional[str] = None

@dataclass
class Section:
    id: str
    title: str
    content: str = ""
    level: int = 1
    children: List['Section'] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Metric:
    name: str
    value: Any
    unit: str = ""
    trend: Optional[str] = None  # up, down, stable
    target: Optional[Any] = None
    status: str = "info"  # success, warning, error, info

@dataclass
class Table:
    headers: List[str]
    rows: List[List[Any]]
    caption: str = ""
    sortable: bool = True

# =============================================================================
# Template Engine
# =============================================================================

class CanvasGenerator:
    def __init__(self, template_dir: Optional[Path] = None):
        self.template_dir = template_dir or Path(__file__).parent / "templates"
        self.template_dir.mkdir(parents=True, exist_ok=True)
        self._ensure_default_templates()

        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(['html', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self._register_filters()

    def _ensure_default_templates(self):
        """Create default templates if they don't exist."""
        templates = {
            "base.html": self._get_base_template(),
            "sprint-report.html": self._get_sprint_report_template(),
            "acceptance-report.html": self._get_acceptance_report_template(),
            "architecture-doc.html": self._get_architecture_doc_template(),
            "security-report.html": self._get_security_report_template(),
            "competition-playbook.html": self._get_competition_playbook_template(),
        }

        for name, content in templates.items():
            path = self.template_dir / name
            if not path.exists():
                path.write_text(content)

    def _register_filters(self):
        """Register custom Jinja2 filters."""
        self.env.filters['markdown'] = self._markdown_filter
        self.env.filters['mermaid'] = self._mermaid_filter
        self.env.filters['json_pretty'] = lambda v: json.dumps(v, indent=2)
        self.env.filters['datetime'] = lambda v: datetime.fromisoformat(v).strftime("%Y-%m-%d %H:%M") if isinstance(v, str) else v
        self.env.filters['status_badge'] = self._status_badge
        self.env.filters['trend_icon'] = self._trend_icon

    def _markdown_filter(self, text: str) -> str:
        if markdown:
            return markdown.markdown(text, extensions=['tables', 'fenced_code', 'toc'])
        return text.replace('\n', '<br>')

    def _mermaid_filter(self, code: str) -> str:
        return f'<div class="mermaid">{code}</div>'

    def _status_badge(self, status: str) -> str:
        colors = {
            'success': 'bg-green-100 text-green-800',
            'warning': 'bg-yellow-100 text-yellow-800',
            'error': 'bg-red-100 text-red-800',
            'info': 'bg-blue-100 text-blue-800',
            'pending': 'bg-gray-100 text-gray-800',
        }
        cls = colors.get(status, colors['info'])
        return f'<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {cls}">{status.capitalize()}</span>'

    def _trend_icon(self, trend: Optional[str]) -> str:
        icons = {
            'up': '📈',
            'down': '📉',
            'stable': '➡️',
        }
        return icons.get(trend, '')

    def render(self, template_name: str, context: Dict[str, Any]) -> str:
        """Render a template with the given context."""
        template = self.env.get_template(template_name)
        return template.render(**context)

    def generate_html(self, template_name: str, context: Dict[str, Any], output_path: Path):
        """Generate HTML output."""
        html = self.render(template_name, context)
        output_path.write_text(html, encoding='utf-8')
        print(f"Generated HTML: {output_path}")

    def generate_pdf(self, template_name: str, context: Dict[str, Any], output_path: Path):
        """Generate PDF output using WeasyPrint."""
        if HTML is None:
            raise RuntimeError("WeasyPrint not installed. Run: pip install weasyprint")

        html = self.render(template_name, context)
        # Add print-specific CSS
        print_css = CSS(string=self._get_print_css())
        HTML(string=html).write_pdf(str(output_path), stylesheets=[print_css])
        print(f"Generated PDF: {output_path}")

    def generate_markdown(self, context: Dict[str, Any], output_path: Path):
        """Generate Markdown output."""
        md = self._render_markdown(context)
        output_path.write_text(md, encoding='utf-8')
        print(f"Generated Markdown: {output_path}")

    def _render_markdown(self, context: Dict[str, Any]) -> str:
        """Render context as Markdown."""
        lines = []

        # Title
        lines.append(f"# {context.get('metadata', {}).get('title', 'Report')}")
        if context.get('metadata', {}).get('subtitle'):
            lines.append(f"## {context['metadata']['subtitle']}")

        lines.append(f"\n*Version: {context.get('metadata', {}).get('version', '1.0')}*  ")
        lines.append(f"*Date: {context.get('metadata', {}).get('date', '')}*  ")
        lines.append(f"*Author: {context.get('metadata', {}).get('author', '')}*  ")
        lines.append(f"*Classification: {context.get('metadata', {}).get('classification', 'INTERNAL')}*\n")

        # Table of contents
        lines.append("## Table of Contents\n")
        toc = self._extract_toc(context)
        for item in toc:
            lines.append(f"- [{item['title']}](#{item['id']})")

        # Sections
        for section in context.get('sections', []):
            lines.append(self._render_section_md(section))

        # Metrics
        if context.get('metrics'):
            lines.append("\n## Metrics\n")
            lines.append("| Metric | Value | Unit | Trend | Target | Status |")
            lines.append("|--------|-------|------|-------|--------|--------|")
            for metric in context['metrics']:
                trend = metric.get('trend', '')
                target = metric.get('target', '')
                lines.append(f"| {metric['name']} | {metric['value']} | {metric.get('unit', '')} | {trend} | {target} | {metric['status']} |")

        # Tables
        for table in context.get('tables', []):
            lines.append(f"\n### {table.get('caption', 'Table')}\n")
            lines.append("| " + " | ".join(table['headers']) + " |")
            lines.append("| " + " | ".join(["---"] * len(table['headers'])) + " |")
            for row in table['rows']:
                lines.append("| " + " | ".join(str(c) for c in row) + " |")

        return "\n".join(lines)

    def _extract_toc(self, context: Dict[str, Any]) -> List[Dict[str, str]]:
        toc = []
        for section in context.get('sections', []):
            toc.append({'id': section['id'], 'title': section['title']})
            for child in section.get('children', []):
                toc.append({'id': child['id'], 'title': f"  {child['title']}"})
        return toc

    def _render_section_md(self, section: Dict[str, Any], level: int = 2) -> str:
        prefix = '#' * level
        lines = [f"\n{prefix} {section['title']}\n"]
        if section.get('content'):
            lines.append(section['content'])
        for child in section.get('children', []):
            lines.append(self._render_section_md(child, level + 1))
        return "\n".join(lines)

    def _get_print_css(self) -> str:
        return """
        @page {
            margin: 2cm;
            @top-center { content: string(title); }
            @bottom-center { content: "Page " counter(page); }
        }
        body { font-size: 11pt; line-height: 1.5; }
        h1, h2, h3, h4 { page-break-after: avoid; }
        table { page-break-inside: avoid; }
        .no-print { display: none !important; }
        .mermaid { page-break-inside: avoid; }
        pre, code { font-size: 9pt; }
        a { color: inherit; text-decoration: none; }
        """

    # =========================================================================
    # Default Templates
    # =========================================================================

    def _get_base_template(self) -> str:
        return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ metadata.title }} - {{ metadata.subtitle }}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <script>
        mermaid.initialize({ startOnLoad: true, theme: 'default', securityLevel: 'loose' });
        tailwind.config = {
            theme: {
                extend: {
                    fontFamily: {
                        sans: ['Inter', 'system-ui', 'sans-serif'],
                        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
                    },
                }
            }
        }
    </script>
    <style>
        :root {
            --color-primary: #0ea5e9;
            --color-primary-dark: #0284c7;
            --color-bg: #f8fafc;
            --color-surface: #ffffff;
            --color-text: #0f172a;
            --color-text-muted: #64748b;
            --color-border: #e2e8f0;
        }
        @media (prefers-color-scheme: dark) {
            :root {
                --color-bg: #0f172a;
                --color-surface: #1e293b;
                --color-text: #f1f5f9;
                --color-text-muted: #94a3b8;
                --color-border: #334155;
            }
        }
        * { box-sizing: border-box; }
        body {
            font-family: 'Inter', system-ui, sans-serif;
            background-color: var(--color-bg);
            color: var(--color-text);
            line-height: 1.6;
            margin: 0;
            padding: 0;
        }
        .container { max-width: 960px; margin: 0 auto; padding: 2rem 1.5rem; }
        header { border-bottom: 1px solid var(--color-border); padding-bottom: 2rem; margin-bottom: 3rem; }
        h1 { font-size: 2.5rem; font-weight: 700; line-height: 1.2; margin-bottom: 0.5rem; }
        h2 { font-size: 1.75rem; font-weight: 600; line-height: 1.3; margin-top: 3rem; margin-bottom: 1rem; padding-top: 1rem; border-top: 1px solid var(--color-border); }
        h3 { font-size: 1.25rem; font-weight: 600; margin-top: 2rem; margin-bottom: 0.75rem; }
        h4 { font-size: 1rem; font-weight: 600; margin-top: 1.5rem; margin-bottom: 0.5rem; }
        p { margin-bottom: 1rem; }
        a { color: var(--color-primary); text-decoration: none; }
        a:hover { text-decoration: underline; }
        code { font-family: 'JetBrains Mono', monospace; background: var(--color-bg); padding: 0.125rem 0.375rem; border-radius: 0.25rem; font-size: 0.9em; }
        pre { background: #1e1e1e; color: #d4d4d4; padding: 1rem; border-radius: 0.5rem; overflow-x: auto; margin: 1rem 0; }
        pre code { background: none; padding: 0; font-size: 0.875rem; }
        table { width: 100%; border-collapse: collapse; margin: 1.5rem 0; font-size: 0.9rem; }
        th, td { padding: 0.75rem 1rem; text-align: left; border-bottom: 1px solid var(--color-border); }
        th { font-weight: 600; background: var(--color-bg); }
        tr:hover td { background: var(--color-bg); }
        .toc { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 0.5rem; padding: 1.5rem; margin-bottom: 2rem; }
        .toc ul { list-style: none; padding-left: 0; }
        .toc li { padding: 0.25rem 0; }
        .toc a { color: var(--color-text); text-decoration: none; }
        .toc a:hover { color: var(--color-primary); }
        .metric-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin: 2rem 0; }
        .metric-card { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 0.5rem; padding: 1.5rem; }
        .metric-value { font-size: 2rem; font-weight: 700; color: var(--color-primary); }
        .metric-label { font-size: 0.875rem; color: var(--color-text-muted); margin-top: 0.25rem; }
        .metric-trend { display: inline-flex; align-items: center; gap: 0.25rem; margin-top: 0.5rem; font-size: 0.875rem; }
        .metric-trend.up { color: #22c55e; }
        .metric-trend.down { color: #ef4444; }
        .badge { display: inline-flex; align-items: center; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 500; }
        .badge-success { background: #dcfce7; color: #166534; }
        .badge-warning { background: #fef3c7; color: #92400e; }
        .badge-error { background: #fee2e2; color: #991b1b; }
        .badge-info { background: #dbeafe; color: #1e40af; }
        .mermaid { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 0.5rem; padding: 1rem; margin: 1rem 0; }
        .no-print { display: block; }
        @media print {
            .no-print { display: none !important; }
            body { background: white; }
            .container { max-width: 100%; padding: 0; }
            header { border-bottom: 2px solid #000; }
            h2 { border-top: 1px solid #000; }
            .toc { border: 1px solid #000; }
            .metric-card { border: 1px solid #000; break-inside: avoid; }
        }
    </style>
</head>
<body>
    <div class="container">
        <header class="no-print">
            <nav class="flex justify-between items-center mb-8">
                <div>
                    <h1 class="text-3xl font-bold">{{ metadata.title }}</h1>
                    {% if metadata.subtitle %}
                    <p class="text-lg text-slate-500 mt-1">{{ metadata.subtitle }}</p>
                    {% endif %}
                </div>
                <div class="flex items-center gap-4 text-sm text-slate-500">
                    <span>v{{ metadata.version }}</span>
                    <span>{{ metadata.date }}</span>
                    <span class="badge badge-{{ metadata.classification.lower() }}">{{ metadata.classification }}</span>
                </div>
            </nav>
        </header>

        <main>
            {% block content %}{% endblock %}
        </main>

        <footer class="no-print mt-12 pt-8 border-t border-slate-200 dark:border-slate-700 text-sm text-slate-500">
            <p>Generated by SUPNUM AI COMMAND Canvas Docs Generator</p>
            <p>{{ metadata.author }} | {{ metadata.classification }}</p>
        </footer>
    </div>
    <script>
        // Auto-generate TOC
        document.addEventListener('DOMContentLoaded', function() {
            const toc = document.getElementById('toc');
            if (toc) {
                const headings = document.querySelectorAll('main h2, main h3');
                headings.forEach(h => {
                    const id = h.id || h.textContent.toLowerCase().replace(/[^a-z0-9]+/g, '-');
                    h.id = id;
                    const link = document.createElement('a');
                    link.href = '#' + id;
                    link.textContent = h.textContent;
                    link.className = 'block py-1 text-slate-600 hover:text-primary dark:text-slate-400 dark:hover:text-primary';
                    if (h.tagName === 'H3') link.style.paddingLeft = '1rem';
                    toc.appendChild(link);
                });
            }
        });
    </script>
</body>
</html>'''

    def _get_sprint_report_template(self) -> str:
        return '''{% extends "base.html" %}
{% block content %}
<div class="toc no-print" id="toc">
    <h3 class="font-semibold mb-3">Table of Contents</h3>
    <div id="toc-links"></div>
</div>

<section class="mb-12">
    <h2>Sprint Overview</h2>
    <div class="metric-grid">
        {% for metric in metrics %}
        <div class="metric-card">
            <div class="metric-value">{{ metric.value }}</div>
            <div class="metric-label">{{ metric.name }}{% if metric.unit %} ({{ metric.unit }}){% endif %}</div>
            {% if metric.trend %}
            <div class="metric-trend {{ metric.trend }}">{{ metric.trend|trend_icon }} {{ metric.trend }}</div>
            {% endif %}
            {% if metric.target is not none %}
            <div class="text-sm text-slate-500 mt-1">Target: {{ metric.target }}</div>
            {% endif %}
            <span class="badge badge-{{ metric.status }} mt-2 inline-block">{{ metric.status }}</span>
        </div>
        {% endfor %}
    </div>
</section>

{% for section in sections %}
<section id="{{ section.id }}" class="mb-12">
    <h2>{{ section.title }}</h2>
    {{ section.content|markdown }}
    {% for child in section.children %}
    <h3 id="{{ child.id }}">{{ child.title }}</h3>
    {{ child.content|markdown }}
    {% endfor %}
</section>
{% endfor %}

{% if tables %}
<section class="mb-12">
    <h2>Data Tables</h2>
    {% for table in tables %}
    <div class="overflow-x-auto">
        <table>
            <caption class="text-left font-medium mb-2">{{ table.caption }}</caption>
            <thead>
                <tr>{% for header in table.headers %}<th>{{ header }}</th>{% endfor %}</tr>
            </thead>
            <tbody>
                {% for row in table.rows %}
                <tr>{% for cell in row %}<td>{{ cell }}</td>{% endfor %}</tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% endfor %}
</section>
{% endif %}

{% if diagrams %}
<section class="mb-12">
    <h2>Architecture & Flow Diagrams</h2>
    {% for diagram in diagrams %}
    <div class="mermaid">{{ diagram.code }}</div>
    {% endfor %}
</section>
{% endif %}
{% endblock %}'''

    def _get_acceptance_report_template(self) -> str:
        return '''{% extends "base.html" %}
{% block content %}
<div class="toc no-print" id="toc">
    <h3 class="font-semibold mb-3">Table of Contents</h3>
    <div id="toc-links"></div>
</div>

<section class="mb-12">
    <h2>Acceptance Summary</h2>
    <div class="metric-grid">
        <div class="metric-card">
            <div class="metric-value">{{ summary.total }}</div>
            <div class="metric-label">Total Criteria</div>
        </div>
        <div class="metric-card">
            <div class="metric-value text-green-600">{{ summary.passed }}</div>
            <div class="metric-label">Passed</div>
        </div>
        <div class="metric-card">
            <div class="metric-value text-red-600">{{ summary.failed }}</div>
            <div class="metric-label">Failed</div>
        </div>
        <div class="metric-card">
            <div class="metric-value text-yellow-600">{{ summary.pending }}</div>
            <div class="metric-label">Pending</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">{{ summary.coverage }}%</div>
            <div class="metric-label">Coverage</div>
        </div>
    </div>
</section>

<section class="mb-12">
    <h2>Criteria Details</h2>
    <div class="overflow-x-auto">
        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Criterion</th>
                    <th>Category</th>
                    <th>Status</th>
                    <th>Evidence</th>
                    <th>Notes</th>
                </tr>
            </thead>
            <tbody>
                {% for criterion in criteria %}
                <tr>
                    <td>{{ criterion.id }}</td>
                    <td>{{ criterion.description }}</td>
                    <td>{{ criterion.category }}</td>
                    <td><span class="badge badge-{{ criterion.status }}">{{ criterion.status }}</span></td>
                    <td>{{ criterion.evidence }}</td>
                    <td>{{ criterion.notes }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</section>

{% if failed_details %}
<section class="mb-12">
    <h2>Failed Criteria Analysis</h2>
    {% for item in failed_details %}
    <div class="bg-red-50 border border-red-200 rounded-lg p-4 mb-4">
        <h3 class="font-semibold text-red-800">{{ item.id }}: {{ item.description }}</h3>
        <p class="text-red-700 mt-1">{{ item.failure_reason }}</p>
        {% if item.remediation %}
        <p class="mt-2 text-sm"><strong>Remediation:</strong> {{ item.remediation }}</p>
        {% endif %}
    </div>
    {% endfor %}
</section>
{% endif %}

{% for section in sections %}
<section id="{{ section.id }}" class="mb-12">
    <h2>{{ section.title }}</h2>
    {{ section.content|markdown }}
    {% for child in section.children %}
    <h3 id="{{ child.id }}">{{ child.title }}</h3>
    {{ child.content|markdown }}
    {% endfor %}
</section>
{% endfor %}
{% endblock %}'''

    def _get_architecture_doc_template(self) -> str:
        return '''{% extends "base.html" %}
{% block content %}
<div class="toc no-print" id="toc">
    <h3 class="font-semibold mb-3">Table of Contents</h3>
    <div id="toc-links"></div>
</div>

<section class="mb-12">
    <h2>System Overview</h2>
    {{ overview|markdown }}
</section>

{% if diagrams %}
<section class="mb-12">
    <h2>Architecture Diagrams</h2>
    {% for diagram in diagrams %}
    <h3>{{ diagram.title }}</h3>
    <div class="mermaid">{{ diagram.code }}</div>
    {% endfor %}
</section>
{% endif %}

{% for section in sections %}
<section id="{{ section.id }}" class="mb-12">
    <h2>{{ section.title }}</h2>
    {{ section.content|markdown }}
    {% for child in section.children %}
    <h3 id="{{ child.id }}">{{ child.title }}</h3>
    {{ child.content|markdown }}
    {% endfor %}
</section>
{% endfor %}

{% if components %}
<section class="mb-12">
    <h2>Component Catalog</h2>
    <div class="overflow-x-auto">
        <table>
            <thead>
                <tr>
                    <th>Component</th>
                    <th>Type</th>
                    <th>Technology</th>
                    <th>Responsibility</th>
                    <th>Interfaces</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                {% for comp in components %}
                <tr>
                    <td>{{ comp.name }}</td>
                    <td>{{ comp.type }}</td>
                    <td>{{ comp.technology }}</td>
                    <td>{{ comp.responsibility }}</td>
                    <td>{{ comp.interfaces }}</td>
                    <td><span class="badge badge-{{ comp.status }}">{{ comp.status }}</span></td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</section>
{% endif %}

{% if data_flows %}
<section class="mb-12">
    <h2>Data Flows</h2>
    <div class="overflow-x-auto">
        <table>
            <thead>
                <tr>
                    <th>Flow</th>
                    <th>Source</th>
                    <th>Destination</th>
                    <th>Protocol</th>
                    <th>Frequency</th>
                    <th>SLA</th>
                </tr>
            </thead>
            <tbody>
                {% for flow in data_flows %}
                <tr>
                    <td>{{ flow.name }}</td>
                    <td>{{ flow.source }}</td>
                    <td>{{ flow.destination }}</td>
                    <td>{{ flow.protocol }}</td>
                    <td>{{ flow.frequency }}</td>
                    <td>{{ flow.sla }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</section>
{% endif %}
{% endblock %}'''

    def _get_security_report_template(self) -> str:
        return '''{% extends "base.html" %}
{% block content %}
<div class="toc no-print" id="toc">
    <h3 class="font-semibold mb-3">Table of Contents</h3>
    <div id="toc-links"></div>
</div>

<section class="mb-12">
    <h2>Security Assessment Summary</h2>
    <div class="metric-grid">
        <div class="metric-card">
            <div class="metric-value text-red-600">{{ summary.critical }}</div>
            <div class="metric-label">Critical</div>
        </div>
        <div class="metric-card">
            <div class="metric-value text-orange-600">{{ summary.high }}</div>
            <div class="metric-label">High</div>
        </div>
        <div class="metric-card">
            <div class="metric-value text-yellow-600">{{ summary.medium }}</div>
            <div class="metric-label">Medium</div>
        </div>
        <div class="metric-card">
            <div class="metric-value text-blue-600">{{ summary.low }}</div>
            <div class="metric-label">Low</div>
        </div>
        <div class="metric-card">
            <div class="metric-value text-green-600">{{ summary.passed }}</div>
            <div class="metric-label">Passed Checks</div>
        </div>
    </div>
</section>

<section class="mb-12">
    <h2>Findings</h2>
    <div class="overflow-x-auto">
        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Title</th>
                    <th>Severity</th>
                    <th>Component</th>
                    <th>CVSS</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                {% for finding in findings %}
                <tr>
                    <td>{{ finding.id }}</td>
                    <td>{{ finding.title }}</td>
                    <td><span class="badge badge-{{ finding.severity.lower() }}">{{ finding.severity }}</span></td>
                    <td>{{ finding.component }}</td>
                    <td>{{ finding.cvss }}</td>
                    <td><span class="badge badge-{{ finding.status }}">{{ finding.status }}</span></td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</section>

{% if remediation %}
<section class="mb-12">
    <h2>Remediation Plan</h2>
    {% for item in remediation %}
    <div class="bg-slate-50 border border-slate-200 rounded-lg p-4 mb-4">
        <div class="flex justify-between items-start">
            <div>
                <h3 class="font-semibold">{{ item.finding_id }}: {{ item.title }}</h3>
                <p class="text-slate-600 mt-1">{{ item.description }}</p>
            </div>
            <span class="badge badge-{{ item.priority.lower() }}">{{ item.priority }}</span>
        </div>
        <div class="mt-2 text-sm">
            <strong>Owner:</strong> {{ item.owner }} |
            <strong>Target:</strong> {{ item.target_date }} |
            <strong>Effort:</strong> {{ item.effort }}
        </div>
    </div>
    {% endfor %}
</section>
{% endif %}
{% endblock %}'''

    def _get_competition_playbook_template(self) -> str:
        return '''{% extends "base.html" %}
{% block content %}
<div class="toc no-print" id="toc">
    <h3 class="font-semibold mb-3">Table of Contents</h3>
    <div id="toc-links"></div>
</div>

<section class="mb-12">
    <h2>Competition Overview</h2>
    <div class="metric-grid">
        <div class="metric-card">
            <div class="metric-value">{{ event.name }}</div>
            <div class="metric-label">Event</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">{{ event.date }}</div>
            <div class="metric-label">Date</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">{{ event.duration }}</div>
            <div class="metric-label">Duration</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">{{ event.team_size }}</div>
            <div class="metric-label">Team Size</div>
        </div>
    </div>
</section>

<section class="mb-12">
    <h2>Team Structure</h2>
    <div class="overflow-x-auto">
        <table>
            <thead>
                <tr>
                    <th>Role</th>
                    <th>Name</th>
                    <th>Division</th>
                    <th>Contact</th>
                    <th>Backup</th>
                </tr>
            </thead>
            <tbody>
                {% for member in team %}
                <tr>
                    <td>{{ member.role }}</td>
                    <td>{{ member.name }}</td>
                    <td>{{ member.division }}</td>
                    <td>{{ member.contact }}</td>
                    <td>{{ member.backup }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</section>

{% if runbooks %}
<section class="mb-12">
    <h2>Runbooks</h2>
    {% for runbook in runbooks %}
    <div class="bg-slate-50 border border-slate-200 rounded-lg p-4 mb-4">
        <h3 class="font-semibold">{{ runbook.title }}</h3>
        <p class="text-slate-600 mt-1">{{ runbook.description }}</p>
        <div class="mt-2 space-y-1">
            {% for step in runbook.steps %}
            <div class="flex gap-2">
                <span class="badge badge-info">{{ loop.index }}</span>
                <span>{{ step }}</span>
            </div>
            {% endfor %}
        </div>
    </div>
    {% endfor %}
</section>
{% endif %}

{% if checklists %}
<section class="mb-12">
    <h2>Checklists</h2>
    {% for checklist in checklists %}
    <div class="bg-white border border-slate-200 rounded-lg p-4 mb-4">
        <h3 class="font-semibold mb-2">{{ checklist.title }}</h3>
        <ul class="space-y-1">
            {% for item in checklist.items %}
            <li class="flex items-center gap-2">
                <input type="checkbox" class="w-4 h-4 text-primary rounded">
                <span>{{ item }}</span>
            </li>
            {% endfor %}
        </ul>
    </div>
    {% endfor %}
</section>
{% endif %}
{% endblock %}'''


# =============================================================================
# CLI Interface
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Canvas Docs Generator")
    parser.add_argument('--template', required=True, choices=[
        'sprint-report', 'acceptance-report', 'architecture-doc',
        'security-report', 'competition-playbook', 'custom'
    ])
    parser.add_argument('--data', required=True, help='JSON data file')
    parser.add_argument('--output', required=True, help='Output file path')
    parser.add_argument('--template-dir', help='Custom template directory')
    parser.add_argument('--format', choices=['html', 'pdf', 'markdown'], default='html')

    args = parser.parse_args()

    # Load data
    with open(args.data, 'r') as f:
        data = json.load(f)

    # Initialize generator
    template_dir = Path(args.template_dir) if args.template_dir else None
    generator = CanvasGenerator(template_dir)

    # Determine template name
    template_map = {
        'sprint-report': 'sprint-report.html',
        'acceptance-report': 'acceptance-report.html',
        'architecture-doc': 'architecture-doc.html',
        'security-report': 'security-report.html',
        'competition-playbook': 'competition-playbook.html',
    }
    template_name = template_map.get(args.template, args.template)

    # Generate output
    output_path = Path(args.output)

    if args.format == 'html':
        generator.generate_html(template_name, data, output_path)
    elif args.format == 'pdf':
        generator.generate_pdf(template_name, data, output_path)
    elif args.format == 'markdown':
        generator.generate_markdown(data, output_path)

    print(f"[OK] Generated {args.format.upper()}: {output_path}")


if __name__ == '__main__':
    main()