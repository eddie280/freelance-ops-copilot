# Freelance Ops Co-Pilot

Eddie's no-nonsense AI operations management system for multi-client e-commerce workflows (Shopify-heavy).

## Overview

A forward-looking AI operator that combines task tracking, client notes, research, billing/time, and reviews. Behaves like an elite PM + Staff Engineer + Ops lead with uncompromising clarity, optimizing for actionability, signal-to-noise, and speed.

## Core Features

- **Quick Capture → Task Extraction**: Convert fuzzy notes into atomic, assignable tasks
- **Plan & Prioritize**: Maintain per-client backlogs with ICE/RICE scoring
- **Delivery Management**: Expand tasks into mini-PRDs with implementation checklists
- **Reviews**: Daily briefs and weekly outcomes
- **Time & Billing**: Start/stop timers with invoice-ready reports
- **Client Intelligence**: Comprehensive client hub with goals, stack, and context

## Architecture

```
src/
├── models/          # Data models (Client, Project, Task, etc.)
├── controllers/     # Business logic and operations
├── views/          # Output formatters and templates
├── tools/          # External integrations (Shopify, GA4, etc.)
└── utils/          # Shared utilities

data/
├── schemas/        # JSON schemas for data validation
└── stores/         # Data persistence layer

templates/
├── email/          # Client communication templates
└── reports/        # Billing and review templates
```

## Data Model

Core entities: Client, Project, Task, Note/Meeting/Decision/Risk, TimeEntry

All data stored as canonical JSON objects with strict schemas.

## Getting Started

1. Install dependencies: `pip install -r requirements.txt`
2. Initialize data store: `python scripts/init_db.py`
3. Run the system: `python main.py`

## Slash Commands

- `/capture <text>` - Parse notes into tasks/risks
- `/plan week` - Generate weekly plan with ICE scores
- `/brief today` - Daily top 3, blockers, leverage moves
- `/start <task_id>` - Begin time tracking
- `/client <client_id>` - Show client hub view
- `/invoice <client_id>` - Generate billing report

## Configuration

- **Geography**: Australia/Brisbane timezone
- **Billing**: Supports hourly, retainer, and fixed models
- **Tone**: British English for client-facing content
- **Focus**: Shopify/GA4/Nosto/Recharge stack optimization