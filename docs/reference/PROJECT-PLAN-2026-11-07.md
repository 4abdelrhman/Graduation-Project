# Patient Fall Detection & Behavior Analytics - Project Plan

> **Archived reference — superseded, not authoritative.**
>
> This is the earlier project plan (V1, "Subject to change"), kept for history. It was
> written before the proposal was submitted and it **disagrees with the official
> documents** in several places — most visibly it assumes TensorFlow, a single alert,
> and a React/Next.js dashboard, while `PFD_Proposal.pdf` specifies PyTorch, two alerts,
> and a FastAPI backend.
>
> **Where this file and the PDFs disagree, the PDFs win.** See `PLAN.md` at the
> repository root for the binding decisions and `docs/ASSUMPTIONS.md` for the open
> questions. Do not implement from this file.

**Version:** V1 (Subject to change)

---

## Overview

**Goal:** Build a general-purpose fall detection and behavior analytics system for elderly care using public datasets, culminating in a working prototype + thesis.

**Team Size:** 6 people (Software/CS background)

**Timeline:** 2 semesters (~32 weeks total)

**Data Strategy:** Public datasets (UR Fall, SisFall, UP-Fall) - No hardware

---

## What Are We Building?

```
┌─────────────────────────────────────────────────────────────────┐
│                      THE SYSTEM                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   [Sensor Data] ──► [ML Model] ──► [Fall Detected?]            │
│        │                              │                          │
│        │                              ▼                          │
│        │                     [Alert Caregiver]                   │
│        │                              │                          │
│        ▼                              ▼                          │
│   [Behavior Analytics] ──► [Web Dashboard] ──► [Caregiver]     │
│                             (React/Next.js)                      │
└─────────────────────────────────────────────────────────────────┘
```

**React/Next.js is for:** The **Web Dashboard** - the control center where caregivers monitor patients, view alerts, see analytics, and manage patient profiles.

---

## Team Roles (TBD - Will assign later)

| Role | Focus Area | Status |
|------|------------|--------|
| **ML Lead** | Fall detection model, TensorFlow, edge inference | TBD |
| **ML Engineer** | Behavior analytics, anomaly detection | TBD |
| **Backend Lead** | API architecture, authentication | TBD |
| **Backend Engineer** | Data pipeline, database, real-time | TBD |
| **Frontend Lead** | Web dashboard (React/Next.js) | TBD |
| **Full-stack** | Integration, DevOps, mobile (future) | TBD |

---

## Semester 1: Foundation & Core ML (16 weeks)

### Phase 1: Research & Setup (Weeks 1-3)

| Task | Owner | Deliverable |
|------|-------|-------------|
| Literature review on fall detection methods | All | Literature Review Doc |
| Analyze public datasets (UR Fall, SisFall, UP-Fall) | ML Team | Dataset Analysis Report |
| Set up development environment | Backend | Git repos, CI/CD pipeline |
| Define data schema and API contracts | Backend + Frontend | API Documentation |
| Create project management setup | TBD | Jira/Trello board |

### Phase 2: Data Pipeline & Preprocessing (Weeks 4-6)

| Task | Owner | Deliverable |
|------|-------|-------------|
| Download and organize public datasets | ML Lead | Raw data storage |
| Build data preprocessing pipeline | Backend + ML | Clean, normalized data |
| Implement data augmentation techniques | ML Lead | Augmented training data |
| Set up time-series database (InfluxDB) | Backend | Database schema + ingestion |

### Phase 3: ML Model Development (Weeks 7-11)

| Task | Owner | Deliverable |
|------|-------|-------------|
| Implement baseline models (SVM, Random Forest) | ML Lead | Baseline performance metrics |
| Develop LSTM/CNN fall detection model (TensorFlow) | ML Lead | Trained fall detection model |
| Build behavior classification model | ML Engineer | Activity recognition model |
| Model evaluation and hyperparameter tuning | ML Team | Model comparison report |

### Phase 4: Prototype & Integration (Weeks 12-16)

| Task | Owner | Deliverable |
|------|-------|-------------|
| Build REST API for model inference | Backend Lead | Working API endpoints |
| Create basic web dashboard (React/Next.js) | Frontend | MVP dashboard |
| Implement real-time data streaming | Backend | WebSocket setup |
| End-to-end integration testing | All | Working prototype |
| Semester 1 presentation prep | All | Demo + slides |

---

## How 6 People Work Together (Phase by Phase)

The golden rule: **6 people, but only 2-3 should ever be blocked on the same thing.** Each phase below shows exactly who does what in parallel.

### Phase 0-1: Setup & Research (Weeks 1-3)

| Person | Role | What They Do |
|--------|------|--------------|
| P1 | ML Lead | Reads fall detection papers, compares model approaches |
| P2 | ML | Reads activity recognition papers |
| P3 | Backend | Sets up Git repo, Docker environment, CI/CD |
| P4 | Backend | Compares databases (InfluxDB vs Timescale) |
| P5 | Frontend | Research dashboard designs, picks chart library |
| P6 | Full-stack | Creates Jira board, defines API contract template |

### Phase 2: Data Pipeline (Weeks 4-6)

| Person | Role | What They Do |
|--------|------|--------------|
| P1 | ML Lead | Downloads datasets, explores data format |
| P2 | ML | Writes preprocessing/cleaning scripts |
| P3 | Backend | Builds data ingestion API (receives sensor data) |
| P4 | Backend | Sets up InfluxDB schema + storage scripts |
| P5 | Frontend | Builds a mock dashboard UI (fake data for now) |
| P6 | Full-stack | Writes the **simulator/playback script** (feeds data like a sensor) |

### Phase 3: ML Models (Weeks 7-11) — THE BUSY PHASE

| Person | Role | What They Do |
|--------|------|--------------|
| P1 | ML Lead | Builds fall detection model (LSTM/CNN) |
| P2 | ML | Builds activity recognition model (parallel, different model) |
| P3 | Backend | Builds inference API: receives sensor data → model → result |
| P4 | Backend | Builds alert service + database integration |
| P5 | Frontend | Connects dashboard to API, shows detection results |
| P6 | Full-stack | Ties simulator → API → dashboard end-to-end |

### Phase 4: Prototype Integration (Weeks 12-16)

| Person | Role | What They Do |
|--------|------|--------------|
| P1 | ML Lead | Improves model accuracy, reduces false positives |
| P2 | ML | Adds fall risk scoring prototype |
| P3 | Backend | Authentication + user roles (caregiver/admin/family) |
| P4 | Backend | Real-time WebSocket streaming |
| P5 | Frontend | Final MVP dashboard + visualizations |
| P6 | Full-stack | Demo setup, test script, Semester-1 slide deck |

### Phase 5-6: Advanced Features (Weeks 17-25)

| Person | Role | What They Do |
|--------|------|--------------|
| P1 | ML Lead | Model optimization, quantization, inference speed |
| P2 | ML | Gait analysis + anomaly detection module |
| P3 | Backend | Multi-patient support, alert escalation logic |
| P4 | Backend | Data analytics endpoints (trends, reports) |
| P5 | Frontend | Advanced charts, patient profiles, admin panel |
| P6 | Full-stack | Load/performance testing, deployments |

### Phase 7-8: Testing & Thesis (Weeks 26-32)

| Person | Role | What They Do |
|--------|------|--------------|
| P1 | ML Lead | Writes ML chapter of thesis |
| P2 | ML | Writes behavior analytics chapter + evaluates models |
| P3 | Backend | Final security audit + API documentation |
| P4 | Backend | Writes architecture/database chapter |
| P5 | Frontend | User manual + tests results, UI polish |
| P6 | Full-stack | Final integration test, deployment, defense slides |

---

## Semester 2: Full System & Polish (16 weeks)

### Phase 5: Advanced Features (Weeks 17-21)

| Task | Owner | Deliverable |
|------|-------|-------------|
| Implement fall risk prediction | ML Engineer | Predictive analytics |
| Add gait analysis module | ML Engineer | Walking pattern analysis |
| Multi-patient monitoring support | Backend | Scalable architecture |
| Advanced alert system (escalation, priority) | Backend | Alert management |

### Phase 6: Frontend & UX (Weeks 22-25)

| Task | Owner | Deliverable |
|------|-------|-------------|
| Complete web dashboard with all features | Frontend | Production-ready dashboard |
| Data visualization (charts, graphs, trends) | Frontend | Analytics visualizations |
| Responsive design for all screen sizes | Frontend | Cross-device support |
| User role management (Admin, Caregiver, Family) | Backend | Role-based access |

### Phase 7: Testing & Optimization (Weeks 26-29)

| Task | Owner | Deliverable |
|------|-------|-------------|
| Model performance optimization | ML Team | Optimized models |
| Load testing and scalability | Backend | Performance report |
| Security audit | Backend | Security documentation |
| User acceptance testing | All | Test results |

### Phase 8: Documentation & Thesis (Weeks 30-32)

| Task | Owner | Deliverable |
|------|-------|-------------|
| Technical documentation | All | System docs |
| API documentation | Backend | Swagger/OpenAPI |
| User manual | Frontend | End-user guide |
| Thesis writing | All | Complete thesis |
| Final presentation prep | All | Defense slides + demo |

---

## Technology Stack (V1)

### Backend
```
Framework:     Python FastAPI (async, fast, ML-friendly)
Database:      PostgreSQL (users/config) + InfluxDB (time-series sensor data)
Cache:         Redis (session, real-time data)
Real-time:     WebSocket (dashboard)
```

### ML/AI
```
Core:          Python 3.10+
ML Framework:  TensorFlow (primary) + TensorFlow Lite (edge)
Libraries:     scikit-learn, pandas, numpy, scipy
Visualization: matplotlib, seaborn
```

### Frontend (Web Dashboard)
```
Purpose:       Monitor patients, view alerts, see analytics
Framework:     React.js + Next.js
Styling:       Tailwind CSS
Charts:        Chart.js / Recharts
State:         Zustand
Real-time:     Socket.io client
```

### Mobile
```
Status:        TBD (not in initial scope)
Future:        Flutter or React Native
```

### Infrastructure
```
Container:     Docker + Docker Compose
CI/CD:         GitHub Actions
Version Ctrl:   Git + GitHub
```

---

## Demos / Testing Approach (DECIDED: Option A - Playback)

Since there is no hardware, testing & demo works by **replaying recorded dataset data** through the live system:

1. A **simulator script** reads dataset files line by line at real-time speed
2. Each chunk is sent to the backend (exactly like a sensor would)
3. The ML model analyzes it → dashboard updates live
4. When a fall occurs in the playback → patient turns red → alert fires

**Datasets are used for BOTH training AND demo replay.**

- Future option: live phone accelerometer data (nice-to-have for demo)

---

## Datasets to Use

### 1. UR Fall Detection Dataset
- **Type:** Accelerometer + Gyroscope
- **Samples:** ~70 fall scenarios + ADL
- **Use:** Primary training data for fall detection

### 2. SisFall Dataset
- **Type:** Accelerometer data (19 variables)
- **Samples:** 4,505 fall + 3,295 ADL sequences
- **Use:** Large-scale training, cross-validation

### 3. UP-Fall Detection Dataset
- **Type:** Multimodal (accelerometer, gyroscope, video)
- **Samples:** 11 subjects, 17 activities
- **Use:** Video-based validation, multimodal fusion

---

## Success Metrics

### ML Performance
- Fall Detection Accuracy: > 95%
- False Positive Rate: < 5%
- Inference Latency: < 100ms
- Recall (Sensitivity): > 98% (minimize missed falls)

### System Performance
- API Response Time: < 200ms
- Alert Delivery: < 2 seconds
- System Uptime: > 99%

### Academic
- Thesis Completion: On time
- Demo: Functional end-to-end system

---

## Milestones

| Milestone | Week | Deliverable |
|-----------|------|-------------|
| M1: Project Kickoff | Week 1 | Team formation, roles assigned |
| M2: Research Complete | Week 3 | Literature review, dataset selection |
| M3: Data Pipeline Ready | Week 6 | Preprocessing working, DB setup |
| M4: ML Baseline | Week 9 | First model results |
| M5: ML Models Complete | Week 11 | Trained models ready |
| M6: Prototype v1 | Week 16 | Working demo for semester 1 |
| M7: Advanced Features | Week 21 | Full feature set |
| M8: System Complete | Week 25 | All features integrated |
| M9: Testing Complete | Week 29 | Stable release |
| M10: Final Delivery | Week 32 | Thesis + demo + defense |

---

## Risk Management

| Risk | Impact | Mitigation |
|------|--------|------------|
| Dataset quality issues | High | Multiple datasets, data validation pipeline |
| Model underperformance | High | Start with baselines, iterate, ensemble methods |
| Integration complexity | Medium | Clear API contracts, regular integration meetings |
| Time constraints | Medium | MVP-first approach, feature prioritization |
| Team coordination | Medium | Weekly standups, clear task ownership |

---

# Final Demo Plan (Defense Day)

## Demo data prep (before defense day)
Pick specific recordings from the datasets and put them in a `demo_data/` folder:

```
demo_data/
├── normal_walk.csv      → shows "walking" on dashboard (no alert)
├── normal_sit.csv       → shows "sitting"
├── fall_case_01.csv     → FALL at second ~5 → alarm fires
├── fall_case_02.csv     → FALL at second ~3 → alarm fires
└── normal_walk_2.csv    → second "no false positive" proof
```

## Live demo flow (on defense day, all on laptop)
1. Open the dashboard → show patient list (green = active)
2. Click "Start Simulation" → simulator reads a normal file → "Patient 1 — Walking"
3. Switch to `fall_case_01.csv` → first seconds show normal movement
4. ≈5s in → fall happens → patient turns RED → alert card + notification
5. Click "Acknowledge" → demonstrates the caregiver response flow
6. Replay a normal file → show NO alert → proves low false positives
7. Open behavior analytics page → show the fall event in the activity timeline

Since recordings are pre-selected, the team knows exactly when each fall triggers — no surprises on demo day.

---

## Next Steps

1. **Week 1:** Set up Git repository
2. **Week 1:** Start literature review (all read 3-5 papers)
3. **Week 2:** Download datasets, explore data format
4. **Week 2:** Set up development environments
5. **Week 3:** Assign specific roles, begin Phase 1 tasks

---

**Version History:**
- V1: Initial plan (current) - Teams skills, roles, and tech stack TBD

---

*This plan is a living document - update as project evolves.*

(End of file - total 376 lines)
