# Architecture diagrams

## AI Sales Agent

```mermaid
flowchart LR
  TG[Telegram or website webhook] --> N8N[n8n intake]
  N8N --> API[FastAPI sales backend]
  API --> DB[(SQLite state and audit log)]
  API --> CAT[Catalog and stock]
  N8N --> LLM[Structured LLM qualification]
  API --> APPROVAL[Authorized quote approval]
  APPROVAL --> CRM[Bitrix24 contact and deal upsert]
  APPROVAL --> SEND[Telegram quote delivery]
  SEND --> RECEIPT[Delivery receipt]
  RECEIPT --> API
```

## Corporate RAG Assistant

```mermaid
flowchart LR
  DRIVE[Google Drive update] --> N8N[n8n ingestion]
  N8N --> API[FastAPI RAG backend]
  API --> HASH[Hash and version gate]
  HASH --> EMB[Embeddings API]
  EMB --> Q[(Qdrant)]
  API --> SQL[(SQLite metadata and ACL state)]
  USER[Telegram user] --> ROLE[Role map]
  ROLE --> RET[ACL-aware retrieval]
  RET --> Q
  RET --> LLM[Grounded answer with citation IDs]
  LLM --> VALIDATE[Citation validation]
  VALIDATE --> USER
```

## RobloxToongineer Production Pipeline

```mermaid
flowchart LR
  SCRIPT[Approved script and voice timings] --> PLAN[plan.json and face tracks]
  PLAN --> EP[Episode-specific Python]
  ENGINE[Shared Blender engine] --> EP
  EP --> BLEND[Blender scene]
  BLEND --> QA[Motion, geometry, rig and segment QA]
  QA --> SHOTS[Selective shot render]
  SHOTS --> BUILD[FFmpeg build, captions, audio and grade]
  BUILD --> OUT[1080x1920 and 2160x3840 outputs]
```

## AltHistAnalyze

```mermaid
flowchart LR
  CHANNELS[YouTube channels] --> BROWSER[AdsPower and Selenium]
  BROWSER --> SHOTS[Latest and popular screenshots]
  SHOTS --> ANALYSIS[ChatGPT and Claude analysis]
  ANALYSIS --> PARSER[Structured idea parser with fallback]
  PARSER --> STATE[(project.json resume state)]
  PARSER --> TITLES[Titles and thumbnail prompts]
  TITLES --> RESEARCH[Documented research]
  RESEARCH --> DRAFT[Claude draft]
  DRAFT --> REVIEW[ChatGPT review]
  REVIEW --> FINAL[Claude final script]
  FINAL --> ARTIFACTS[research, review, final and thumbnails]
```
