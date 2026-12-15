---
title: Research
description: Garrett W. Thrash studies evoked resonant neural activity (ERNA) and adaptive deep brain stimulation at UAB. His published work covers neuromodulation, neurosurgical outcomes, and access to care.
nav: research
---

## Adaptive Deep Brain Stimulation {#adaptive-dbs}

::: entry
2026 – present

**Walker Lab, UAB Neurology**\
Dr. Harrison Walker · Planned dissertation laboratory

- Analysis of subthalamic nucleus recordings made during deep brain stimulation (DBS) surgery
- Signal processing and machine learning to characterize evoked resonant neural activity (ERNA)
- Neural signals for adaptive DBS and brain–computer interfaces
:::

[Software for DBS recordings](#tools)

## Clinical Neuromodulation {#neuromodulation}

::: entry
2023 – present

**Holland Clinical Research Lab, UAB Neurosurgery**\
Dr. Marshall Holland

- Systematic reviews of deep brain and spinal cord stimulation for restless legs syndrome
- Retrospective study of restless legs symptoms and sleep after spinal cord stimulation for chronic pain
- Review of clinical trials of neuromodulation for drug-resistant hypertension
:::

```{=html}
<figure class="outcome-figure" aria-labelledby="outcome-title">
  <figcaption>
    <strong id="outcome-title">Restless legs syndrome after deep brain stimulation</strong>
    <span>Systematic review of 18 studies with 875 patients</span>
  </figcaption>
  <table aria-label="Studies and patients contributing to each outcome">
    <thead>
      <tr><th scope="col">Outcome</th><th scope="col">Studies</th><th scope="col">Patients</th></tr>
    </thead>
    <tbody>
      <tr><th scope="row">Levodopa equivalent dose</th><td>10</td>
        <td><span class="sample"><svg aria-hidden="true" viewBox="0 0 875 10" preserveAspectRatio="none"><rect width="745" height="10"/></svg>745</span></td></tr>
      <tr><th scope="row">Symptom severity (IRLS)</th><td>10</td>
        <td><span class="sample"><svg aria-hidden="true" viewBox="0 0 875 10" preserveAspectRatio="none"><rect width="479" height="10"/></svg>479</span></td></tr>
      <tr><th scope="row">New onset of restless legs syndrome</th><td>3</td>
        <td><span class="sample"><svg aria-hidden="true" viewBox="0 0 875 10" preserveAspectRatio="none"><rect width="227" height="10"/></svg>227</span></td></tr>
    </tbody>
  </table>
  <p>Patients could contribute to more than one outcome.</p>
  <p>Ten studies reported symptom scores before and after DBS. The weighted mean change on the International Restless Legs Syndrome Rating Scale (IRLS, 0–40) was −9.6 points.</p>
  <cite><a href="https://doi.org/10.1016/j.neurom.2026.08.008">Thrash et al., Neuromodulation (2026)</a></cite>
</figure>
```

<!-- pubs:compact Thrash.etal2026TherapeuticDeep wang2026spicor -->

## Global Neurosurgery and Access to Care {#equity}

::: entry
2024 – present

**Global Neurosurgery Research Group, Mission:Brain Foundation**\
Lead Advisor since July 2026 · Director, 2024 to July 2026

- Scoping reviews of national policy and the role of nongovernmental organizations in global neurosurgery
- Research mentorship and manuscript review for the international team
:::

<!-- pubs:compact toussaint2026scorev -->

## Neurosurgical Outcomes {#neurosurgery}

- Multicenter registry study of single- versus multi-pedicle embolization for nonacute subdural hematoma
- Systematic reviews of treatment outcomes in children with cerebral vascular malformations

<!-- pubs:compact Thrash.etal2026MultipedicleSinglepedicle -->

[All publications](/publications/)

## Research Software {#research-software}

### Intraoperative DBS Recordings {#tools}

::: entry
Cleaning

**[clean_dbs](https://github.com/gthrash54/clean_dbs)**\
Loading and cleaning intraoperative DBS recordings in Python
:::

::: entry
Preprocessing

**[preprocess_dbs](https://github.com/gthrash54/preprocess_dbs)**\
Signal preprocessing with MNE-Python
:::

::: entry
Analysis

**[analyze_dbs](https://github.com/gthrash54/analyze_dbs)** *(in development)*\
Measurement of stimulation-evoked responses, including ERNA
:::

### Additional Tools

- [DBS recording inventory](/projects/dbs-recording-inventory/) checks recording files and catalogs leads, contacts, and signals.
- [NeuroEval](/projects/neuroeval/) tests whether a coding agent can recover a known neural signal from a flawed analysis pipeline.
- [Evidence screening](/projects/ai-evidence-screening/) supports title and abstract screening for systematic and scoping reviews.

*AI coding agents implemented these three tools under my direction.*
