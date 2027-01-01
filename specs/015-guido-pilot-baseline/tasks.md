# Tasks: 015-guido-pilot-baseline

**Input**: Design documents from `specs/015-guido-pilot-baseline/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `quickstart.md`

**Tests**: No product or pilot execution is requested. Validation is documentary and checks package ordering/traceability only.

## Phase 1: Setup

**Purpose**: No project initialization is required; the change is confined to this Spec Kit package.

## Phase 2: Foundational

**Purpose**: Establish provenance and state labels before drawing conclusions from the baseline.

- [x] T001 Record source revisions, reported audit hash, CI provenance, and explicit evidence limits in `specs/015-guido-pilot-baseline/evidence.md`; use `data-model.md` fields `Observación.claim`, `Observación.source`, `Observación.observed_at`, `Observación.scope`, `Observación.status`, and `Observación.limits` (FR-002, SC-002).

## Phase 3: User Story 1 - Revisar una base auditable (Priority: P1)

**Goal**: Make the two 011 namespaces and all evidence gaps unambiguous without rewriting historical records.

**Independent Test**: A reviewer traces every package-local requirement reference and distinguishes the PR head from main using the evidence and discrepancy records.

- [x] T002 [P] [US1] Document package-qualified identifier collisions and evidence discrepancies in `specs/015-guido-pilot-baseline/DUDAS.md`, identifying `Obligación.package` and `Obligación.identifier` per `data-model.md` (FR-001, SC-001).
- [x] T003 [US1] Add a package-qualified obligation-to-evidence crosswalk and NOT_EVALUATED/NOT_TESTED states to `specs/015-guido-pilot-baseline/evidence.md`, using `Obligación.evidence` and `Obligación.status` per `data-model.md` (FR-003, FR-007, SC-003).

## Phase 4: User Story 2 - Preparar una comparación controlada (Priority: P2)

**Goal**: Specify the pre-execution freeze, arms, controls, outcomes, and authorization gate without starting a real experiment.

**Independent Test**: A reviewer checks that all parameters are identified as fixed or unresolved before execution, and that no real trial can begin without separate human authorization.

- [x] T004 [P] [US2] Document the three-arm comparison protocol, controls, counterbalancing, `k`, stop rules, denominators, metrics, and authorization gates in `specs/015-guido-pilot-baseline/protocol.md`, using `Ejecución comparativa futura.arm`, `Ejecución comparativa futura.manifest_hashes`, `Ejecución comparativa futura.controls`, `Ejecución comparativa futura.k_and_stops`, and `Ejecución comparativa futura.outcomes` per `data-model.md` (FR-004, FR-005, FR-006, FR-008, SC-004).

## Phase 5: User Story 3 - Seguir obligaciones y límites (Priority: P3)

**Goal**: Provide a repeatable document-only review that preserves open gaps and protects heldout information.

**Independent Test**: A reviewer can apply the checklist without running product code, opening evaluator suites, or exposing reserved cases.

- [x] T005 [US3] Align the document-only review steps and expected unresolved states in `specs/015-guido-pilot-baseline/quickstart.md` (FR-007, FR-008, SC-003, SC-005).

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Verify the documentary package and its boundaries.

- [x] T006 Review all package references, required IDs, and no-execution statements across `specs/015-guido-pilot-baseline/` (FR-001, FR-002, FR-003, FR-004, FR-005, FR-006, FR-007, FR-008, SC-001, SC-002, SC-003, SC-004, SC-005).
- [x] T007 Run `python3 harness/check_change.py <base> <head>` for the committed package range and record the outcome in `specs/015-guido-pilot-baseline/evidence.md` (FR-002, SC-002).

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No work required.
- **Foundational (Phase 2)**: T001 establishes the provenance needed by all stories.
- **User Stories (Phase 3+)**: Depend on T001. T002 and T004 edit different documents and can proceed in parallel; T003 depends on the namespace mapping in T002.
- **Polish (Phase 6)**: Depends on T002–T005.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T001; T003 uses the crosswalk from T002.
- **User Story 2 (P2)**: Starts after T001; protocol can proceed independently of US1.
- **User Story 3 (P3)**: Starts after T001; quickstart reflects the evidence and protocol from US1/US2.

### Parallel Opportunities

- T002 [US1] and T004 [US2] touch separate files and can proceed in parallel after T001.

## Implementation Strategy

### MVP First

Complete T001–T003 to deliver the auditable baseline and namespace crosswalk. This MVP is documentary only and does not close the historical acceptance gaps.

### Incremental Delivery

After the baseline, add the future-trial protocol (T004), then the reviewer checklist and final consistency check (T005–T007). No deployment or real trial is part of delivery.

## Notes

- Tasks are documentation-only; no evaluator or app tests are scheduled.
- Any unresolved input remains explicit rather than receiving an invented value.
- The harness checker validates order and trace hygiene, not the correctness of the claims.
