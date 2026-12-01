---
name: Canvas Report
description: Turn Canvas LMS data (courses, assignments, grades, announcements) into a beautiful HTML/PDF report using the Canvas MCP tools and the report renderer.
metadata:
  opencode/autoinvoke: true
---

# Canvas Report

Use this skill when the user asks for a course report, a "what's due" brief, a
grade summary, a study plan, or a judge-ready report built from Canvas.

You are the **analysis and writing layer**. The Python renderer only turns your
structured JSON into HTML/PDF — the insight, priorities and prose are yours.

## Prerequisites

- The `canvas-lms` MCP server is configured in `opencode.json` and enabled.
- `CANVAS_URL` and `CANVAS_API_TOKEN` are set in the environment.
- `canvas-mcp-server --test` succeeds.

If the MCP tools are unavailable, stop and tell the user exactly what is
missing. Do not invent course data.

## Workflow

1. **Identify the student.** Call `whoami`. Confirm the name and institution.
2. **Discover the scope.** Call `list_my_groups`, `get_my_activity_stream`, and
   `list_my_announcements` to understand active courses and recent changes.
3. **Collect the evidence.** Call, as relevant:
   - `get_my_upcoming_assignments` (next 14 days)
   - `get_my_todo_items`
   - `get_my_submission_status`
   - `get_my_course_grades`
   - `get_my_peer_reviews_todo`
   - `list_calendar_events`
   - `list_quizzes` / `get_quiz_details` when exams matter
4. **Synthesize.** Decide what matters: overdue work, next deadlines, grade
   risks, workload balance, and one concrete recommendation per course.
5. **Build the report JSON** matching `scripts/canvas-report.schema.json`.
   - `metadata`: title, subtitle, date, author = student name, classification.
   - `metrics`: 3–5 numbers (courses, upcoming, overdue, average grade).
   - `sections`: `assignments`, `grades`, `risks`, `plan`, each with evidence.
   - `tables`: assignments (course, title, due, status, points) and grades.
   - `diagrams`: a Mermaid `gantt` for the next two weeks if useful.
6. **Render.** Write the JSON to a temp file and run:
   ```bash
   python scripts/canvas-docs-generator.py --template sprint-report \
     --data <file>.json --output reports/<name>-<date>.html --format html
   ```
   Use `--format pdf` only if WeasyPrint is installed.
7. **Verify.** Open the HTML (or check it exists and is > 5 KB). Confirm every
   number in the report traces to a Canvas tool result.
8. **Report back** with the output path, a 5-line summary, and the top three
   actions for the student.

## Quality bar

- Never fabricate a grade, deadline or course name. If a tool fails, say so and
  omit the value (`Unknown` is acceptable; a guess is not).
- Dates: include the timezone from Canvas or label them UTC.
- Prioritize the student's week, not a data dump.
- Keep the executive summary under 150 words.
- Cite the tool that produced each table (e.g. "source: get_my_course_grades").

## Safety

- Canvas MCP is read-only by default. Do not enable write tools for this skill.
- Never print `CANVAS_API_TOKEN` or paste it into the report.
- Do not upload the report anywhere unless the user explicitly asks.
