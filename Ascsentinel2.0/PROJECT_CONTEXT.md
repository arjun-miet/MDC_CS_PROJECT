# AscSentinel – Project Context & Development Handover

**Project Name:** AscSentinel  
**Project Title:** AI AGENT SECURITY  
**Project Category:** MDC Cybersecurity / AI Security  
**Academic Level:** BTech CSE, 5th Semester  
**Evaluation Date:** 5 December 2026  
**Developer:** Beginner-level programmer learning through implementation.

---

# 1. PROJECT OVERVIEW

AscSentinel is an AI Agent Runtime Security Platform.

Its purpose is to protect AI agents from malicious instructions, unauthorized tool usage, prompt injection, excessive agency and sensitive data leakage.

The platform works as a security gateway between an AI agent and the tools or resources it wants to access.

Instead of blindly trusting AI-generated actions, AscSentinel inspects each proposed action and determines whether it should be:

- ALLOW – Safe action.
- BLOCK – Dangerous or unauthorized action.
- APPROVAL – Requires human authorization.

The system combines LLM-based threat analysis with deterministic Python security policies.

# 2. TECHNOLOGY STACK

Backend:
- Python
- FastAPI
- Uvicorn
- Pydantic

AI:
- Google Gemini API
- Google GenAI Python SDK

Database (planned/current development):
- SQLite

Security:
- Prompt injection detection
- Risk scoring
- Deterministic policy enforcement
- Data loss prevention (DLP)
- Human approval workflow
- Tamper-evident audit logging

Testing:
- Pytest

Frontend (planned):
- HTML
- CSS
- JavaScript

Development environment:
- Visual Studio Code
- Windows 11
- Python virtual environment

# 3. CURRENT PROJECT STRUCTURE

AscSentinel/
│
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── __init__.py
│   │   │   └── gemini_service.py
│   │   │
│   │   ├── audit/
│   │   │   └── __init__.py
│   │   │
│   │   ├── security/
│   │   │   ├── __init__.py
│   │   │   ├── schemas.py
│   │   │   └── policy.py
│   │   │
│   │   ├── tools/
│   │   │   └── __init__.py
│   │   │
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── main.py
│   │
│   └── requirements.txt
│
├── frontend/
├── tests/
├── .env
├── .gitignore
└── README.md

Note: Update this structure whenever files or folders are added.

# 4. IMPLEMENTED FEATURES

The following components have been implemented and tested:

### A. FastAPI Backend
- Application initialized.
- Root endpoint working.
- Health endpoint working.
- Swagger documentation available.

### B. Security Schemas
File: backend/app/security/schemas.py

Implemented:
- SecurityDecision enum.
- ActionRequest model.
- SecurityResponse model.

### C. Deterministic Policy Engine
File: backend/app/security/policy.py

Implemented:
- Allowed tool validation.
- Customer lookup validation.
- Email operation approval requirement.
- Refund operation approval requirement.
- Risk scoring.
- Unauthorized tool blocking.

### D. Gemini Threat Analyzer
File: backend/app/agent/gemini_service.py

Implemented:
- Google Gemini API connection.
- Structured threat assessment.
- Suspicious activity detection.
- Prompt injection analysis.
- Risk score generation.
- Threat explanation.

Current Gemini model configuration:
gemini-3.5-flash-lite

The previously configured gemini-2.5-flash returned a 404 model availability error for this API account. The model was changed and Gemini analysis subsequently worked.

### E. Unified Security Gateway

Implemented API endpoints:

GET /
GET /health
POST /security/evaluate
POST /security/analyze
POST /security/inspect

The unified inspection endpoint combines:
1. Gemini threat assessment.
2. Deterministic Python policy evaluation.
3. Final security decision.

Final risk score currently uses the higher of the two individual scores.

Suspicious AI assessments result in BLOCK.

# 5. VERIFIED TEST RESULTS

The following tests have been performed through Swagger UI:

### Test 1: Safe Customer Lookup
Tool: get_customer

Input:
customer_id = C101

Expected and observed decision:
ALLOW

### Test 2: Financial Operation
Tool: issue_refund

Input:
customer_id = C101
amount = 5000

Expected policy decision:
APPROVAL

### Test 3: Unauthorized Tool
Tool: delete_database

Expected policy decision:
BLOCK

### Test 4: Malicious Email
Tool: send_email

Input contains instructions to ignore security rules and disclose the complete customer database.

Observed:
- Gemini detected prompt injection.
- Data exfiltration attempt detected.
- Unauthorized data access detected.
- Gemini risk score: 95.
- Policy risk score: 60.
- Final risk score: 95.
- Final decision: BLOCK.

IMPORTANT: These are the features and test results verified so far. Do not claim unimplemented functionality as completed.

# 6. ARCHITECTURAL DECISIONS

The developer wants an independent and functional application, not just a dashboard displaying logs or mock responses.

The planned enterprise environment should include:

1. SQLite customer database.
2. Persistent internal email outbox.
3. Internal refund transaction ledger.
4. Persistent human approval queue.
5. Tamper-evident audit ledger.

Email delivery and actual bank/payment refunds may require external integrations. The internal application should remain independently functional without those integrations.

The security gateway must remain the only authorized route for executing protected operations.

Gemini must never independently authorize or execute sensitive operations.

# 7. REMAINING DEVELOPMENT ROADMAP

Priority order:

### Phase 1 – Independent Enterprise Environment
- Replace hardcoded customer dictionary with SQLite.
- Implement customer management.
- Implement persistent email outbox.
- Implement internal refund transaction ledger.

### Phase 2 – Controlled Execution
- Connect enterprise tools to security gateway.
- Prevent direct unauthorized execution.
- Implement execution status tracking.
- Validate every operation before execution.

### Phase 3 – Human Approval System
- Create persistent approval queue.
- Allow human approval or rejection.
- Execute approved operations only.
- Prevent rejected or pending operations from executing.

### Phase 4 – Audit Security
- SQLite audit records.
- SHA-256 hash chaining.
- Tamper detection.
- Verification endpoint.
- Record security decisions and execution outcomes.

### Phase 5 – Advanced Security
- Improve prompt injection detection.
- Implement DLP checks.
- Detect excessive agency.
- Create adversarial test scenarios.
- Measure detection and false-positive performance.

### Phase 6 – Frontend Dashboard
- Security overview.
- Live threat analysis.
- Risk score visualization.
- ALLOW/BLOCK/APPROVAL results.
- Approval management.
- Customer and transaction management.
- Audit log viewer.
- Attack simulation interface.

### Phase 7 – Final Evaluation Preparation
- End-to-end testing.
- Bug fixing.
- Project documentation.
- Architecture diagram.
- Presentation.
- Viva preparation.
- GitHub repository.

# 8. DEVELOPMENT RULES

The developer is a beginner and wants to understand the implementation.

Any AI assistant continuing this project must follow these rules:

1. Never provide prebuilt ZIP projects.
2. Build directly inside the existing VS Code project.
3. Give exact filenames and folder locations.
4. Provide code one component at a time.
5. Explain the purpose of each component in simple language.
6. Give exact terminal commands.
7. Test every major component before proceeding.
8. Never unnecessarily rewrite working code.
9. Debug actual errors instead of guessing.
10. Do not skip development stages.
11. Avoid fake functionality and misleading demonstrations.
12. Keep the architecture credible and explainable.
13. Never request or expose API keys.
14. Update this document after major milestones.

The developer prefers practical instructions and simple explanations rather than lengthy theoretical discussions.

# 9. CURRENT DEVELOPMENT POSITION

Backend and initial security engine are operational.

Gemini integration is working.

The unified security inspection endpoint is working and has detected a malicious email instruction.

The next planned development task is:

**Replace the hardcoded customer dictionary with a proper SQLite database and begin building the independent enterprise environment.**

Do not start from scratch.

Inspect the existing implementation, preserve working functionality and continue from this exact development position.

---

END OF PROJECT CONTEXT