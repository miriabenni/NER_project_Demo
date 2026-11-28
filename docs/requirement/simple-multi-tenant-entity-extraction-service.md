# Simple Multi-Tenant Entity Extraction Service — End-to-End Discovery and Requirements Baseline

## Document Control

| Field | Value |
| --- | --- |
| Title | Simple Multi-Tenant Entity Extraction Service — End-to-End Discovery and Requirements Baseline |
| Version | 1.0 |
| Status | Draft — awaiting Analysis gate |
| Date | 2026-11-27 |
| Prepared from | `test-brd-simple-ner.md` (BRD — Simple Multi-Tenant Entity Extraction Service, Draft), reduced from `ner-project/docs/requirements.md` |
| Owner | Product / Business Analyst |
| Approver | The person who answers the Analysis gate |

## Run Configuration Answers

| Answer | Value | Status | Source |
| --- | --- | --- | --- |
| UI Design | minimal single page or API only | confirmed | §6 Delivery Constraints |
| Deep Review | not stated | — | — |
| Target | full | confirmed | RUN-STATE.md Source section |
| Deployment intake | no Docker, run directly on host | confirmed | §6 Delivery Constraints |

## Executive Summary

**Problem.** Staff across multiple tenants currently read contracts, letters and reports by hand to extract named entities (people, organisations, locations). This is slow and inconsistent.

**Proposed outcome.** A multi-tenant web service where tenants upload documents, the pretrained `dslim/bert-base-NER` model automatically extracts entities, and tenant users review and correct results. Each tenant operates in data isolation — only their own users, documents and entities are visible.

**Scope.** Four capabilities: (1) project setup with data store and stub auth, (2) tenant configuration and document upload, (3) entity extraction, (4) entity review. No model training, no OCR, no real authentication, no Docker.

**Major constraints.** At most 4 capabilities; no Docker/containers; stub auth only; minimal UI; tenant isolation via `tenant_id` on every query; 30-second extraction target for a typical 10-page document; embedded SQLite.

**Readiness summary.** Conditionally Ready — sufficient for architecture, with several blocking decisions on integration, security, and operations that must be resolved before implementation.

## Business Context and Success Measures

- **Business problem** — Manual entity extraction from documents is slow and inconsistent across tenants. §1 Background. Status: Confirmed.
- **Business objective** — Automate named entity extraction for each tenant, with review and correction capability. §2 Business Objective. Status: Confirmed.
- **Success criteria** — Three concrete scenarios defined in §8: (1) admin enables entity types and user sees extracted entities; (2) tenant isolation enforced; (3) entity corrections stored with audit trail. §8 Success Criteria. Status: Confirmed.
- **Expected business value** — Reduced time-to-extraction (from manual reading to model-assisted review), consistency of entity identification across staff. Status: Inferred from §1.
- **Deadlines** — No explicit deadline stated. Status: Open – Non-blocking.
- **Budget** — No budget stated. Status: Open – Non-blocking.

## Stakeholders, Users, Roles and Personas

| Role | Description | Source | Status |
| --- | --- | --- | --- |
| Tenant Admin | Decides which entity types the tenant cares about | §3 Users | Confirmed |
| Tenant User | Uploads documents, reviews extracted entities, corrects mistakes | §3 Users | Confirmed |
| Product Owner | Not named in source | — | Open – Non-blocking |
| Approver | Not named in source | — | Open – Blocking (QA) |

## Scope

### In Scope
- Tenant registration and configuration (entity type selection, display labels)
- Document upload (TXT, PDF with text layer, max 10 MB)
- Automatic entity extraction using pretrained `dslim/bert-base-NER`
- Entity review and correction by tenant users
- Per-tenant data isolation via `tenant_id` on every query
- Stub authentication (request header or hardcoded test users)
- Embedded SQLite data store
- At most 4 capabilities in total

### Out of Scope
- Model training, fine-tuning, or model selection
- OCR, image processing, DOCX, CSV files
- Real authentication (OIDC, passwords, tokens)
- Row-level security (RLS) or separate schemas/databases per tenant
- Annotation tools, model management, model deployment
- Chatbot, reports, dashboards
- Docker or any container-based deployment

### Future Scope
- Not stated in source. Status: Open – Non-blocking.

## Current State

Not Applicable — this is a greenfield initiative. No existing system to replace or modify.

## User Journeys and Business Workflows

### Journey 1: Tenant Setup and Document Extraction
1. Tenant Admin logs in (stub auth).
2. Admin selects which entity types (`PER`, `ORG`, `LOC`, `MISC`) to enable.
3. Admin optionally sets display labels (e.g., "Company" for `ORG`).
4. Tenant User logs in (stub auth).
5. User uploads a TXT or PDF document (≤10 MB).
6. System automatically extracts entities in the background.
7. User views document list with processing status.
8. User opens a processed document and sees extracted entities with position, confidence and type.
9. User filters entities by type if desired.
10. User marks entities as correct, wrong, or corrected to a different value.
11. Corrections are stored with who made them and when.

Source: §2 Business Objective, §4 Business Needs 1-5, §8 Success Criteria. Status: Confirmed.

### Journey 2: Cross-Tenant Isolation Verification
1. Tenant A uploads documents and extracts entities.
2. Tenant B logs in and can only see Tenant B's own documents and entities.
3. Direct query for Tenant A's data from Tenant B's session returns no results.

Source: §4 Business Need 1, §8 Success Criteria 2. Status: Confirmed.

## Functional Requirements

| ID | Requirement | Source | Stakeholder | Journey | Acceptance Criterion | Status |
| --- | --- | --- | --- | --- | --- | --- |
| FR-001 | Each tenant's data (users, documents, entities) is isolated from all other tenants. No tenant may see or reach another tenant's data. | §4 Need 1 | Tenant Admin, Tenant User | Journey 2 | Querying from Tenant B returns zero results for Tenant A's data | Confirmed |
| FR-002 | A tenant admin can select which entity types (`PER`, `ORG`, `LOC`, `MISC`) are extracted for their tenant, and assign display labels (e.g., "Company" for `ORG`). | §4 Need 2 | Tenant Admin | Journey 1 | Admin selects `ORG` and `PER`; system only extracts those types for tenant's documents | Confirmed |
| FR-003 | A tenant user can upload a TXT file or a PDF with a text layer. Files over 10 MB or in other formats are refused with a clear message. | §4 Need 3 | Tenant User | Journey 1 | Uploading a 12 MB TXT returns refusal message; uploading a 5 MB PDF succeeds | Confirmed |
| FR-004 | A tenant user can see all their tenant's documents and the processing status of each. | §4 Need 3 | Tenant User | Journey 1 | Document list shows filename and status (e.g., "uploaded", "extracting", "complete") | Confirmed |
| FR-005 | Upon upload, entities are extracted automatically without further user action. Only entity types the tenant has enabled are kept. | §4 Need 4 | Tenant User | Journey 1 | After upload, entities appear without user triggering extraction; disabled entity types do not appear | Confirmed |
| FR-006 | Each extracted entity records: the text it matched, its type, model confidence, position in document, and which model found it. | §4 Need 4 | Tenant User | Journey 1 | Entity detail shows all six attributes | Confirmed |
| FR-007 | A tenant user can open a document, see its entities (filterable by type), and mark each as correct, wrong, or corrected to a different value. | §4 Need 5 | Tenant User | Journey 1 | User changes entity from "wrong" to corrected value; both original and corrected values are visible | Confirmed |
| FR-008 | The original entity value is never lost when a correction is made. It is recorded who made each change and when. | §4 Need 5 | Tenant User | Journey 1 | After correction, original value, corrected value, user identity and timestamp are all retrievable | Confirmed |
| FR-009 | Every extraction records which document, model and time it came from, so results can be traced. | §5 Constraints | Operations | — | Tracing from any entity result back to source document, model name and extraction timestamp | Confirmed |
| FR-010 | Authentication is provided via stub: user's tenant and role come from a request header or hardcoded test users. | §5 Constraints | — | Journey 1 | Request with `X-Tenant-ID: tenantA` header returns tenant A's data | Confirmed |
| FR-011 | Decomposition is limited to at most 4 capabilities. | §6 Delivery Constraints | — | — | Capability count ≤ 4 | Confirmed |

## Reference Scenarios

| ID | Actors | Trigger / Input | Expected Observable Outcome | Source |
| --- | --- | --- | --- | --- |
| RS-001 | Tenant Admin, Tenant User | Admin turns on `ORG` and `PER`; User uploads a text file | User sees extracted entities with their positions and confidence scores | §8 Success Criteria 1 |
| RS-002 | Tenant A User, Tenant B User | Tenant A uploads documents; Tenant B logs in | Tenant B cannot see or open Tenant A's documents or entities | §8 Success Criteria 2 |
| RS-003 | Tenant User | User corrects an entity | The correction is stored with who made it and when | §8 Success Criteria 3 |

## Business Rules

| ID | Rule | Source | Status |
| --- | --- | --- | --- |
| BR-001 | Accepted file types are TXT and PDF with text layer only | §4 Need 3 | Confirmed |
| BR-002 | Maximum file size is 10 MB | §4 Need 3 | Confirmed |
| BR-003 | Entity types available for selection are `PER`, `ORG`, `LOC`, `MISC` | §2 Business Objective | Confirmed |
| BR-004 | Only entity types enabled by the tenant admin are extracted and stored for that tenant | §4 Need 4 | Confirmed |
| BR-005 | Every database lookup must include `tenant_id` to enforce isolation | §5 Constraints | Confirmed |
| BR-006 | Original entity value must be preserved when a correction is made | §4 Need 5 | Confirmed |
| BR-007 | Each correction must record the identity of the person who made it and the timestamp | §4 Need 5 | Confirmed |
| BR-008 | Extraction must record document, model and timestamp for traceability | §5 Constraints | Confirmed |
| BR-009 | Each user belongs to one tenant only | §3 Users | Confirmed |

## Data Requirements

- **Entity: Tenant** — tenant identifier, enabled entity types, display labels per type. Status: Confirmed.
- **Entity: User** — user identifier, tenant affiliation, role (admin/user). Status: Confirmed.
- **Entity: Document** — document identifier, tenant affiliation, filename, format, size, upload timestamp, processing status. Status: Confirmed.
- **Entity: Extracted Entity** — entity identifier, document affiliation, matched text, type, confidence score, position in document, model name, extraction timestamp. Status: Confirmed.
- **Entity: Entity Correction** — correction identifier, entity affiliation, original value, corrected value, user who made correction, timestamp. Status: Confirmed.
- **Database: Embedded SQLite** — local file-based, no external database server. Status: Confirmed.
- **Data volume expectations** — Not stated. Status: Open – Non-blocking.
- **Data retention policy** — Not stated. Status: Open – Non-blocking.
- **Data classification / sensitivity** — Customer documents (contracts, letters, reports) may contain confidential or PII data. Not explicitly classified. Status: Open – Blocking (Security).
- **Backup and recovery** — Not stated. Status: Open – Non-blocking.
- **RPO/RTO** — Not stated. Status: Open – Non-blocking.

## Integration Requirements

- **Pretrained NER model** — `dslim/bert-base-NER` from Hugging Face, used as-is without modification. This is the primary technical integration. Status: Confirmed.
- **Model runtime** — Not specified (Hugging Face transformers? spaCy? ONNX?). Status: Open – Blocking (Architecture).
- **External API integrations** — None stated. Status: Not Applicable.
- **Internal system integrations** — None stated. Status: Open – Non-blocking.

## UI/UX and Accessibility Requirements

- **Interface type** — Minimal single page (upload, document list, entity list with correct/wrong/corrected actions) or API only. Both are acceptable options; no mockups provided. Status: Confirmed.
- **Screen count** — No separate screens per feature; all in one page or API. Status: Confirmed.
- **Accessibility target** — Not stated. Status: Open – Non-blocking.
- **Supported browsers** — Not stated. Status: Open – Non-blocking.
- **Device support** — Not stated. Status: Open – Non-blocking.
- **Localisation** — Not stated. Status: Not Applicable (not in scope).
- **UX analytics** — Not stated. Status: Not Applicable (not in scope).

## Security, Privacy and Compliance Requirements

| ID | Requirement | Driver | Evidence Needed | Status |
| --- | --- | --- | --- | --- |
| SEC-001 | Stub authentication provides tenant ID and user role via request header or hardcoded test users. Real sign-in is out of scope. | §5 Constraints | Auth header present and role/tenant correctly applied to session | Confirmed |
| SEC-002 | Tenant data isolation: every database query must include `tenant_id` so no tenant can access another tenant's data. No RLS or separate schemas. | §5 Constraints | Every query in code contains `tenant_id` filter; cross-tenant query returns no results | Confirmed |
| SEC-003 | Authorization: Tenant Admin and Tenant User have different capabilities (admin configures entity types, user uploads and reviews). | §3 Users | Admin-only actions rejected by user role; user actions rejected by non-member | Confirmed |
| SEC-004 | Customer documents (contracts, letters, reports) may contain confidential or regulated data. Data classification must be established. | Domain knowledge + §1 Background | Classification document or policy reference | Open – Blocking (Security) |
| SEC-005 | PII in extracted entities (person names, organisation names) requires handling policy. | Domain knowledge + §2 Business Objective | Privacy impact assessment or data handling policy | Open – Blocking (Security) |
| SEC-006 | Audit trail: every entity correction records who made the change and when. | §4 Need 5 | Correction record with user identity and timestamp | Confirmed |
| SEC-007 | Extraction traceability: every extraction records document, model and time. | §5 Constraints | Trace from entity result back to source document, model name, timestamp | Confirmed |
| SEC-008 | No encryption-in-transit or encryption-at-rest is specified. | Absence in source | — | Open – Non-blocking (Security) |
| SEC-009 | Session management with stub auth: session/timeout policy not stated. | Absence in source | — | Open – Non-blocking (Security) |

## Non-Functional Requirements

| ID | Metric | Target | Measurement Point | Workload / Condition | Validation Method | Environment | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NFR-PERF-001 | Extraction time | ≤30 seconds | End-to-end from upload completion to entity results available | Typical 10-page document | Automated timing measurement | Local dev | Architect | Confirmed |
| NFR-PERF-002 | File size limit | ≤10 MB | Upload endpoint | Any single file | Request validation check | Local dev | Architect | Confirmed |
| NFR-AVAIL-001 | Service availability | Not stated | — | — | — | — | — | Open – Non-blocking |
| NFR-SCALE-001 | Concurrent users | Not stated | — | — | — | — | — | Open – Non-blocking |
| NFR-SCALE-002 | Number of tenants | Not stated | — | — | — | — | — | Open – Non-blocking |
| NFR-SCALE-003 | Documents per tenant | Not stated | — | — | — | — | — | Open – Non-blocking |
| NFR-RELI-001 | Data durability | Not stated | SQLite file | — | — | — | — | Open – Non-blocking |
| NFR-OBS-001 | Logging of operations | Not stated | Application logs | All tenant operations | Log review | Local dev | DevOps | Open – Non-blocking |
| NFR-OBS-002 | Extraction traceability | Document + model + timestamp | Entity record | Every extraction | Query traceability | Local dev | Architect | Confirmed |

## Architecture-Driving Requirements and Constraints

- **Multi-tenancy with shared database** — All tenants share one SQLite database; isolation is enforced via `tenant_id` on every query, not by separate schemas or databases. §5 Constraints. Status: Confirmed.
- **Pretrained model integration** — The model `dslim/bert-base-NER` must be used as-is (no fine-tuning). It recognises four entity types: PER, ORG, LOC, MISC. §2 Business Objective, §5 Constraints. Status: Confirmed.
- **No containerization** — Docker, Docker Compose, containers and container images are not available for development, testing or deployment. The app must run directly on the host. §6 Delivery Constraints. Status: Confirmed.
- **Embedded database** — SQLite or equivalent embedded/local database. No external database server. §6 Delivery Constraints. Status: Confirmed.
- **Capability limit** — Maximum 4 capabilities for decomposition. §6 Delivery Constraints. Status: Confirmed.
- **Minimal UI** — Single page or API only; no separate screens per feature. §6 Delivery Constraints. Status: Confirmed.
- **Stub authentication** — No real authentication; tenant and role from header or hardcoded users. §5 Constraints. Status: Confirmed.
- **Automatic background processing** — Entity extraction runs automatically after upload, without user triggering. §4 Need 4. Status: Confirmed.
- **Document processing queue** — Implied by automatic extraction; a mechanism to queue and process documents is needed. Status: Inferred.
- **Entity review persistence** — Corrections must be stored with audit trail (who, when, original value). §4 Need 5. Status: Confirmed.

## Technology Constraints, Preferences and Open Selections

| Area | Item | Tech Status | Driver / Rationale | Decision Owner |
| --- | --- | --- | --- | --- |
| Data stores | Embedded SQLite (or equivalent) | Mandated | §6: "embedded database such as SQLite" | Architect |
| Third-party products | `dslim/bert-base-NER` pretrained model | Mandated | §2: "first release uses the pretrained model `dslim/bert-base-NER` as it is" | Architect |
| Infrastructure | No Docker / no containers | Mandated | §6: "Docker is not available on the development machine" | N/A |
| Backend | Not stated | Open for architecture decision | No constraint in source | Architect |
| Frontend | Not stated (minimal single page or API) | Open for architecture decision | §6: "single minimal page or API only" | Architect |
| Integration | Model runtime framework (transformers, spaCy, ONNX, etc.) | Open for architecture decision | Not specified | Architect |
| Authentication | Stub auth (header or hardcoded) | Mandated | §5: "authentication is a stub" | Architect |

## Environment and Infrastructure Requirements

- **Development environment** — Local host machine, no Docker. Direct process execution. Status: Confirmed.
- **Test environment** — Not stated. Same host or separate? Status: Open – Non-blocking.
- **Production environment** — Not stated. How is this deployed without Docker? Status: Open – Blocking (DevOps).
- **Production host OS** — Not stated. Status: Open – Non-blocking.
- **Network topology** — Not stated. Status: Open – Non-blocking.
- **Environment parity** — Not stated. Status: Open – Non-blocking.

## Engineering and Quality Requirements

- **Capability decomposition limit** — At most 4 capabilities. Status: Confirmed.
- **Coding standards** — Not stated. Status: Open – Non-blocking.
- **Static analysis / quality gates** — Not stated. Status: Open – Non-blocking.
- **Test coverage expectations** — Not stated. Status: Open – Non-blocking.
- **Definition of Ready / Done** — Not stated. Status: Open – Non-blocking.
- **Branching strategy** — Not stated. Status: Open – Non-blocking.
- **AI-assisted development** — Not stated. Status: Open – Non-blocking.

## Testing and Acceptance Strategy

- **Functional acceptance criteria** — Three scenarios in §8 Success Criteria map to RS-001 through RS-003. Each must pass before release. Status: Confirmed.
- **Performance testing** — 30-second extraction target (NFR-PERF-001) must be validated with a representative 10-page document. Status: Confirmed.
- **Tenant isolation testing** — Cross-tenant access attempts must be tested and verified to return no results. Status: Confirmed (implied by FR-001).
- **Test environments** — Not stated beyond local dev. Status: Open – Non-blocking.
- **Test data strategy** — Not stated. Sample documents needed for testing extraction. Status: Open – Non-blocking.
- **Security testing** — Stub auth means no penetration testing of auth, but tenant isolation logic must be tested. Status: Open – Non-blocking.
- **Regression testing** — Not stated. Status: Open – Non-blocking.
- **Accessibility testing** — Not stated. Status: Open – Non-blocking.
- **Acceptance authority** — Not named. Who signs off? Status: Open – Blocking (QA).

## Delivery, Release and Deployment Requirements

- **Deployment method** — No Docker. Application must run directly on host. How deployment happens (script, package, manual) is not stated. Status: Open – Blocking (DevOps).
- **CI/CD** — Not stated. Status: Open – Non-blocking.
- **Release approval** — Not stated. Status: Open – Blocking (QA).
- **Rollback strategy** — Not stated. Status: Open – Non-blocking.
- **Database migration** — Not stated. Status: Open – Non-blocking.
- **Health checks** — Not stated. Status: Open – Non-blocking.
- **Maintenance windows** — Not stated. Status: Open – Non-blocking.

## Migration and Rollout Requirements

Not Applicable — this is a greenfield initiative. No existing system to migrate from.

## Operations and Support Requirements

- **Service owner** — Not named. Status: Open – Blocking (Operations).
- **Support model / hours** — Not stated. Status: Open – Non-blocking.
- **SLOs / SLAs** — Not stated. Status: Open – Non-blocking.
- **Monitoring and alerting** — Not stated. Status: Open – Non-blocking.
- **Runbooks** — Not stated. Status: Open – Non-blocking.
- **Backup and restore** — Not stated. Status: Open – Non-blocking.
- **Log retention** — Not stated. Status: Open – Non-blocking.
- **Certificate / secret renewal** — Not stated. Status: Open – Non-blocking.

## Traceability Matrix

| Requirement ID | Source | Stakeholder / Owner | Acceptance Criterion | Validation Method | Status |
| --- | --- | --- | --- | --- | --- |
| FR-001 | §4 Need 1 | Tenant Admin, Tenant User | Cross-tenant query returns no results | Automated test: RS-002 | Confirmed |
| FR-002 | §4 Need 2 | Tenant Admin | Admin selects types; system extracts only those | Automated test: RS-001 | Confirmed |
| FR-003 | §4 Need 3 | Tenant User | 12 MB TXT refused; 5 MB PDF accepted | Automated test at upload endpoint | Confirmed |
| FR-004 | §4 Need 3 | Tenant User | Document list shows status per document | UI/API verification | Confirmed |
| FR-005 | §4 Need 4 | Tenant User | Entities appear after upload without trigger | Automated test: RS-001 | Confirmed |
| FR-006 | §4 Need 4 | Tenant User | All six entity attributes present in result | Automated test on entity record | Confirmed |
| FR-007 | §4 Need 5 | Tenant User | Entity marked correct/wrong/corrected; both values visible | UI/API verification | Confirmed |
| FR-008 | §4 Need 5 | Tenant User | Correction record has original, corrected, user, timestamp | Automated test: RS-003 | Confirmed |
| FR-009 | §5 Constraints | Operations | Entity traceable to document, model, timestamp | Query verification | Confirmed |
| FR-010 | §5 Constraints | — | Header-based auth returns correct tenant data | Automated test | Confirmed |
| FR-011 | §6 Delivery Constraints | — | Capability count ≤ 4 | Decomposition review | Confirmed |

## Decision Register

| ID | Decision Required | Context and Constraints | Options | Recommendation | Owner | Decision Deadline | Status | Downstream Impact |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DEC-001 | Backend technology stack | No constraint stated; must support NER model integration, SQLite, file upload | Python (FastAPI/Flask), Node.js, other | Python — native NER ecosystem (transformers, spaCy) | Architect | Before design | Open – Non-blocking | Architecture, Development |
| DEC-002 | Frontend approach | Minimal single page or API only | Single HTML page with JS, API-only with Postman/curl, lightweight framework | Single HTML page — meets minimal requirement with zero build tooling | Architect | Before design | Open – Non-blocking | UI/UX, Development |
| DEC-003 | Model runtime framework | `dslim/bert-base-NER` must be used as-is | Hugging Face transformers, ONNX runtime, spaCy | Hugging Face transformers — native format for model | Architect | Before design | Open – Non-blocking | Architecture, Integration |
| DEC-004 | Document processing mechanism | Extraction runs automatically after upload | In-process background thread, task queue, synchronous | In-process background thread — simplest, fits host-only constraint | Architect | Before design | Open – Non-blocking | Architecture, Development |
| DEC-005 | Production deployment method | No Docker, run on host directly | Manual process start, systemd service, supervisor | systemd service — standard Linux, restart on failure | DevOps | Before deployment | Open – Blocking (DevOps) | Deployment, Operations |
| DEC-006 | Production hosting | Where the host machine lives | Internal server, cloud VM, customer premises | Internal server — lowest cost, simplest | DevOps | Before deployment | Open – Blocking (DevOps) | Infrastructure, Security |

## Assumption Register

| ID | Assumption | Reason | Validation Owner | Validation Deadline | Impact if Incorrect |
| --- | --- | --- | --- | --- | --- |
| ASM-001 | SQLite is suitable for expected data volume and concurrency | Source mentions "embedded database such as SQLite" | Architect | Before design | If volume or concurrency exceeds SQLite limits, database change needed |
| ASM-002 | `dslim/bert-base-NER` model accuracy is acceptable for production use | Source states "first release uses" it "as it is" | Product Owner | Before go-live | If accuracy unacceptable, model tuning becomes scope (currently out of scope) |
| ASM-003 | The pretrained model runs within 30 seconds on available hardware for a 10-page document | Source sets 30-second target | Architect | Before build | Hardware may be insufficient; may need GPU or model optimisation |
| ASM-004 | Stub authentication is acceptable for the intended initial users | Source says "real sign-in is out of scope" | Product Owner | Before go-live | If real users need real auth, scope changes |
| ASM-005 | Documents (contracts, letters, reports) are text documents in English | Model `bert-base-NER` is English-trained; no language constraint stated | Product Owner | Before build | Non-English documents will produce poor results |
| ASM-006 | A "typical 10-page document" is approximately 50-100 KB of text | Industry estimate for single-spaced text | Architect | Before build | If documents are much larger, 30-second target may be missed |
| ASM-007 | The development machine has sufficient CPU/RAM for model inference | No hardware constraints stated | DevOps | Before build | Model loading or inference may fail or exceed time target |

## Dependency Register

| ID | Dependency | Type | Owner | Needed By | Status | Impact if Unavailable |
| --- | --- | --- | --- | --- | --- | --- |
| DEP-001 | `dslim/bert-base-NER` model from Hugging Face | External third-party | Hugging Face | Before build (extraction capability) | Confirmed | Cannot perform entity extraction without model |
| DEP-002 | Python runtime (or equivalent NER framework runtime) | External third-party | — | Before build | Assumed | Cannot run NER inference |
| DEP-003 | NER model framework (e.g., transformers library) | External third-party | — | Before build | Assumed | Cannot load or run pretrained model |
| DEP-004 | PDF text extraction library | External third-party | — | Before build | Assumed | Cannot process PDF documents |
| DEP-005 | Host machine with sufficient resources for model inference | Infrastructure | DevOps | Before build | Open – Blocking (DevOps) | Model cannot load or inference too slow |
| DEP-006 | SQLite library/binding for chosen backend | External third-party | — | Before build | Assumed | Cannot store or query data |

## Risk Register

| ID | Risk | Likelihood | Impact | Mitigation | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- |
| RSK-001 | Model accuracy insufficient for customer documents (low precision/recall on domain-specific entities) | Medium | High — core value proposition undermined | Validate with sample documents early; plan for future fine-tuning as out-of-scope successor | Product Owner | Open |
| RSK-002 | Stub authentication is used by unintended users (no real auth) | Medium | High — data exposure to unauthorised users | Limit deployment to controlled network; treat as dev/demo only until real auth scope | DevOps, Security | Open |
| RSK-003 | Tenant isolation bug: `tenant_id` missing from a query, leaking cross-tenant data | Low | Critical — data breach | Automated tests for every query path; code review focus on tenant filtering | Architect, QA | Open |
| RSK-004 | 30-second extraction target missed on available hardware | Medium | Medium — SLA violation, poor UX | Benchmark early; consider model quantisation or smaller variant | Architect | Open |
| RSK-005 | SQLite concurrent write contention under multi-user load | Low | Medium — data corruption or blocked writes | Test with concurrent uploads; use WAL mode; consider serialisation | Architect | Open |
| RSK-006 | Hugging Face model availability changes (model removed, API changes) | Low | High — core functionality broken | Download and cache model locally; version pin | Architect | Open |
| RSK-007 | No Docker means deployment automation is limited | High | Medium — manual deployment, inconsistent environments | Scripted deployment; clear runbook | DevOps | Open |
| RSK-008 | Document files contain confidential/PII data with no encryption at rest | Medium | High — regulatory exposure | Confirm data classification; consider encryption even in simple deployment | Security | Open |
| RSK-009 | No backup strategy for SQLite file | Medium | High — data loss on hardware failure | Simple file backup (cron, rsync) | DevOps | Open |

## Open Questions

### Blocking

1. **Data classification and sensitivity** — Customer documents (contracts, letters, reports) likely contain confidential or regulated data. No classification is stated. This blocks the Security workstream from determining required controls (encryption, access audit, retention, residency). *Blocks: Security, QA.*

2. **PII handling policy** — Extracted entities include person names, organisation names and locations. No privacy impact assessment or data handling policy is referenced. This blocks Security from confirming compliance obligations. *Blocks: Security, QA.*

3. **Acceptance authority** — No approver or sign-off authority is named. Who decides the system is ready for release? This blocks QA from defining formal acceptance. *Blocks: QA.*

4. **Production deployment method** — With Docker unavailable, how the application is deployed to production is not stated. This blocks DevOps from preparing the deployment pipeline. *Blocks: DevOps.*

5. **Production hosting** — Where the production host machine is located is not stated. This blocks DevOps and Security from planning network, access and infrastructure. *Blocks: DevOps, Security.*

6. **Model runtime framework** — Which framework loads and runs `dslim/bert-base-NER` is not stated (transformers, ONNX, spaCy, etc.). This blocks the Architect from designing the extraction integration. *Blocks: Architecture.*

7. **Service owner** — No service owner is named for operational responsibility. This blocks Operations from planning monitoring, support and incident response. *Blocks: Operations.*

8. **Host machine availability** — A host machine with sufficient CPU/RAM for model inference is needed but its availability is not confirmed. This blocks the build stage. *Blocks: DevOps (infrastructure).*

### Non-blocking

1. **Backend technology** — No language or framework is mandated. Architect may choose. *Owner: Architect. Target stage: Design.*
2. **Frontend approach** — Single page or API only; Architect may choose. *Owner: Architect. Target stage: Design.*
3. **Deadlines and budget** — Not stated. *Owner: Product Owner. Target stage: Planning.*
4. **Concurrent user count** — Not stated. *Owner: Product Owner. Target stage: Design.*
5. **Tenant count** — Not stated. *Owner: Product Owner. Target stage: Design.*
6. **Data retention policy** — Not stated. *Owner: Product Owner / Legal. Target stage: Design.*
7. **Test data strategy** — Sample documents for testing not identified. *Owner: QA. Target stage: Testing.*
8. **Test environment** — Whether a separate test environment exists. *Owner: DevOps. Target stage: Testing.*
9. **Accessibility target** — Not stated. *Owner: Product Owner. Target stage: Design.*
10. **CI/CD pipeline** — Not stated. *Owner: DevOps. Target stage: DevOps.*
11. **Monitoring and alerting** — Not stated. *Owner: DevOps. Target stage: Operations.*
12. **Backup and restore** — Not stated. *Owner: DevOps. Target stage: Operations.*
13. **Coding standards** — Not stated. *Owner: Architect. Target stage: Design.*
14. **Rollback strategy** — Not stated. *Owner: DevOps. Target stage: DevOps.*

## Readiness Assessment

**Overall rating: Conditionally Ready**

Architecture can begin against the recorded assumptions and confirmed requirements. However, eight blocking questions remain that must be resolved before implementation and testing can proceed safely. The blocking items span Security, QA, DevOps, Architecture and Operations — all critical workstreams.

| Workstream | Ready / Conditional / Blocked | Evidence | Remaining gap | Owner |
| --- | --- | --- | --- | --- |
| Product / Business | Conditional | Business objective, users, success criteria, scope all confirmed | Deadline and budget not stated | Product Owner |
| UX | Conditional | Minimal UI constraint confirmed; single page or API | Accessibility target, supported browsers not stated | Product Owner |
| Architecture | Conditional | Architecture drivers, constraints, NFR targets established | Model runtime framework not specified | Architect |
| Data | Conditional | Entities, database type (SQLite), tenant isolation confirmed | Data volume, retention policy, backup not stated | Architect, Product Owner |
| Security | **Blocked** | Tenant isolation, stub auth, audit trail confirmed | Data classification, PII policy, encryption not stated | Product Owner, Security |
| Development | Conditional | Functional requirements, business rules, scope confirmed | Coding standards, backend/frontend not stated | Architect |
| QA | **Blocked** | Success criteria mapped to reference scenarios | Acceptance authority, test data strategy not stated | Product Owner |
| Infrastructure / DevOps | **Blocked** | No Docker constraint, embedded SQLite confirmed | Production deployment method, hosting, CI/CD not stated | DevOps |
| Migration | Ready | Not applicable (greenfield) | — | — |
| Operations | **Blocked** | Extraction traceability requirement confirmed | Service owner, SLOs, monitoring, support model not stated | Product Owner |

## Delivery Workstreams and Todo List

- **Business analysis** — Complete scope and stakeholder alignment; confirm deadline and budget.
- **UX** — Define minimal UI layout or confirm API-only approach; establish accessibility baseline.
- **Architecture** — Select backend stack, frontend approach, model runtime; design tenant isolation enforcement; design document processing flow.
- **Security** — Obtain data classification; define PII handling policy; assess encryption needs; review tenant isolation implementation.
- **Data** — Design SQLite schema from entity model; plan data retention and backup.
- **Development** — Implement capabilities in order: (1) project setup with data store and stub auth, (2) tenant configuration and document upload, (3) entity extraction, (4) entity review.
- **Testing** — Prepare test data (sample documents); build functional tests around reference scenarios; validate performance NFR; test tenant isolation.
- **DevOps** — Procure/confirm host machine; prepare deployment script; establish CI/CD (if any); define rollback.
- **Migration** — Not applicable (greenfield).
- **Operations** — Name service owner; define support hours; prepare monitoring and runbook; establish backup process.

## Handoff Contract

- **Product / BA** — functional baseline (11 FRs), 3 reference scenarios, 9 business rules, scope (in/out/future), acceptance criteria, user journeys.
- **UX** — 2 personas (Tenant Admin, Tenant User), interface constraint (single page or API), 2 user journeys, experience constraints (minimal, no separate screens).
- **Architecture** — 10 architecture-driving requirements, quality attributes (30-second extraction, tenant isolation), technology constraints table (3 mandated, 4 open), decision register (6 decisions), integration dependency (model), data and entity model.
- **Security** — 4 confirmed security requirements (SEC-001, 002, 003, 006-009), 2 open security requirements (SEC-004, 005 — data classification, PII), 4 risks (RSK-002, 003, 008, 009), 2 blocking questions (classification, PII policy).
- **Developer** — 11 confirmed functional requirements with acceptance criteria, 9 business rules, 2 user journeys, stub auth spec, tenant isolation pattern, capability limit (4), engineering constraints (no Docker, SQLite, minimal UI).
- **QA** — 3 reference scenarios with traceable acceptance criteria, 3 confirmed NFRs (performance, file size, traceability), 2 blocking questions (acceptance authority, test data), testing strategy outline.
- **DevOps** — 4 blocking questions (deployment method, hosting, host machine, CI/CD), no-Docker constraint, embedded SQLite, 3 infrastructure risks (RSK-007, 009), operational dependency register.
- **Operations** — 7 blocking questions (service owner, SLOs, monitoring, support, backup, log retention, certificate renewal), traceability requirement (FR-009), 2 operational risks (RSK-005, 009).
