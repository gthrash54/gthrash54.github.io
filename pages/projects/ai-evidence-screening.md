---
title: AI-Assisted Evidence Screening
description: How Garrett W. Thrash combines human review and AI to screen titles and abstracts for systematic and scoping reviews.
nav: research
---

::: entry
Status

In use
:::

::: entry
Role

I directed AI coding agents to build the screening pipeline.
:::

::: entry
Stack

Python, Claude Code agents, Covidence
:::

Hybrid human–AI screening for a scoping review of roughly 10,000 records.

- A language model votes on every record with a confidence and an exclusion code.
- High-confidence exclusions are removed only after both human reviewers validate a blinded random sample against a pre-declared error threshold.
- The model then serves as second reviewer on the retained set, with human adjudication of every disagreement.
- Designed to meet the 2025 Cochrane/Campbell/JBI/CEE position statement and the RAISE recommendations on AI in evidence synthesis.

[Research software](/research/#research-software)
