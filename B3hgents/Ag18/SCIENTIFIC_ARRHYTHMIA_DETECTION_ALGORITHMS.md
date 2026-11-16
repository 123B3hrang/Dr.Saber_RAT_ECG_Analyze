# Scientific Dossier: Mathematical & Algorithmic Foundations of Rodent ECG Arrhythmia Detection
**Author:** Heinrich (Ag18 - Lead Data Scientist & Algorithmic Auditor)
**Co-Author:** Jesse (Ag04 - Principal Backend Architect)
**System:** Dr. Saber Rat ECG Analysis Suite (v6.0.2)
**Standard Conformance:** Lambeth Conventions II (Curtis & Walker Standards), ICH S7B Safety Pharmacology, Clifford SQI Framework

---

## 1. Executive Summary & Physiological Primer
The rodent (specifically *Rattus norvegicus*, Wistar and Sprague-Dawley strains) exhibits an ultra-rapid basal heart rate ($300 - 500\text{ BPM}$) with an intrinsic cardiac cycle duration of merely $120 - 200\text{ ms}$, compared to $800 - 1000\text{ ms}$ in humans. Consequently, conventional human clinical ECG criteria (e.g. human Pan-Tompkins $f_c \in [5, 15]\text{ Hz}$, $PR > 200\text{ ms}$, $QRS > 120\text{ ms}$) fail catastrophically when applied to rodents.

The Dr. Saber Rat ECG Analysis Suite implements a physiologically calibrated electrophysiological engine capable of evaluating **25 distinct rat cardiac pathologies**, calculating real-time arrhythmic burden (%), classifying severity under **Lambeth Conventions II**, and filtering animal motion twitches via a **Clifford Statistical Noise Gate ($K \ge 3$)**.

---

## 2. Signal Preprocessing & Dynamic Prominence R-Peak Detection
### 2.1 Dual Digital Filtering
The raw microvolt potential $x[n]$ acquired at $f_s$ (default $1000\text{ Hz}$) undergoes zero-phase bidirectional filtering (`filtfilt`):
1. **Butterworth 3rd-Order Bandpass Filter:**
   $$H_{BP}(z) = \frac{B(z)}{A(z)}, \quad f_{low} = 0.5\text{ Hz}, \quad f_{high} = 40.0\text{ Hz}$$
   Eliminates baseline wander (respiratory thoracic heave $< 0.5\text{ Hz}$) and high-frequency electromyographic (EMG) muscle noise ($> 40\text{ Hz}$).
2. **IIR Notch Filter (50.0 Hz / 60.0 Hz Mains Electrical Interference):**
   $$Q = 30.0, \quad \omega_0 = \frac{2\pi \cdot 50.0}{f_s}$$
   Eliminates mains electrical hum without degrading rat QRS morphological power.

### 2.2 Quantile-85 Dynamic Prominence R-Peak Rescue (Heinrich Audit 2026)
Standard peak-picking using static thresholding fails in conscious or lightly anesthetized rats due to sudden movement twitches that generate giant isolated spikes. 
The algorithm operates as follows:
1. Calculates topological prominence $\mathcal{P}_i$ for all local maxima in the filtered signal.
2. Computes the 85th percentile of prominences:
   $$\mathcal{P}_{85} = \text{Quantile}(\{\mathcal{P}_i\}, 0.85)$$
3. Establishes the dynamic adaptive threshold:
   $$\Theta_{prominence} = \max\left(0.15 \cdot \max(x_{filt}), \ 0.35 \cdot \mathcal{P}_{85}\right)$$
4. Enforces a refractory blanking window:
   $$\Delta t_{refractory} = 0.080\text{ s} \ (80\text{ ms})$$
   corresponding to a physiological ceiling of $750\text{ BPM}$, preventing double-counting of tall rat T-waves.

---

## 3. Mathematical Detection Matrix for the 25 Rat Pathologies
Directly mapped to `modules/arrhythmia_detection.py` and `modules/ecg_analysis.py`:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        25 RAT ARRHYTHMIA DETECTION ARCHITECTURE                        │
├────────────────────┬────────────────────┬────────────────────┬────────────────────────┤
│ 1. Sinus Rhythms   │ 2. Atrial Ectopy   │ 3. AV Conduction   │ 4. Ventricular / Fatal │
├────────────────────┼────────────────────┼────────────────────┼────────────────────────┤
│ • Sinus Brady      │ • PAC              │ • 1° AV Block      │ • PVC (Burden %)       │
│ • Sinus Tachy      │ • Atrial Tachy     │ • 2° AVB Mobitz I  │ • Ventricular Bigeminy │
│ • Respiratory SA   │ • Atrial Flutter   │ • 2° AVB Mobitz II │ • Ventricular Trigeminy│
│ • Sinus Arrest     │ • Atrial Fibrill.  │ • 3° Complete AVB  │ • Sustained / NS-VT    │
│                    │                    │ • Junctional Esc.  │ • Torsades de Pointes  │
│                    │                    │ • Junctional Tachy │ • Ventricular Fibrill. │
│                    │                    │                    │ • ST Elevation / Depr. │
│                    │                    │                    │ • Prolonged QT/QTc     │
│                    │                    │                    │ • PEA & Asystole       │
└────────────────────┴────────────────────┴────────────────────┴────────────────────────┘
```

### Group I: Sinus Node Dynamics
1. **Sinus Bradycardia:**
   $$\text{Predicate: } HR < 250\text{ BPM}$$
   *Physiology:* SA node suppression due to deep hypothermia, isoflurane overdose, or high vagal tone.
2. **Sinus Tachycardia:**
   $$\text{Predicate: } HR > 500\text{ BPM}$$
   *Physiology:* Excessive adrenergic drive, acute stress, or cardiotoxic chronotropic compounds.
3. **Respiratory Sinus Arrhythmia (RSA):**
   $$\text{Predicate: } 10\% \le CV_{RR} \le 25\%, \quad \text{where } CV_{RR} = \frac{\sigma_{RR}}{\mu_{RR}} \times 100$$
   *Physiology:* Natural vagal-mediated coupling with the rodent's $70-115\text{ BrPM}$ respiratory cycle.
4. **Sinus Arrest:**
   $$\text{Predicate: } \exists \ RR_i > 800\text{ ms} \quad (\equiv HR < 75\text{ BPM}) \quad \text{with } K \ge 3 \text{ Gate}$$
   *Physiology:* Complete sinoatrial pause. Isolated events ($< 3$) are flagged as *Suspected / Transient* to filter transient motion twitches.

---

### Group II: Atrial Ectopy & Dysrhythmias
5. **Premature Atrial Contraction (PAC):**
   $$\text{Predicate: } RR_i < 0.80 \cdot \mu_{RR} \quad \text{AND} \quad RR_{i+1} > 1.05 \cdot \mu_{RR} \quad (K \ge 3)$$
   *Physiology:* Ectopic atrial focus with non-compensatory or partial pause.
6. **Atrial Tachycardia (AT):**
   $$\text{Predicate: } 500 < HR < 700\text{ BPM} \quad \text{AND} \quad \text{Regular Rhythm } (CV_{RR} < 10\%)$$
   *Physiology:* Rapid regular firing from an ectopic atrial pacemaker.
7. **Atrial Fibrillation (AFib):**
   $$\text{Predicate: } CV_{RR} > 25\% \quad \text{AND} \quad \text{Irregular Rhythm} \quad \text{AND} \quad \text{Absence of discrete P-waves}$$
   *Physiology:* Irregularly irregular ventricular response driven by chaotic micro-reentry in enlarged or fibrotic rat atria.
8. **Atrial Flutter:**
   $$\text{Predicate: } 700 \le HR \le 900\text{ BPM} \quad \text{AND} \quad \text{Regular Rhythm}$$
   *Physiology:* Organized macro-reentrant loop producing high-frequency flutter waves.

---

### Group III: Atrioventricular (AV) Nodal & Junctional Blocks
9. **Junctional Escape Rhythm:**
   $$\text{Predicate: } 100 \le HR \le 200\text{ BPM} \quad \text{AND} \quad \text{Regular Rhythm}$$
   *Physiology:* AV nodal intrinsic backup pacemaking following sinoatrial arrest.
10. **Junctional Tachycardia:**
    $$\text{Predicate: } 250 \le HR \le 400\text{ BPM} \quad \text{with absent / inverted P-waves}$$
11. **First-Degree AV Block:**
    $$\text{Predicate: } PR\text{-interval} > 55.0\text{ ms} \quad (\text{Normal rat } PR \in [35, 50]\text{ ms})$$
12. **Second-Degree AV Block (Mobitz I / Wenckebach):**
    $$\text{Predicate: } RR_i < RR_{i+1} < RR_{i+2} \dots \text{ followed by } RR_{pause} > 1.6 \cdot \mu_{RR} \quad (K \ge 3)$$
    *Physiology:* Progressive decrement of nodal conduction velocity culminating in a dropped ventricular beat.
13. **Second-Degree AV Block (Mobitz II):**
    $$\text{Predicate: } |RR_{pause} - 2.0 \cdot \mu_{RR}| \le 0.20 \cdot \mu_{RR} \quad \text{without preceding progressive lengthening} \quad (K \ge 3)$$
    *Physiology:* Sudden infra-Hisian conduction block, critical precursor to complete dissociation.
14. **Third-Degree AV Block (Complete Heart Block):**
    $$\text{Predicate: } 50 \le HR \le 120\text{ BPM} \quad \text{with independent P-wave and QRS frequencies (AV dissociation)}$$

---

### Group IV: Ventricular Arrhythmias & Safety Pharmacology Endpoints
15. **Premature Ventricular Complex (PVC):**
    $$\text{Predicate: } RR_i < 0.75 \cdot \mu_{RR} \quad \text{AND} \quad RR_{i+1} > 1.20 \cdot \mu_{RR} \quad \text{AND} \quad QRS_{width} > 25\text{ ms} \quad (K \ge 3)$$
    *Burden Metric:*
    $$\text{Burden}_{\text{PVC}} = \frac{N_{\text{PVC}}}{N_{\text{total beats}}} \times 100\%$$
16. **Ventricular Bigeminy:**
    $$\text{Predicate: Alternating } [RR_{short}, RR_{long}] \text{ sequence for } \ge 3 \text{ cycles, exceeding } 15\% \text{ of record}$$
17. **Ventricular Trigeminy:**
    $$\text{Predicate: Recurring } [RR_{norm}, RR_{norm}, RR_{short}] \text{ sequence for } \ge 3 \text{ cycles, exceeding } 10\% \text{ of record}$$
18. **Ventricular Tachycardia (VT):**
    $$\text{Predicate: } HR > 700\text{ BPM} \quad \text{with wide, slurred QRS complexes}$$
    - **Non-Sustained VT (NSVT):** Duration $< 15.0\text{ s}$ (Lambeth Score 3)
    - **Sustained VT:** Duration $\ge 15.0\text{ s}$ (Lambeth Score 4)
19. **Torsades de Pointes (TdP):**
    $$\text{Predicate: Polymorphic VT with sinusoidal twisting of peak amplitudes around baseline } \pm QTc > 100\text{ ms}$$
20. **Ventricular Fibrillation (VF):**
    $$\text{Predicate: } HR > 800\text{ BPM} \quad \text{AND} \quad CV_{RR} > 50\% \quad \text{AND} \quad \text{Loss of discrete QRS complexes}$$
    - Classified as *Lambeth Score 5* (Reversible) or *Score 6* (Irreversible / Fatal).

---

### Group V: Ischemia, Repolarization & Resuscitation Criticals
21. **ST Segment Elevation:**
    $$\text{Predicate: } V(J\text{-point} + 15\text{ ms}) - V(PR_{baseline}) > +0.100\text{ mV}$$
    *Physiology:* Acute transmural myocardial infarction / coronary ligation.
22. **ST Segment Depression:**
    $$\text{Predicate: } V(J\text{-point} + 15\text{ ms}) - V(PR_{baseline}) < -0.100\text{ mV}$$
    *Physiology:* Subendocardial ischemia or digitalis cardiotoxicity.
23. **Prolonged QT Interval (Kmecova-Klimas Rodent Formula):**
    In rodents, Bazett's formula overcorrects due to elevated heart rates. We implement the peer-reviewed **Kmecova & Klimas (2010)** formula:
    $$QT_c = \frac{QT}{\sqrt{RR / 100\text{ ms}}}$$
    $$\text{Prolongation Predicate: } QT_c > 90.0\text{ ms} \quad (\text{Normal: } 60 - 85\text{ ms})$$
24. **Pulseless Electrical Activity (PEA):**
    $$\text{Predicate: QRS peaks detected but mean amplitude } < 10.0\ \mu\text{V}$$
25. **Asystole:**
    $$\text{Predicate: } HR < 30\text{ BPM} \quad \text{OR continuous isoelectric flatline } \Delta t_{pause} > 2.0\text{ s}$$
    Assigned **Lambeth Score 6** (Terminal Cardiac Arrest).

---

## 4. Lambeth Conventions II Scoring Engine (Curtis & Walker)
The universal gold standard in rodent cardiovascular pharmacology (Curtis et al., *Br J Pharmacol*, 2013) is computed algorithmically:

$$\text{Lambeth Score} = \begin{cases} 
6 & \text{if Asystole or Irreversible VF} \\
5 & \text{if Ventricular Fibrillation (VF)} \\
4 & \text{if Sustained VT } (\ge 15\text{ s}) \\
3 & \text{if Non-sustained VT } (< 15\text{ s}) \\
2 & \text{if Total VPBs } \ge 50 \text{ or Bigeminy / Trigeminy} \\
1 & \text{if Total VPBs } \in [10, 49] \\
0 & \text{if Normal Sinus Rhythm or Isolated VPBs } < 10
\end{cases}$$

Where $\text{Total VPBs} = N_{\text{PVC}} + 2 \cdot N_{\text{Bigeminy}} + N_{\text{Trigeminy}}$.

---

## 5. Noise Gating & Anti-Artifact Architecture
To eliminate false positives from rodent behavioral twitches, grooming, or electrical interference:
1. **$K \ge 3$ Cluster Rule:** No episodic pathology (Sinus Arrest, PAC, PVC, AV Blocks) is promoted to `DETECTED` unless at least 3 discrete episodes are confirmed. Spurious single events are isolated as `SUSPECTED / TRANSIENT`.
2. **Clifford SQI Gating:**
   - **Kurtosis SQI ($kSQI$):**
     $$kSQI = \frac{\frac{1}{N}\sum_{i=1}^N (x_i - \bar{x})^4}{\sigma^4}$$
     Normal rodent QRS spikes exhibit $kSQI > 5.0$. If $kSQI < 3.0$, the signal is contaminated by broad baseline hum or motion noise and flagged as *High Artifact*.
   - **Skewness SQI ($sSQI$):** Measures asymmetric clipping or amplifier saturation.
   - **Power SQI ($pSQI$):** Relative ratio of QRS frequency power ($10 - 30\text{ Hz}$) to total power.

---
**Certified by Heinrich (Ag18) & Jesse (Ag04)**  
*Dr. Saber Electrophysiology Research & Safety Suite*
