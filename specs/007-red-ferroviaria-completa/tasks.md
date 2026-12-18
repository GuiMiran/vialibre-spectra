# Tasks: Red ferroviaria completa

**Input**: Design documents from `specs/007-red-ferroviaria-completa/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [ ] T001 Verify availability and license of official Renfe GTFS data in `ensayo/scripts/`.
- [ ] T002 [P] Add a source manifest in `ensayo/scripts/` describing provider, date and version.
- [ ] T003 [P] Preserve the current 84-segment fallback in `ensayo/fixtures/` until the new network validates.

## Phase 2: Foundational

**Purpose**: Build the normalized network contract before UI work.

- [ ] T004 Create a GTFS-to-network conversion script in `ensayo/scripts/`.
- [ ] T005 [P] Normalize station coordinates and segment geometry into the existing `/api/red` contract.
- [ ] T006 Generate a versioned railway network fixture and source attribution.
- [ ] T007 [P] Implement strict `/api/red` validation for array shape, finite numbers and plane bounds.
- [ ] T008 Add a contract test that rejects invalid or undersized networks.

**Checkpoint**: A validated versioned network exists and invalid replacements fail safely.

## Phase 3: User Story 1 - Consultar la red ampliada (Priority: P1)

**Goal**: Display a materially larger railway network across Spain.

**Independent Test**: `/api/red` has at least 252 segments and shows several regions on the browser map.

- [ ] T009 [P] [US1] Add contract coverage for at least 252 valid segments in `test/railway-network.test.mjs`.
- [ ] T010 [P] [US1] Update `app/dev-server.js` to serve the versioned network instead of manual corridors.
- [ ] T011 [US1] Preserve the previous network when the new version fails validation in `app/app.js`.
- [ ] T012 [US1] Update attribution for Renfe GTFS and fallback limitations in `app/index.html` and `app/rodalies/index.html`.

**Checkpoint**: User Story 1 is independently verifiable in the desktop browser.

## Phase 4: User Story 2 - Mantener trenes sobre vías (Priority: P1)

**Goal**: Ensure every visible marker is associated with a railway segment.

**Independent Test**: 100% of visible markers are within 2 units of a segment and zero are outside the land polygon.

- [ ] T013 [P] [US2] Write a browser test for marker-to-segment association in `test/railway-network.test.mjs`.
- [ ] T014 [US2] Reuse the active `/api/red` segments for projection in `app/app.js`.
- [ ] T015 [US2] Hide markers that cannot resolve on the active network while keeping the instant snapshot intact.
- [ ] T016 [US2] Retest extrapolation, train selection and train route lines after projection changes.

**Checkpoint**: No marker is isolated or outside the active railway network.

## Phase 5: User Story 3 - Explicar procedencia (Priority: P2)

**Goal**: Communicate the source and limits of the geometry.

**Independent Test**: Source and license text are visible and no exact-route claim is made for simplified geometries.

- [ ] T017 [P] [US3] Add source metadata rendering to `app/index.html`.
- [ ] T018 [US3] Update attribution styles in `app/style.css` for a compact readable format.
- [ ] T019 [US3] Document fallback and incomplete coverage in `ensayo/fixtures/LEEME.md` or repository documentation.

## Phase 6: Polish

- [ ] T020 [P] Run HTTP contract checks for `/api/base`, `/api/red` and `/api/estado`.
- [ ] T021 [P] Run visual desktop and mobile checks at `http://localhost:4173`, covering Galicia, Asturias, Castilla y León, Castilla-La Mancha, Andalucía, Levante and Cataluña.
- [ ] T022 Run `python3 harness/check_change.py <base> <head>` and record evidence.
- [ ] T023 Add or update `evidence.md`, `TRAZA.md` and `DUDAS.md` for the feature.

## Dependencies

- T004-T008 block all user story implementation.
- US1 depends on the validated network.
- US2 depends on US1 so it reuses the active segment set.
- US3 can proceed after source metadata is known.

## Parallel Example

- T002 and T003 can run together.
- T005 and T007 can run together after T004.
- T009 and T012 can start once the network contract is defined.

## MVP

Implement through T016: an enlarged railway network with marker projection and safe fallback. T017-T023 add attribution, evidence and polish.
