import json

data = {
    "metadata": {
        "title": "Sprint 1 Report",
        "subtitle": "Nuit de l'Info 2026 - Phase 1 Completion",
        "version": "1.0",
        "date": "2026-11-30",
        "author": "SUPNUM AI COMMAND Team",
        "classification": "INTERNAL"
    },
    "metrics": [
        {"name": "Endpoints Implemented", "value": 32, "unit": "endpoints", "trend": "up", "target": 32, "status": "success"},
        {"name": "Test Coverage", "value": 100, "unit": "%", "trend": "up", "target": 100, "status": "success"},
        {"name": "Security Issues Fixed", "value": 6, "unit": "issues", "trend": "up", "target": 6, "status": "success"},
        {"name": "Documentation Pages", "value": 8, "unit": "pages", "trend": "up", "target": 10, "status": "warning"}
    ],
    "sections": [
        {
            "id": "overview",
            "title": "Sprint Overview",
            "content": "## Sprint 1: Foundation & Core Platform\n\nThis sprint completed **Phase 1** of the SUPNUM AI COMMAND platform, delivering a fully functional control plane with 32 implemented API endpoints, comprehensive security hardening, and complete documentation reconciliation.\n\n### Key Achievements\n\n- Endpoints Implemented: 32/32\n- Test Coverage: 100%\n- Security Issues Fixed: 6/6\n- Documentation Pages: 8/10",
            "children": [
                {
                    "id": "api-endpoints",
                    "title": "API Endpoints Delivered",
                    "content": "All 32 endpoints from the canonical contract are now implemented:\n\n| Group | Endpoints | Status |\n|-------|-----------|--------|\n| Health | GET /health, GET /ready | Implemented + Tested |\n| Enrollment | POST /v1/workers/enroll | Implemented + Tested |\n| Worker Loop | heartbeat, next-job, renew, progress, complete, fail, cancel-ack | Implemented + Tested |\n| Worker Admin | list, get, pause, revoke | Implemented + Tested |\n| Tasks | list, create, get | Implemented + Tested |\n| Jobs | list, get, cancel, retry | Implemented + Tested |\n| Catalogs | agents, divisions, models, usage | Implemented + Tested |\n| Approvals | list, decide | Implemented + Tested |\n| Objectives | create | Implemented + Tested |\n| System | info, hub, events, emergency-stop | Implemented + Tested |"
                },
                {
                    "id": "security",
                    "title": "Security Hardening",
                    "content": "Critical security vulnerabilities identified and fixed:\n\n1. Git URL RCE Prevention - Worker daemon validates repository URLs against allowlist (https, http, ssh, git, scp-style), blocking ext:: and file:// transports\n2. Config Rollback - Heartbeat config overrides now snapshot & rollback on validation failure\n3. Shutdown Outbox Flush - Buffered results delivered on clean shutdown (was dead code)\n4. Credential File Permissions - Temp file chmod 0600 BEFORE replace (no world-readable window)\n5. Outbox Collision Prevention - Keyed by (job_id, kind, attempt) prevents recovery overwrite\n6. Credential Expiry - Proactive 24h warnings + clean stop on expiry\n\n### UI Security Fixes\n- Same-origin check for destructive endpoints\n- Content-Type enforcement for mutating requests\n- Body size limit (10MB)\n- Location header forwarding for redirects\n- Allow header on 405 responses"
                }
            ]
        },
        {
            "id": "documentation",
            "title": "Documentation & Tooling",
            "content": "### Documentation Reconciled\nAll coordination files updated with accurate status:\n- STATUS.md - Reflects 32 implemented endpoints\n- TASKS.md - A-006/A-007 marked DONE\n- BLOCKERS.md - BLK-001 RESOLVED\n- API_CONTRACT_STATUS.md - 32 implemented, 0 planned\n- README.md - Updated to reflect full implementation\n\n### New Tooling\n- Canvas Docs Generator - Professional report generation (HTML/PDF/Markdown)\n- Figma MCP Integration - Design token sync from Figma to codebase\n- Design System Tokens - Complete token set (colors, spacing, typography, shadows)\n- Cross-platform Installers - Windows (PowerShell), Linux/macOS (Bash)\n- CI/CD Pipeline - GitHub Actions with all test suites"
        },
        {
            "id": "next-steps",
            "title": "Next Steps (Phase 2+)",
            "content": "### Phase 2: OpenHands Integration & Paperclip Adapter\n- OpenHands adapter implementation\n- Paperclip HTTP adapter\n- Artifact transport design\n- LiteLLM gateway configuration\n\n### Phase 3: Agent Teams & Review Workflow\n- Executive Lead agent\n- Design/Frontend/Backend/Security/QA divisions\n- Independent review workflow\n- Human approval gates\n\n### Phase 4: Security & Production Hardening\n- Security audit\n- Backup/restore rehearsal\n- Load testing\n- Competition playbook finalization"
        }
    ],
    "tables": [
        {
            "caption": "Test Results Summary",
            "headers": ["Suite", "Tests", "Status", "Duration"],
            "rows": [
                ["Bridge (Python)", "8", "PASS", "0.69s"],
                ["Worker Daemon (Python)", "129", "PASS", "27.32s"],
                ["Command UI (Vitest)", "21", "PASS", "2.99s"],
                ["Contract Validator", "1", "PASS", "0.12s"]
            ]
        },
        {
            "caption": "Security Issues Fixed",
            "headers": ["ID", "Component", "Severity", "Status"],
            "rows": [
                ["SEC-001", "Worker Git URL", "Critical", "Fixed"],
                ["SEC-002", "Config Rollback", "High", "Fixed"],
                ["SEC-003", "Shutdown Flush", "High", "Fixed"],
                ["SEC-004", "Credential Permissions", "Medium", "Fixed"],
                ["SEC-005", "Outbox Collision", "Medium", "Fixed"],
                ["SEC-006", "Credential Expiry", "Medium", "Fixed"]
            ]
        }
    ],
    "diagrams": [
        {
            "title": "System Architecture",
            "code": "graph TD\n    A[Human Captain] --> B[SUPNUM Command UI]\n    B --> C[SUPNUM Bridge]\n    C --> D[Paperclip]\n    C --> E[Workers]\n    E --> F[OpenHands]\n    F --> G[LiteLLM]\n    G --> H[Model Providers]\n    C --> I[PostgreSQL]\n    C --> J[Tailscale VPN]"
        }
    ]
}

with open("scripts/sample-sprint-data.json", "w") as f:
    json.dump(data, f, indent=2)
print("Written successfully")