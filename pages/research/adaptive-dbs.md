---
title: Adaptive Deep Brain Stimulation
description: Subthalamic recordings, evoked resonant neural activity, and tools for intraoperative DBS data at UAB.
nav: research
class: topic-page
---

::: entry
2026 – present

**Walker Lab, UAB Neurology**\
Dr. Harrison Walker · Planned dissertation laboratory

- Analysis of subthalamic nucleus recordings made during deep brain stimulation (DBS) surgery
- Signal processing and machine learning to characterize evoked resonant neural activity (ERNA)
- Neural signals for adaptive DBS and brain–computer interfaces
:::

## Closed-loop stimulation

<!-- figure:loop -->

In a closed-loop system, the controller uses a recorded neural signal to adjust stimulation. My work in the Walker Lab focuses on signal processing, including measurement of the response that follows a stimulation pulse.

## Software for DBS recordings

- [DBS recording inventory](/projects/dbs-recording-inventory/) catalogs leads, contacts, and signal streams.
- [clean_dbs](https://github.com/gthrash54/clean_dbs) loads and cleans intraoperative recordings across TDT and BrainVision surgical rigs (2,613 recordings from 371 patients across 26 cohorts on UAB's Cheaha cluster).
- [preprocess_dbs](https://github.com/gthrash54/preprocess_dbs) processes signals with MNE-Python.
- [analyze_dbs](https://github.com/gthrash54/analyze_dbs) measures evoked responses, including ERNA. In development.

## Related clinical research

<!-- pubs:compact Thrash.etal2026TherapeuticDeep -->

[Clinical neuromodulation](/research/neuromodulation/)

[All research](/research/) · [Research software](/research/#research-software)
