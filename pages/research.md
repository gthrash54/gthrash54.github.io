---
title: Research
description: Garrett W. Thrash studies evoked resonant neural activity (ERNA) and adaptive deep brain stimulation at UAB. His published work covers neuromodulation, neurosurgical outcomes, and access to care.
nav: research
class: research-index
---

My research spans two connected fronts: decoding intraoperative brain recordings for adaptive deep brain stimulation in Dr. Harrison Walker’s lab, and clinical outcomes and policy research expanding access to neurosurgical care.

## Research Areas

```{=html}
<div class="areas research-areas">
  <a href="/research/adaptive-dbs/" class="area area-wide" id="adaptive-dbs">
    <div class="area-detail">
      <span class="eyebrow">Walker Lab · UAB Neurology · Planned PhD Lab</span>
      <strong>Adaptive deep brain stimulation</strong>
      <span>Signal processing and machine learning on intraoperative subthalamic nucleus recordings, including evoked resonant neural activity (ERNA), for closed-loop DBS and brain–computer interfaces.</span>
    </div>
  </a>
  <a href="/research/neuromodulation/" class="area" id="neuromodulation">
    <div class="area-detail">
      <span class="eyebrow">Holland Lab · UAB Neurosurgery</span>
      <strong>Clinical neuromodulation</strong>
      <span>Meta-analyses and clinical studies of deep brain and spinal cord stimulation for restless legs syndrome and drug-resistant hypertension.</span>
    </div>
  </a>
  <a href="/research/neurosurgical-outcomes/" class="area" id="neurosurgery">
    <div class="area-detail">
      <span class="eyebrow">Multicenter &amp; Pediatric Registries</span>
      <strong>Neurosurgical outcomes</strong>
      <span>Registry studies and systematic reviews covering middle meningeal artery embolization, pediatric cerebrovascular disease, and socioeconomic disparities.</span>
    </div>
  </a>
  <a href="/research/global-neurosurgery/" class="area" id="equity">
    <div class="area-detail">
      <span class="eyebrow">Mission:Brain Foundation</span>
      <strong>Global neurosurgery</strong>
      <span>Scoping reviews of national surgical policy and NGO capacity, paired with international research mentorship.</span>
    </div>
  </a>
  <a href="/research/health-policy/" class="area" id="health-policy">
    <div class="area-detail">
      <span class="eyebrow">Children’s of Alabama</span>
      <strong>Health policy</strong>
      <span>Advocacy and public health research supporting Alabama House Bill 384 for folic acid fortification of corn masa flour.</span>
    </div>
  </a>
</div>
```

[Browse publications](/publications/)

## Research Software {#research-software}

### Intraoperative DBS Recordings {#tools}

::: entry
Cleaning

**[clean_dbs](https://github.com/gthrash54/clean_dbs)**\
Loads and cleans intraoperative DBS recordings across TDT and BrainVision surgical rigs in Python. Processed 2,613 recordings from 371 patients across 26 cohorts on UAB’s Cheaha cluster with SLURM job arrays.
:::

::: entry
Preprocessing

**[preprocess_dbs](https://github.com/gthrash54/preprocess_dbs)**\
Signal preprocessing with MNE-Python, translating the Walker Lab’s MATLAB ERNA preprocessing pipeline into Python.
:::

::: entry
Analysis

**[analyze_dbs](https://github.com/gthrash54/analyze_dbs)** *(in development)*\
Measurement of stimulation-evoked responses, including ERNA, translating the lab’s MATLAB measures into Python.
:::

### Additional Tools

::: entry
Infrastructure

**[Personal AI Infrastructure](/projects/ai-infrastructure/)**\
Scheduled agents, literature and funding pipelines, automated paper filing, grading pilots, and MATLAB-to-Python verification tools (91 passing tests).
:::

::: entry
Benchmark

**[NeuroEval](/projects/neuroeval/)**\
Benchmark testing whether a coding agent can recover a known neural signal from a flawed electrophysiology pipeline.
:::

::: entry
Data staging

**[DBS recording inventory](/projects/dbs-recording-inventory/)**\
Checks recording files, catalogs leads, contacts, and signal streams, and writes de-identified derivatives.
:::

::: entry
Evidence synthesis

**[Evidence screening](/projects/ai-evidence-screening/)**\
Hybrid human and AI title-and-abstract screening for systematic and scoping reviews (10,642 records).
:::

::: entry
Meeting notes

**[znote](https://github.com/gthrash54/zoom-notetaker)**\
Local meeting assistant turning Zoom recordings and transcripts into verified Obsidian notes and automated recap filings (1,199 tests).
:::

::: entry
Policy

**Policy Redline**\
Claude skill identifying policy changes affecting institutional bylaws and generating tracked Word revisions, adopted by UAB Heersink School of Medicine staff (97.6% recall, 97.7% precision across 17 held-out cases).
:::

::: entry
Visualization

**[Neural Ridge](https://github.com/gthrash54/neural-ridge)**\
Seamless 30-second 4K animated wallpaper visualizing 120 synthetic neural response traces, including stimulation artifacts and damped oscillations.
:::

::: entry
Editor themes

**Carbon Calm**\
Five VS Code themes with automated validation of syntax highlighting, color separation, and contrast ratios across 78 tests.
:::
