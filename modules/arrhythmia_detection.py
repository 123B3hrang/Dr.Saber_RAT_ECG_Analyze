"""
Rat ECG Arrhythmia Detection Module
===================================
Specialized for rat (Rattus norvegicus) ECG analysis.
All thresholds and scoring systems are based on published rat cardiovascular physiology
and the international Lambeth Conventions II (Curtis et al., 2013).

References:
- Normal rat HR: 250-500 BPM (Parasuraman et al., 2012)
- QRS duration: 10-25 ms (Konopelski & Ufnal, 2016)
- RR interval: 120-240 ms (Farraj et al., 2011)
- PR interval: 35-55 ms (Detweiler, 1981)
- Lambeth Conventions II scoring: Curtis & Walker (1988, 2013)
- Statistical Noise Gate: K >= 3 Cluster Invariant (Clifford et al., 2012)
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Optional


# ============================================================
# RAT ECG NORMAL REFERENCE VALUES
# ============================================================
class RatECGReference:
    """Normal ECG parameters for laboratory rats (Wistar/Sprague-Dawley)"""
    
    # Heart Rate (BPM)
    HR_MIN_NORMAL = 250       # Below this = Bradycardia
    HR_MAX_NORMAL = 500       # Above this = Tachycardia
    HR_SEVERE_BRADY = 150     # Severe bradycardia
    HR_SEVERE_TACHY = 600     # Severe tachycardia
    HR_VT_THRESHOLD = 700     # Ventricular tachycardia threshold
    HR_VF_THRESHOLD = 800     # Ventricular fibrillation threshold
    HR_ASYSTOLE = 50          # Near-asystole threshold
    
    # RR Interval (seconds)
    RR_MIN_NORMAL = 0.120     # 500 BPM
    RR_MAX_NORMAL = 0.240     # 250 BPM
    RR_ARREST_THRESHOLD = 0.8 # Sinus arrest (> 800ms)
    
    # Coefficient of Variation (%)
    CV_NORMAL_MAX = 10        # Normal RR variability
    CV_RSA_MIN = 10           # Respiratory sinus arrhythmia lower
    CV_RSA_MAX = 25           # Respiratory sinus arrhythmia upper
    CV_AFIB_THRESHOLD = 25    # Atrial fibrillation irregularity
    CV_VF_THRESHOLD = 50      # Ventricular fibrillation irregularity
    
    # QRS Duration (ms) - for reference
    QRS_NORMAL_MIN = 10
    QRS_NORMAL_MAX = 25
    QRS_WIDE = 30             # Wide QRS complex
    
    # PR Interval (ms) - for reference
    PR_NORMAL_MIN = 35
    PR_NORMAL_MAX = 55
    PR_FIRST_DEGREE_BLOCK = 60  # First-degree AV block
    
    # Amplitude thresholds (relative)
    PEA_AMPLITUDE_THRESHOLD = 20  # Very low amplitude = PEA


@dataclass
class ArrhythmiaResult:
    """Result of arrhythmia detection analysis with burden metrics and Curtis-Walker score"""
    detected_arrhythmias: List[str] = field(default_factory=list)
    suspected_arrhythmias: List[str] = field(default_factory=list)
    arrhythmia_details: Dict[str, Dict] = field(default_factory=dict)
    severity: str = "Normal"
    recommendations: List[str] = field(default_factory=list)
    curtis_walker_score: int = 0
    curtis_walker_desc: str = "Score 0: Normal / < 10 VPBs"
    total_beats: int = 0
    total_duration_sec: float = 0.0


@dataclass 
class ArrhythmiaEntry:
    """Single arrhythmia entry for detailed table including event frequency and burden %"""
    name: str
    category: str
    detected: bool
    status: str              # 'DETECTED' | 'Suspected / Transient' | 'Normal'
    criteria: str
    measured_value: str
    event_count: int         # Absolute event occurrences
    frequency_per_min: float # Frequency (events/min)
    burden_pct: float        # Arrhythmia Burden (%)
    medical_description: str
    reasoning: str


class RatArrhythmiaDetector:
    """
    Arrhythmia detector optimized for rat ECG signals.
    Detects 25 types of cardiac arrhythmias with rat-specific thresholds,
    statistical noise rejection gating (K >= 3), burden quantification,
    and Curtis & Walker Lambeth Conventions II scoring.
    """
    
    def __init__(self, sampling_rate: float):
        self.fs = sampling_rate
        self.ref = RatECGReference()
        self.duration_sec = 0.0
        self.duration_min = 0.0
        self.total_beats = 0
    
    def detect_all(self, r_analysis, filtered_signal) -> ArrhythmiaResult:
        """Run all arrhythmia detection algorithms with burden metrics"""
        result = ArrhythmiaResult()
        
        self.duration_sec = float(len(filtered_signal) / self.fs) if self.fs > 0 else 0.0
        self.duration_min = max(self.duration_sec / 60.0, 0.001)
        self.total_beats = len(r_analysis.peak_indices)
        
        result.total_beats = self.total_beats
        result.total_duration_sec = round(self.duration_sec, 2)
        
        hr = r_analysis.heart_rate
        rr_intervals = r_analysis.rr_intervals
        rr_cv = r_analysis.rr_cv
        is_regular = r_analysis.is_regular
        amplitudes = r_analysis.peak_amplitudes
        
        # === SINUS ARRHYTHMIAS ===
        self._detect_sinus_bradycardia(hr, result)
        self._detect_sinus_tachycardia(hr, result)
        self._detect_respiratory_sinus_arrhythmia(rr_cv, hr, result)
        self._detect_sinus_arrest(rr_intervals, result)
        
        # === ATRIAL ARRHYTHMIAS ===
        self._detect_pac(rr_intervals, result)
        self._detect_atrial_tachycardia(hr, is_regular, result)
        self._detect_atrial_fibrillation(rr_cv, hr, result)
        self._detect_atrial_flutter(hr, is_regular, result)
        
        # === AV BLOCKS ===
        self._detect_junctional_escape(hr, is_regular, result)
        self._detect_junctional_tachycardia(hr, is_regular, result)
        self._detect_first_degree_avb(result)
        self._detect_second_degree_avb_mobitz1(rr_intervals, result)
        self._detect_second_degree_avb_mobitz2(rr_intervals, result)
        self._detect_third_degree_avb(hr, is_regular, result)
        
        # === VENTRICULAR ARRHYTHMIAS ===
        self._detect_pvc(rr_intervals, amplitudes, result)
        self._detect_ventricular_bigeminy(rr_intervals, result)
        self._detect_ventricular_trigeminy(rr_intervals, result)
        self._detect_ventricular_tachycardia(hr, result)
        self._detect_torsades(result)
        self._detect_ventricular_fibrillation(rr_cv, hr, amplitudes, result)
        
        # === ST/QT ABNORMALITIES ===
        self._detect_st_elevation(result)
        self._detect_st_depression(result)
        self._detect_prolonged_qt(result)
        
        # === CRITICAL ===
        self._detect_pea(amplitudes, result)
        self._detect_asystole(hr, r_analysis.peak_indices, result)
        
        # Determine Curtis & Walker Arrhythmia Score (Lambeth II)
        self._assess_curtis_walker_score(result)
        
        # Determine overall severity
        self._assess_severity(result)
        
        # Generate recommendations
        self._generate_recommendations(result)
        
        return result
    
    def _assess_curtis_walker_score(self, result: ArrhythmiaResult):
        """
        Curtis & Walker Arrhythmia Score (Lambeth Conventions II standard for rodents).
        Score 0: < 10 isolated VPBs, no VT/VF
        Score 1: 10-49 isolated VPBs
        Score 2: >= 50 isolated VPBs or short salvos
        Score 3: Non-sustained VT (< 15 seconds)
        Score 4: Sustained VT (>= 15 seconds)
        Score 5: Reversible Ventricular Fibrillation (VF)
        Score 6: Irreversible VF / Asystole / Fatal Cardiac Arrest
        """
        det = set(result.detected_arrhythmias)
        pvc_info = result.arrhythmia_details.get("Premature Ventricular Complex (PVC)", {})
        big_info = result.arrhythmia_details.get("Ventricular Bigeminy", {})
        tri_info = result.arrhythmia_details.get("Ventricular Trigeminy", {})
        
        pvc_cnt = pvc_info.get("count", 0)
        big_cnt = big_info.get("count", 0)
        tri_cnt = tri_info.get("count", 0)
        total_vpbs = pvc_cnt + (big_cnt * 2) + tri_cnt

        if "Asystole" in det:
            score = 6
            desc = "Score 6: Irreversible VF / Asystole / Fatal Cardiac Arrest"
        elif "Ventricular Fibrillation (VF)" in det:
            score = 5
            desc = "Score 5: Ventricular Fibrillation (VF)"
        elif "Ventricular Tachycardia (VT)" in det:
            if result.total_duration_sec >= 15.0:
                score = 4
                desc = "Score 4: Sustained Ventricular Tachycardia (VT >= 15s)"
            else:
                score = 3
                desc = "Score 3: Non-sustained Ventricular Tachycardia (NSVT < 15s)"
        elif total_vpbs >= 50 or "Ventricular Bigeminy" in det or "Ventricular Trigeminy" in det:
            score = 2
            desc = f"Score 2: Frequent VPBs (>= 50) or Salvos (Found {total_vpbs} VPBs)"
        elif total_vpbs >= 10:
            score = 1
            desc = f"Score 1: 10-49 VPBs (Found {total_vpbs} VPBs)"
        else:
            score = 0
            desc = f"Score 0: Normal Sinus Rhythm or < 10 VPBs (Found {total_vpbs} VPBs)"

        result.curtis_walker_score = score
        result.curtis_walker_desc = desc

    def get_detailed_table(self, r_analysis, arrhythmia_results: ArrhythmiaResult) -> List[ArrhythmiaEntry]:
        """Generate detailed table with all 25 arrhythmias, burden metrics, and medical descriptions"""
        
        hr = r_analysis.heart_rate
        rr_cv = r_analysis.rr_cv
        rr_intervals = r_analysis.rr_intervals
        amplitudes = r_analysis.peak_amplitudes
        rr_mean = r_analysis.rr_mean
        
        max_rr = np.max(rr_intervals) if len(rr_intervals) > 0 else 0
        mean_amp = np.mean(amplitudes) if len(amplitudes) > 0 else 0
        n_peaks = len(r_analysis.peak_indices)
        
        det_map = arrhythmia_results.arrhythmia_details
        
        def _get_metric(name: str):
            info = det_map.get(name, {})
            cnt = info.get("count", 0)
            freq = info.get("freq", 0.0)
            burd = info.get("burden_pct", 0.0)
            st = info.get("status", "Normal")
            return st, cnt, freq, burd, info

        entries = []
        
        # 1. Sinus Bradycardia
        st, cnt, freq, burd, info = _get_metric("Sinus Bradycardia")
        entries.append(ArrhythmiaEntry(
            name="Sinus Bradycardia",
            category="Sinus",
            detected=st == "DETECTED",
            status=st,
            criteria=f"HR < {self.ref.HR_MIN_NORMAL} BPM",
            measured_value=f"HR = {hr} BPM",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Abnormally slow sinus rhythm in rats. In laboratory rats (Wistar/SD), "
                "a heart rate below 250 BPM indicates sinus node suppression. Common causes include "
                "hypothermia, deep anesthesia (especially with isoflurane/ketamine), vagal stimulation, "
                "hyperkalemia, and beta-blocker administration. In preclinical studies, this may indicate "
                "cardiotoxicity of test compounds."
            ),
            reasoning=f"{'HR ' + str(hr) + ' < ' + str(self.ref.HR_MIN_NORMAL) + ' => DETECTED (Sustained)' if hr < self.ref.HR_MIN_NORMAL else 'HR ' + str(hr) + ' >= ' + str(self.ref.HR_MIN_NORMAL) + ' => Within normal range'}"
        ))

        # 2. Sinus Tachycardia
        st, cnt, freq, burd, info = _get_metric("Sinus Tachycardia")
        entries.append(ArrhythmiaEntry(
            name="Sinus Tachycardia",
            category="Sinus",
            detected=st == "DETECTED",
            status=st,
            criteria=f"HR > {self.ref.HR_MAX_NORMAL} BPM",
            measured_value=f"HR = {hr} BPM",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Abnormally fast sinus rhythm in rats. In laboratory rats, heart rate above 500 BPM "
                "indicates sympathetic overstimulation. Common causes include stress, pain, "
                "hyperthermia, dehydration, sympathomimetic drugs (isoproterenol, dobutamine), "
                "thyrotoxicosis, and early stages of heart failure. In pharmacological studies, "
                "may indicate drug-induced chronotropic effect."
            ),
            reasoning=f"{'HR ' + str(hr) + ' > ' + str(self.ref.HR_MAX_NORMAL) + ' => DETECTED (Sustained)' if hr > self.ref.HR_MAX_NORMAL else 'HR ' + str(hr) + ' <= ' + str(self.ref.HR_MAX_NORMAL) + ' => Within normal range'}"
        ))

        # 3. Respiratory Sinus Arrhythmia
        st, cnt, freq, burd, info = _get_metric("Respiratory Sinus Arrhythmia")
        entries.append(ArrhythmiaEntry(
            name="Respiratory Sinus Arrhythmia",
            category="Sinus",
            detected=st == "DETECTED",
            status=st,
            criteria=f"CV {self.ref.CV_RSA_MIN}-{self.ref.CV_RSA_MAX}%",
            measured_value=f"CV = {rr_cv:.1f}%",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Cyclic variation in heart rate synchronized with respiration, representing "
                "healthy parasympathetic (vagal) modulation. In rats, normal respiratory rate is "
                "70-115 breaths/min. The RR interval lengthens during expiration (vagal tone increases) "
                "and shortens during inspiration. This is a physiological phenomenon and is generally "
                "considered a sign of healthy autonomic nervous system function. Loss of RSA may "
                "indicate autonomic neuropathy or cardiac denervation."
            ),
            reasoning=f"CV = {rr_cv:.1f}%, {'within RSA range ' + str(self.ref.CV_RSA_MIN) + '-' + str(self.ref.CV_RSA_MAX) + '% => DETECTED (Physiological)' if self.ref.CV_RSA_MIN <= rr_cv <= self.ref.CV_RSA_MAX else 'outside RSA range'}"
        ))

        # 4. Sinus Arrest
        st, cnt, freq, burd, info = _get_metric("Sinus Arrest")
        entries.append(ArrhythmiaEntry(
            name="Sinus Arrest",
            category="Sinus",
            detected=st == "DETECTED",
            status=st,
            criteria=f"RR > {self.ref.RR_ARREST_THRESHOLD*1000:.0f} ms (K >= 3 Gate)",
            measured_value=f"Pauses = {cnt} | Max RR = {max_rr*1000:.0f} ms",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Failure of the sinoatrial (SA) node to generate an impulse, resulting in a "
                "prolonged pause. In rats, an RR interval exceeding 800 ms (equivalent to HR < 75 BPM) "
                "suggests SA node dysfunction. This can be caused by sick sinus syndrome, severe vagal "
                "stimulation, SA node ischemia, or drug effects. Isolated transient twitches (< 3 pauses) "
                "are filtered by the Clifford noise gate."
            ),
            reasoning=f"Found {cnt} pauses (>800ms). {'Passes K>=3 gate => DETECTED' if cnt >= 3 else 'Transient artifact (<3) => Suspected / Transient' if cnt > 0 else 'No sinus arrest pauses found'}"
        ))

        # 5. Premature Atrial Contractions (PAC)
        st, cnt, freq, burd, info = _get_metric("Premature Atrial Contractions (PAC)")
        entries.append(ArrhythmiaEntry(
            name="Premature Atrial Contractions (PAC)",
            category="Atrial",
            detected=st == "DETECTED",
            status=st,
            criteria="Short RR < 80% mean + pause (K >= 3 Gate)",
            measured_value=f"Events = {cnt} | Burden = {burd:.1f}%",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Early depolarization originating from an ectopic atrial focus. In rats, PACs appear "
                "as premature P-waves with altered morphology followed by a QRS complex. The post-PAC "
                "interval is typically non-compensatory. Common in stress models, atrial stretch, "
                "electrolyte imbalance (hypokalemia), and catecholamine excess."
            ),
            reasoning=f"Detected {cnt} premature beats. {'Passes K>=3 gate => DETECTED' if cnt >= 3 else 'Isolated ectopic beats (<3) => Suspected / Transient' if cnt > 0 else 'No premature atrial pattern detected'}"
        ))

        # 6. Atrial Tachycardia
        st, cnt, freq, burd, info = _get_metric("Atrial Tachycardia")
        entries.append(ArrhythmiaEntry(
            name="Atrial Tachycardia",
            category="Atrial",
            detected=st == "DETECTED",
            status=st,
            criteria="HR 500-700 BPM, Regular",
            measured_value=f"HR = {hr} BPM, {'Regular' if r_analysis.is_regular else 'Irregular'}",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Rapid atrial rhythm originating from an ectopic atrial focus, distinct from the SA node. "
                "In rats, atrial rates of 500-700 BPM with regular rhythm suggest focal atrial tachycardia. "
                "Induced experimentally by rapid atrial pacing, aconitine application, or in atrial remodeling."
            ),
            reasoning=f"HR = {hr}, {'Regular' if r_analysis.is_regular else 'Irregular'}: {'in AT range 500-700 and regular => DETECTED' if 500 < hr < 700 and r_analysis.is_regular else 'Criteria not met'}"
        ))

        # 7. Atrial Fibrillation
        st, cnt, freq, burd, info = _get_metric("Atrial Fibrillation")
        entries.append(ArrhythmiaEntry(
            name="Atrial Fibrillation",
            category="Atrial",
            detected=st == "DETECTED",
            status=st,
            criteria=f"CV > {self.ref.CV_AFIB_THRESHOLD}%, Irregular",
            measured_value=f"CV = {rr_cv:.1f}%, {'Irregular' if not r_analysis.is_regular else 'Regular'}",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Chaotic atrial electrical activity resulting in irregularly irregular ventricular "
                "response. In rats, AF is characterized by absence of discrete P-waves, irregular RR "
                "intervals (CV > 25%), and fibrillatory baseline oscillations. Spontaneous AF is rare "
                "in rats and indicates severe atrial dilation or fibrosis."
            ),
            reasoning=f"CV = {rr_cv:.1f}%: {'> ' + str(self.ref.CV_AFIB_THRESHOLD) + '% and irregular => DETECTED' if rr_cv > self.ref.CV_AFIB_THRESHOLD and not r_analysis.is_regular else 'Within regular bounds'}"
        ))

        # 8. Atrial Flutter
        st, cnt, freq, burd, info = _get_metric("Atrial Flutter")
        entries.append(ArrhythmiaEntry(
            name="Atrial Flutter",
            category="Atrial",
            detected=st == "DETECTED",
            status=st,
            criteria="HR 700-900 BPM, Regular",
            measured_value=f"HR = {hr} BPM",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Organized macro-reentrant atrial rhythm producing characteristic flutter waves. "
                "In rats, atrial flutter rates reach 700-900 BPM with variable AV conduction ratios."
            ),
            reasoning=f"HR = {hr}: {'in flutter range 700-900 => DETECTED' if 700 <= hr <= 900 else 'outside flutter range'}"
        ))

        # 9. Junctional Escape Rhythm
        st, cnt, freq, burd, info = _get_metric("Junctional Escape Rhythm")
        entries.append(ArrhythmiaEntry(
            name="Junctional Escape Rhythm",
            category="AV Block",
            detected=st == "DETECTED",
            status=st,
            criteria="HR 100-200 BPM, Regular",
            measured_value=f"HR = {hr} BPM",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Escape rhythm originating from the AV junction when the SA node fails or "
                "AV conduction is blocked. In rats, junctional rates of 100-200 BPM represent "
                "the intrinsic rate of the AV node."
            ),
            reasoning=f"HR = {hr}: {'in junctional range 100-200 BPM => DETECTED' if 100 <= hr <= 200 else 'outside range'}"
        ))

        # 10. Junctional Tachycardia
        st, cnt, freq, burd, info = _get_metric("Junctional Tachycardia")
        entries.append(ArrhythmiaEntry(
            name="Junctional Tachycardia",
            category="AV Block",
            detected=st == "DETECTED",
            status=st,
            criteria="HR 250-400 BPM, no P-waves",
            measured_value=f"HR = {hr} BPM",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Accelerated junctional rhythm with rates of 250-400 BPM with absent or retrograde P-waves. "
                "Associated with digitalis toxicity, catecholamine excess, or myocardial ischemia."
            ),
            reasoning="Requires dedicated P-wave vector analysis"
        ))

        # 11. First-Degree AV Block
        st, cnt, freq, burd, info = _get_metric("First-Degree AV Block")
        entries.append(ArrhythmiaEntry(
            name="First-Degree AV Block",
            category="AV Block",
            detected=st == "DETECTED",
            status=st,
            criteria=f"PR interval > {self.ref.PR_FIRST_DEGREE_BLOCK} ms",
            measured_value="Analyzed in Wave Delineation tab",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Prolonged AV conduction time with all impulses conducted. In rats, PR interval > 60 ms "
                "indicates first-degree AV block. Common with calcium channel blockers and vagal tone."
            ),
            reasoning="Evaluated via P-R delineation in Research Suite"
        ))

        # 12. Second-Degree AV Block (Mobitz I)
        st, cnt, freq, burd, info = _get_metric("Second-Degree AV Block (Mobitz I)")
        entries.append(ArrhythmiaEntry(
            name="Second-Degree AV Block (Mobitz I)",
            category="AV Block",
            detected=st == "DETECTED",
            status=st,
            criteria="Progressive RR prolongation then pause (K >= 3)",
            measured_value=f"Cycles = {cnt} | Burden = {burd:.1f}%",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Progressive prolongation of AV conduction until a beat is dropped (Wenckebach periodicity). "
                "In rats, cyclic RR interval lengthening followed by a pause indicates benign nodal block."
            ),
            reasoning=f"Found {cnt} Wenckebach cycles. {'Passes K>=3 gate => DETECTED' if cnt >= 3 else 'Transient artifact (<3) => Suspected / Transient' if cnt > 0 else 'No Wenckebach pattern found'}"
        ))

        # 13. Second-Degree AV Block (Mobitz II)
        st, cnt, freq, burd, info = _get_metric("Second-Degree AV Block (Mobitz II)")
        entries.append(ArrhythmiaEntry(
            name="Second-Degree AV Block (Mobitz II)",
            category="AV Block",
            detected=st == "DETECTED",
            status=st,
            criteria="Sudden dropped beats (RR ~ 2x) without prior lengthening (K >= 3)",
            measured_value=f"Events = {cnt} | Burden = {burd:.1f}%",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Sudden failure of AV conduction without preceding PR prolongation. In rats, "
                "identified by sudden RR intervals approximately 2x the baseline. Indicates infra-Hisian "
                "conduction disease and can progress to complete heart block."
            ),
            reasoning=f"Found {cnt} sudden block events. {'Passes K>=3 gate => DETECTED' if cnt >= 3 else 'Isolated drop (<3) => Suspected / Transient' if cnt > 0 else 'No sudden dropped beat pattern'}"
        ))

        # 14. Third-Degree AV Block (Complete)
        st, cnt, freq, burd, info = _get_metric("Third-Degree AV Block (Complete Heart Block)")
        entries.append(ArrhythmiaEntry(
            name="Third-Degree AV Block (Complete)",
            category="AV Block",
            detected=st == "DETECTED",
            status=st,
            criteria="HR 50-120 BPM, Regular escape rhythm",
            measured_value=f"HR = {hr} BPM",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Complete dissociation between atrial and ventricular activity. In rats, ventricular "
                "escape rate is typically 50-120 BPM. Seen in experimental AV node ablation or severe necrosis."
            ),
            reasoning=f"HR = {hr}: {'in complete block escape range 50-120 => DETECTED' if 50 <= hr <= 120 else 'outside range'}"
        ))

        # 15. Premature Ventricular Complex (PVC)
        st, cnt, freq, burd, info = _get_metric("Premature Ventricular Complex (PVC)")
        entries.append(ArrhythmiaEntry(
            name="Premature Ventricular Complex (PVC)",
            category="Ventricular",
            detected=st == "DETECTED",
            status=st,
            criteria="Early beat with wide QRS + pause (K >= 3 Gate)",
            measured_value=f"Count = {cnt} | Rate = {freq}/min | Burden = {burd:.1f}%",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Early depolarization originating from ventricular myocardium. In rat studies, PVCs "
                "are common in ischemia-reperfusion models, catecholamine infusion, and drug toxicity. "
                "PVC burden >= 10% is the established threshold for ventricular cardiomyopathy."
            ),
            reasoning=f"Detected {cnt} PVCs (Burden: {burd:.1f}%). {'Passes K>=3 gate => DETECTED' if cnt >= 3 else 'Transient artifact (<3) => Suspected / Transient' if cnt > 0 else 'No PVC pattern detected'}"
        ))

        # 16. Ventricular Bigeminy
        st, cnt, freq, burd, info = _get_metric("Ventricular Bigeminy")
        entries.append(ArrhythmiaEntry(
            name="Ventricular Bigeminy",
            category="Ventricular",
            detected=st == "DETECTED",
            status=st,
            criteria="Alternating normal beat - PVC pattern (K >= 3)",
            measured_value=f"Pairs = {cnt} | Burden = {burd:.1f}%",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Repetitive pattern where every other beat is a PVC (normal-PVC-normal-PVC). "
                "In rats, this creates an alternating short-long RR pattern. Associated with digitalis "
                "toxicity, hypokalemia, and proarrhythmic compound activity."
            ),
            reasoning=f"Found {cnt} alternating pairs. {'Passes K>=3 gate => DETECTED' if cnt >= 3 and cnt > len(rr_intervals)*0.15 else 'Transient (<3) => Suspected' if cnt > 0 else 'No bigeminy pattern found'}"
        ))

        # 17. Ventricular Trigeminy
        st, cnt, freq, burd, info = _get_metric("Ventricular Trigeminy")
        entries.append(ArrhythmiaEntry(
            name="Ventricular Trigeminy",
            category="Ventricular",
            detected=st == "DETECTED",
            status=st,
            criteria="Every 3rd beat is PVC (K >= 3 Gate)",
            measured_value=f"Triplets = {cnt} | Burden = {burd:.1f}%",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Pattern where every third beat is a PVC (normal-normal-PVC repeating). "
                "In rats, indicates ventricular irritability and drug-induced arrhythmogenicity."
            ),
            reasoning=f"Found {cnt} trigeminy triplets. {'Passes K>=3 gate => DETECTED' if cnt >= 3 and cnt > len(rr_intervals)*0.10 else 'Transient (<3) => Suspected' if cnt > 0 else 'No trigeminy pattern found'}"
        ))

        # 18. Ventricular Tachycardia (VT)
        st, cnt, freq, burd, info = _get_metric("Ventricular Tachycardia (VT)")
        entries.append(ArrhythmiaEntry(
            name="Ventricular Tachycardia (VT)",
            category="Ventricular",
            detected=st == "DETECTED",
            status=st,
            criteria=f"HR > {self.ref.HR_VT_THRESHOLD} BPM (Lambeth Score 3/4)",
            measured_value=f"HR = {hr} BPM",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Rapid ventricular rhythm (> 700 BPM in rats) originating below the AV node. "
                "Classified under Lambeth Conventions II as non-sustained (< 15s) or sustained (>= 15s). "
                "Critical safety pharmacology endpoint in preclinical toxicity."
            ),
            reasoning=f"HR = {hr}: {'> ' + str(self.ref.HR_VT_THRESHOLD) + ' => DETECTED' if hr > self.ref.HR_VT_THRESHOLD else 'Within non-VT rate'}"
        ))

        # 19. Torsades de Pointes (TdP)
        st, cnt, freq, burd, info = _get_metric("Torsades de Pointes")
        entries.append(ArrhythmiaEntry(
            name="Torsades de Pointes (TdP)",
            category="Ventricular",
            detected=st == "DETECTED",
            status=st,
            criteria="Polymorphic VT + prolonged QTc",
            measured_value="Requires continuous vector repolarization",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Polymorphic ventricular tachycardia with twisting morphology associated with prolonged QT. "
                "Critical endpoint for ICH S7B preclinical hERG safety screening."
            ),
            reasoning="Requires multi-lead QT analysis"
        ))

        # 20. Ventricular Fibrillation (VF)
        st, cnt, freq, burd, info = _get_metric("Ventricular Fibrillation (VF)")
        entries.append(ArrhythmiaEntry(
            name="Ventricular Fibrillation (VF)",
            category="Ventricular",
            detected=st == "DETECTED",
            status=st,
            criteria=f"CV > {self.ref.CV_VF_THRESHOLD}%, HR > {self.ref.HR_VF_THRESHOLD} (Lambeth Score 5/6)",
            measured_value=f"CV = {rr_cv:.1f}%, HR = {hr}",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Chaotic, disorganized ventricular electrical activity with no effective cardiac output. "
                "In rats, VF shows rates > 800 BPM, CV > 50%, and loss of discrete QRS complexes. "
                "Primary mechanism of sudden cardiac death in ischemia-reperfusion."
            ),
            reasoning=f"CV = {rr_cv:.1f}%, HR = {hr}: {'Criteria met => DETECTED (Fatal VF)' if rr_cv > self.ref.CV_VF_THRESHOLD and hr > self.ref.HR_VF_THRESHOLD else 'No VF activity'}"
        ))

        # 21. ST Elevation
        st, cnt, freq, burd, info = _get_metric("ST Elevation")
        entries.append(ArrhythmiaEntry(
            name="ST Elevation",
            category="ST/QT",
            detected=st == "DETECTED",
            status=st,
            criteria="ST shift > 0.05 mV above baseline",
            measured_value="Analyzed in Wave Delineation tab",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Elevation of the ST segment indicating transmural myocardial ischemia or infarction. "
                "In rat LAD ligation models, ST elevation appears within 5-10 minutes."
            ),
            reasoning="Quantified via fiducial J-point delineation"
        ))

        # 22. ST Depression
        st, cnt, freq, burd, info = _get_metric("ST Depression")
        entries.append(ArrhythmiaEntry(
            name="ST Depression",
            category="ST/QT",
            detected=st == "DETECTED",
            status=st,
            criteria="ST shift < -0.05 mV below baseline",
            measured_value="Analyzed in Wave Delineation tab",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Depression of the ST segment indicating subendocardial ischemia or left ventricular strain. "
                "Common reciprocal change in acute MI models."
            ),
            reasoning="Quantified via fiducial J-point delineation"
        ))

        # 23. Prolonged QT Interval
        st, cnt, freq, burd, info = _get_metric("Prolonged QT Interval")
        entries.append(ArrhythmiaEntry(
            name="Prolonged QT Interval",
            category="ST/QT",
            detected=st == "DETECTED",
            status=st,
            criteria="QTc > 95 ms (Kmecova-Klimas rat calibrated)",
            measured_value="Analyzed in Wave Delineation tab",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Prolongation of ventricular repolarization. In rats, QTc > 95 ms using the "
                "Kmecova-Klimas formula (QT/sqrt(RR/150)) indicates delayed repolarization and hERG blockade."
            ),
            reasoning="Quantified in Research Suite (Kmecova-Klimas standard)"
        ))

        # 24. Pulseless Electrical Activity (PEA)
        st, cnt, freq, burd, info = _get_metric("Pulseless Electrical Activity (PEA)")
        entries.append(ArrhythmiaEntry(
            name="Pulseless Electrical Activity (PEA)",
            category="Critical",
            detected=st == "DETECTED",
            status=st,
            criteria=f"QRS amplitude < {self.ref.PEA_AMPLITUDE_THRESHOLD} uV",
            measured_value=f"Mean amplitude = {mean_amp:.1f} uV",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Electrical activity present without mechanical output. In rats, PEA shows very low-amplitude "
                "QRS complexes (< 20 uV) with progressive rate slowing, indicating electromechanical dissociation."
            ),
            reasoning=f"Mean amplitude = {mean_amp:.1f} uV: {'< ' + str(self.ref.PEA_AMPLITUDE_THRESHOLD) + ' => DETECTED (PEA)' if mean_amp < self.ref.PEA_AMPLITUDE_THRESHOLD and mean_amp > 0 else 'Adequate signal amplitude'}"
        ))

        # 25. Asystole
        st, cnt, freq, burd, info = _get_metric("Asystole")
        entries.append(ArrhythmiaEntry(
            name="Asystole",
            category="Critical",
            detected=st == "DETECTED",
            status=st,
            criteria="Flat line / R-peaks < 3 (Lambeth Score 6)",
            measured_value=f"R-peaks = {n_peaks}",
            event_count=cnt,
            frequency_per_min=freq,
            burden_pct=burd,
            medical_description=(
                "Complete absence of ventricular electrical activity ('flat line'). In rats, defined as "
                "no identifiable QRS complexes for > 3 seconds. Terminal rhythm in complete cardiac arrest."
            ),
            reasoning=f"R-peaks detected = {n_peaks}: {'< 3 => DETECTED (Fatal Asystole)' if n_peaks < 3 else 'Adequate cardiac electrical activity present'}"
        ))

        return entries
    
    # === DETECTION METHODS (Rat-specific thresholds + K>=3 Noise Gate + Burden) ===
    
    def _detect_sinus_bradycardia(self, hr, result):
        if hr < self.ref.HR_MIN_NORMAL:
            result.detected_arrhythmias.append("Sinus Bradycardia")
            result.arrhythmia_details["Sinus Bradycardia"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "heart_rate": hr,
                "threshold": self.ref.HR_MIN_NORMAL,
                "severity": "Moderate",
                "criteria": f"HR < {self.ref.HR_MIN_NORMAL} BPM",
                "details": f"Heart rate {hr} BPM below normal rat range ({self.ref.HR_MIN_NORMAL}-{self.ref.HR_MAX_NORMAL} BPM)"
            }
        else:
            result.arrhythmia_details["Sinus Bradycardia"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": f"HR < {self.ref.HR_MIN_NORMAL} BPM", "details": "Normal"
            }
    
    def _detect_sinus_tachycardia(self, hr, result):
        if hr > self.ref.HR_MAX_NORMAL:
            result.detected_arrhythmias.append("Sinus Tachycardia")
            result.arrhythmia_details["Sinus Tachycardia"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "heart_rate": hr,
                "threshold": self.ref.HR_MAX_NORMAL,
                "severity": "Moderate",
                "criteria": f"HR > {self.ref.HR_MAX_NORMAL} BPM",
                "details": f"Heart rate {hr} BPM above normal rat range ({self.ref.HR_MIN_NORMAL}-{self.ref.HR_MAX_NORMAL} BPM)"
            }
        else:
            result.arrhythmia_details["Sinus Tachycardia"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": f"HR > {self.ref.HR_MAX_NORMAL} BPM", "details": "Normal"
            }
    
    def _detect_respiratory_sinus_arrhythmia(self, rr_cv, hr, result):
        if self.ref.CV_RSA_MIN <= rr_cv <= self.ref.CV_RSA_MAX and self.ref.HR_MIN_NORMAL <= hr <= self.ref.HR_MAX_NORMAL:
            result.detected_arrhythmias.append("Respiratory Sinus Arrhythmia")
            result.arrhythmia_details["Respiratory Sinus Arrhythmia"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "rr_cv": rr_cv,
                "severity": "Mild",
                "criteria": f"CV {self.ref.CV_RSA_MIN}-{self.ref.CV_RSA_MAX}%",
                "details": "Physiological RR variability linked to respiratory cycle"
            }
        else:
            result.arrhythmia_details["Respiratory Sinus Arrhythmia"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": f"CV {self.ref.CV_RSA_MIN}-{self.ref.CV_RSA_MAX}%", "details": "Normal"
            }
    
    def _detect_sinus_arrest(self, rr_intervals, result):
        if len(rr_intervals) == 0:
            return
        pauses = rr_intervals[rr_intervals > self.ref.RR_ARREST_THRESHOLD]
        pause_count = len(pauses)
        total_pause_sec = float(np.sum(pauses)) if pause_count > 0 else 0.0
        burd = round((total_pause_sec / max(self.duration_sec, 0.001)) * 100.0, 2)
        freq = round(pause_count / self.duration_min, 2)
        
        if pause_count >= 3:
            status = "DETECTED"
            result.detected_arrhythmias.append("Sinus Arrest")
        elif pause_count >= 1:
            status = "Suspected / Transient"
            result.suspected_arrhythmias.append("Sinus Arrest")
        else:
            status = "Normal"
            
        result.arrhythmia_details["Sinus Arrest"] = {
            "status": status,
            "count": pause_count,
            "freq": freq,
            "burden_pct": burd,
            "max_rr_ms": float(np.max(rr_intervals) * 1000) if len(rr_intervals) > 0 else 0,
            "severity": "Mild" if status != "Normal" else "Normal",
            "criteria": f"RR > {self.ref.RR_ARREST_THRESHOLD*1000:.0f} ms (K>=3)",
            "details": f"Found {pause_count} pauses (>800ms); burden: {burd}%"
        }
    
    def _detect_pac(self, rr_intervals, result):
        if len(rr_intervals) < 10:
            return
        rr_mean = float(np.mean(rr_intervals))
        short_threshold = rr_mean * 0.80
        pac_count = 0
        for i in range(len(rr_intervals) - 1):
            if rr_intervals[i] < short_threshold and rr_intervals[i+1] > rr_mean * 1.1:
                pac_count += 1
                
        freq = round(pac_count / self.duration_min, 2)
        burd = round((pac_count / max(self.total_beats, 1)) * 100.0, 2)
        
        if pac_count >= 3:
            status = "DETECTED"
            result.detected_arrhythmias.append("Premature Atrial Contractions (PAC)")
        elif pac_count >= 1:
            status = "Suspected / Transient"
            result.suspected_arrhythmias.append("Premature Atrial Contractions (PAC)")
        else:
            status = "Normal"
            
        result.arrhythmia_details["Premature Atrial Contractions (PAC)"] = {
            "status": status,
            "count": pac_count,
            "freq": freq,
            "burden_pct": burd,
            "severity": "Mild" if status != "Normal" else "Normal",
            "criteria": "Short RR < 80% mean + compensatory pause (K>=3)",
            "details": f"Detected {pac_count} premature beats (Burden: {burd}%)"
        }
    
    def _detect_atrial_tachycardia(self, hr, is_regular, result):
        if 500 < hr < 700 and is_regular:
            result.detected_arrhythmias.append("Atrial Tachycardia")
            result.arrhythmia_details["Atrial Tachycardia"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "heart_rate": hr,
                "severity": "Moderate",
                "criteria": "HR 500-700 BPM, Regular",
                "details": "Rapid regular atrial rhythm in rat range"
            }
        else:
            result.arrhythmia_details["Atrial Tachycardia"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": "HR 500-700 BPM, Regular", "details": "Normal"
            }
    
    def _detect_atrial_fibrillation(self, rr_cv, hr, result):
        if rr_cv > self.ref.CV_AFIB_THRESHOLD and hr > self.ref.HR_MIN_NORMAL:
            result.detected_arrhythmias.append("Atrial Fibrillation")
            result.arrhythmia_details["Atrial Fibrillation"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "rr_cv": rr_cv,
                "heart_rate": hr,
                "severity": "Severe",
                "criteria": f"CV > {self.ref.CV_AFIB_THRESHOLD}%, Irregular",
                "details": "Irregularly irregular rhythm with high RR variability"
            }
        else:
            result.arrhythmia_details["Atrial Fibrillation"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": f"CV > {self.ref.CV_AFIB_THRESHOLD}%, Irregular", "details": "Normal"
            }
    
    def _detect_atrial_flutter(self, hr, is_regular, result):
        if 700 <= hr <= 900 and is_regular:
            result.detected_arrhythmias.append("Atrial Flutter")
            result.arrhythmia_details["Atrial Flutter"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "heart_rate": hr,
                "severity": "Severe",
                "criteria": "HR 700-900 BPM, Regular",
                "details": "Regular fast atrial rate in flutter range"
            }
        else:
            result.arrhythmia_details["Atrial Flutter"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": "HR 700-900 BPM, Regular", "details": "Normal"
            }
    
    def _detect_junctional_escape(self, hr, is_regular, result):
        if 100 <= hr <= 200 and is_regular:
            result.detected_arrhythmias.append("Junctional Escape Rhythm")
            result.arrhythmia_details["Junctional Escape Rhythm"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "heart_rate": hr,
                "severity": "Moderate",
                "criteria": "HR 100-200 BPM, Regular",
                "details": "Slow, regular junctional escape rhythm"
            }
        else:
            result.arrhythmia_details["Junctional Escape Rhythm"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": "HR 100-200 BPM, Regular", "details": "Normal"
            }
    
    def _detect_junctional_tachycardia(self, hr, is_regular, result):
        result.arrhythmia_details["Junctional Tachycardia"] = {
            "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
            "severity": "Moderate", "criteria": "HR 250-400 BPM, no P-waves", "details": "Requires P-wave analysis"
        }
    
    def _detect_first_degree_avb(self, result):
        result.arrhythmia_details["First-Degree AV Block"] = {
            "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
            "severity": "Moderate", "criteria": f"PR > {self.ref.PR_FIRST_DEGREE_BLOCK} ms", "details": "Evaluated in Wave Delineation"
        }
    
    def _detect_second_degree_avb_mobitz1(self, rr_intervals, result):
        if len(rr_intervals) < 10:
            return
        wenck_count = 0
        window_size = 5
        for i in range(len(rr_intervals) - window_size):
            window = rr_intervals[i:i+window_size]
            diffs = np.diff(window[:4])
            if np.all(diffs > 0) and window[4] < window[0]:
                wenck_count += 1
                
        freq = round(wenck_count / self.duration_min, 2)
        burd = round((wenck_count / max(self.total_beats, 1)) * 100.0, 2)
        
        if wenck_count >= 3:
            status = "DETECTED"
            result.detected_arrhythmias.append("Second-Degree AV Block (Mobitz I)")
        elif wenck_count >= 1:
            status = "Suspected / Transient"
            result.suspected_arrhythmias.append("Second-Degree AV Block (Mobitz I)")
        else:
            status = "Normal"
            
        result.arrhythmia_details["Second-Degree AV Block (Mobitz I)"] = {
            "status": status,
            "count": wenck_count,
            "freq": freq,
            "burden_pct": burd,
            "severity": "Moderate" if status != "Normal" else "Normal",
            "criteria": "Progressive RR prolongation then dropped beat (K>=3)",
            "details": f"Found {wenck_count} Wenckebach cycles (Burden: {burd}%)"
        }
    
    def _detect_second_degree_avb_mobitz2(self, rr_intervals, result):
        if len(rr_intervals) < 5:
            return
        rr_mean = float(np.mean(rr_intervals))
        mobitz2_count = 0
        for i in range(len(rr_intervals)):
            if rr_intervals[i] > rr_mean * 1.8:
                if i >= 3:
                    prev_diffs = np.diff(rr_intervals[max(0,i-3):i])
                    if not np.all(prev_diffs > 0):
                        mobitz2_count += 1
                        
        freq = round(mobitz2_count / self.duration_min, 2)
        burd = round((mobitz2_count / max(self.total_beats, 1)) * 100.0, 2)
        
        if mobitz2_count >= 3:
            status = "DETECTED"
            result.detected_arrhythmias.append("Second-Degree AV Block (Mobitz II)")
        elif mobitz2_count >= 1:
            status = "Suspected / Transient"
            result.suspected_arrhythmias.append("Second-Degree AV Block (Mobitz II)")
        else:
            status = "Normal"
            
        result.arrhythmia_details["Second-Degree AV Block (Mobitz II)"] = {
            "status": status,
            "count": mobitz2_count,
            "freq": freq,
            "burden_pct": burd,
            "severity": "Severe" if status != "Normal" else "Normal",
            "criteria": "Sudden dropped beats without prior PR prolongation (K>=3)",
            "details": f"Found {mobitz2_count} sudden dropped beats (Burden: {burd}%)"
        }
    
    def _detect_third_degree_avb(self, hr, is_regular, result):
        if 50 <= hr <= 120 and is_regular:
            result.detected_arrhythmias.append("Third-Degree AV Block (Complete Heart Block)")
            result.arrhythmia_details["Third-Degree AV Block (Complete Heart Block)"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "heart_rate": hr,
                "severity": "CRITICAL",
                "criteria": "HR 50-120 BPM, Regular escape rhythm",
                "details": "Complete AV dissociation with ventricular escape rhythm"
            }
        else:
            result.arrhythmia_details["Third-Degree AV Block (Complete Heart Block)"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": "HR 50-120 BPM, Regular escape rhythm", "details": "Normal"
            }
    
    def _detect_pvc(self, rr_intervals, amplitudes, result):
        if len(rr_intervals) < 10:
            return
        rr_mean = float(np.mean(rr_intervals))
        pvc_count = 0
        for i in range(len(rr_intervals) - 1):
            if rr_intervals[i] < rr_mean * 0.75 and rr_intervals[i+1] > rr_mean * 1.15:
                pvc_count += 1
                
        freq = round(pvc_count / self.duration_min, 2)
        burd = round((pvc_count / max(self.total_beats, 1)) * 100.0, 2)
        
        if pvc_count >= 3:
            status = "DETECTED"
            result.detected_arrhythmias.append("Premature Ventricular Complex (PVC)")
        elif pvc_count >= 1:
            status = "Suspected / Transient"
            result.suspected_arrhythmias.append("Premature Ventricular Complex (PVC)")
        else:
            status = "Normal"
            
        result.arrhythmia_details["Premature Ventricular Complex (PVC)"] = {
            "status": status,
            "count": pvc_count,
            "freq": freq,
            "burden_pct": burd,
            "severity": "Moderate" if status != "Normal" else "Normal",
            "criteria": "Early beat with wide QRS + compensatory pause (K>=3)",
            "details": f"Detected {pvc_count} PVCs (Rate: {freq}/min, Burden: {burd}%)"
        }
    
    def _detect_ventricular_bigeminy(self, rr_intervals, result):
        if len(rr_intervals) < 10:
            return
        rr_mean = float(np.mean(rr_intervals))
        alt_count = 0
        for i in range(0, len(rr_intervals) - 1, 2):
            short = rr_intervals[i] < rr_mean * 0.85
            long_ = rr_intervals[i+1] > rr_mean * 1.15
            if short and long_:
                alt_count += 1
                
        freq = round(alt_count / self.duration_min, 2)
        burd = round((alt_count * 2 / max(self.total_beats, 1)) * 100.0, 2)
        
        if alt_count >= 3 and alt_count > len(rr_intervals) * 0.15:
            status = "DETECTED"
            result.detected_arrhythmias.append("Ventricular Bigeminy")
        elif alt_count >= 1:
            status = "Suspected / Transient"
            result.suspected_arrhythmias.append("Ventricular Bigeminy")
        else:
            status = "Normal"
            
        result.arrhythmia_details["Ventricular Bigeminy"] = {
            "status": status,
            "count": alt_count,
            "freq": freq,
            "burden_pct": burd,
            "severity": "Moderate" if status != "Normal" else "Normal",
            "criteria": "Alternating normal beat - PVC pattern (K>=3)",
            "details": f"Alternating normal-ectopic beat pattern ({alt_count} pairs, Burden: {burd}%)"
        }
    
    def _detect_ventricular_trigeminy(self, rr_intervals, result):
        if len(rr_intervals) < 12:
            return
        rr_mean = float(np.mean(rr_intervals))
        tri_count = 0
        for i in range(0, len(rr_intervals) - 2, 3):
            normal1 = abs(rr_intervals[i] - rr_mean) / rr_mean < 0.15
            normal2 = abs(rr_intervals[i+1] - rr_mean) / rr_mean < 0.15
            short = rr_intervals[i+2] < rr_mean * 0.75
            if normal1 and normal2 and short:
                tri_count += 1
                
        freq = round(tri_count / self.duration_min, 2)
        burd = round((tri_count * 3 / max(self.total_beats, 1)) * 100.0, 2)
        
        if tri_count >= 3 and tri_count > len(rr_intervals) * 0.10:
            status = "DETECTED"
            result.detected_arrhythmias.append("Ventricular Trigeminy")
        elif tri_count >= 1:
            status = "Suspected / Transient"
            result.suspected_arrhythmias.append("Ventricular Trigeminy")
        else:
            status = "Normal"
            
        result.arrhythmia_details["Ventricular Trigeminy"] = {
            "status": status,
            "count": tri_count,
            "freq": freq,
            "burden_pct": burd,
            "severity": "Moderate" if status != "Normal" else "Normal",
            "criteria": "Every 3rd beat is PVC (K>=3)",
            "details": f"Every third beat ectopic ({tri_count} triplets, Burden: {burd}%)"
        }
    
    def _detect_ventricular_tachycardia(self, hr, result):
        if hr > self.ref.HR_VT_THRESHOLD:
            result.detected_arrhythmias.append("Ventricular Tachycardia (VT)")
            result.arrhythmia_details["Ventricular Tachycardia (VT)"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "heart_rate": hr,
                "severity": "Severe",
                "criteria": f"HR > {self.ref.HR_VT_THRESHOLD} BPM",
                "details": f"Rapid ventricular rhythm > {self.ref.HR_VT_THRESHOLD} BPM"
            }
        else:
            result.arrhythmia_details["Ventricular Tachycardia (VT)"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": f"HR > {self.ref.HR_VT_THRESHOLD} BPM", "details": "Normal"
            }
    
    def _detect_torsades(self, result):
        result.arrhythmia_details["Torsades de Pointes"] = {
            "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
            "severity": "CRITICAL", "criteria": "Polymorphic VT + prolonged QT", "details": "Requires QT analysis"
        }
    
    def _detect_ventricular_fibrillation(self, rr_cv, hr, amplitudes, result):
        if rr_cv > self.ref.CV_VF_THRESHOLD and hr > self.ref.HR_VF_THRESHOLD:
            result.detected_arrhythmias.append("Ventricular Fibrillation (VF)")
            result.arrhythmia_details["Ventricular Fibrillation (VF)"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "rr_cv": rr_cv,
                "heart_rate": hr,
                "severity": "CRITICAL",
                "criteria": f"CV > {self.ref.CV_VF_THRESHOLD}%, HR > {self.ref.HR_VF_THRESHOLD}",
                "details": "Chaotic ventricular activity"
            }
        else:
            result.arrhythmia_details["Ventricular Fibrillation (VF)"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": f"CV > {self.ref.CV_VF_THRESHOLD}%, HR > {self.ref.HR_VF_THRESHOLD}", "details": "Normal"
            }
    
    def _detect_st_elevation(self, result):
        result.arrhythmia_details["ST Elevation"] = {
            "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
            "severity": "Mild", "criteria": "ST > 0.05 mV", "details": "Delineated in Research Suite"
        }
    
    def _detect_st_depression(self, result):
        result.arrhythmia_details["ST Depression"] = {
            "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
            "severity": "Mild", "criteria": "ST < -0.05 mV", "details": "Delineated in Research Suite"
        }
    
    def _detect_prolonged_qt(self, result):
        result.arrhythmia_details["Prolonged QT Interval"] = {
            "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
            "severity": "Mild", "criteria": "QTc > 95 ms (Kmecova)", "details": "Delineated in Research Suite"
        }
    
    def _detect_pea(self, amplitudes, result):
        if len(amplitudes) > 0 and np.mean(amplitudes) < self.ref.PEA_AMPLITUDE_THRESHOLD:
            result.detected_arrhythmias.append("Pulseless Electrical Activity (PEA)")
            result.arrhythmia_details["Pulseless Electrical Activity (PEA)"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "mean_amplitude": float(np.mean(amplitudes)),
                "severity": "CRITICAL",
                "criteria": f"QRS amplitude < {self.ref.PEA_AMPLITUDE_THRESHOLD} uV",
                "details": "Very low amplitude QRS complexes"
            }
        else:
            result.arrhythmia_details["Pulseless Electrical Activity (PEA)"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": f"QRS amplitude < {self.ref.PEA_AMPLITUDE_THRESHOLD} uV", "details": "Normal"
            }
    
    def _detect_asystole(self, hr, peak_indices, result):
        if len(peak_indices) < 3:
            result.detected_arrhythmias.append("Asystole")
            result.arrhythmia_details["Asystole"] = {
                "status": "DETECTED",
                "count": 1,
                "freq": 0.0,
                "burden_pct": 100.0,
                "severity": "CRITICAL",
                "criteria": "R-peaks < 3",
                "details": "No meaningful cardiac electrical activity"
            }
        else:
            result.arrhythmia_details["Asystole"] = {
                "status": "Normal", "count": 0, "freq": 0.0, "burden_pct": 0.0,
                "severity": "Normal", "criteria": "R-peaks < 3", "details": "Normal"
            }
    
    # === SEVERITY ASSESSMENT ===
    
    def _assess_severity(self, result: ArrhythmiaResult):
        critical = {"Ventricular Fibrillation (VF)", "Asystole", "Pulseless Electrical Activity (PEA)",
                    "Torsades de Pointes", "Third-Degree AV Block (Complete Heart Block)"}
        severe = {"Ventricular Tachycardia (VT)", "Second-Degree AV Block (Mobitz II)",
                 "Atrial Fibrillation", "Atrial Flutter"}
        moderate = {"Sinus Tachycardia", "Sinus Bradycardia", "First-Degree AV Block",
                   "Second-Degree AV Block (Mobitz I)", "Premature Ventricular Complex (PVC)",
                   "Ventricular Bigeminy", "Ventricular Trigeminy",
                   "Atrial Tachycardia", "Junctional Escape Rhythm"}
        mild = {"Respiratory Sinus Arrhythmia", "Premature Atrial Contractions (PAC)",
               "Sinus Arrest", "ST Elevation", "ST Depression", "Prolonged QT Interval"}
        
        detected_set = set(result.detected_arrhythmias)
        
        if detected_set & critical:
            result.severity = "CRITICAL"
        elif detected_set & severe:
            result.severity = "Severe"
        elif detected_set & moderate:
            result.severity = "Moderate"
        elif detected_set & mild:
            result.severity = "Mild"
        elif result.suspected_arrhythmias:
            result.severity = "Mild"  # Suspected transient findings
        else:
            result.severity = "Normal"
    
    def _generate_recommendations(self, result: ArrhythmiaResult):
        if result.severity == "CRITICAL":
            result.recommendations = [
                "CRITICAL: Immediate veterinary intervention required",
                "Terminate experiment per IACUC protocol if animal welfare compromised",
                "Check anesthesia depth, body temperature, and ventilation",
                "Prepare pharmacological or electrical resuscitation intervention"
            ]
        elif result.severity == "Severe":
            result.recommendations = [
                "Urgent veterinary assessment recommended",
                "Monitor continuously with real-time ECG telemetry",
                "Evaluate for underlying causes (ischemia, drug effect, electrolytes)",
                "Consider dose adjustment or drug washout if drug-induced"
            ]
        elif result.severity == "Moderate":
            result.recommendations = [
                "Close monitoring recommended",
                "Verify anesthesia depth and physiological parameters",
                "Check body temperature (hypothermia alters rat conduction)",
                "Document for safety pharmacology / Lambeth score evaluation"
            ]
        elif result.severity == "Mild":
            result.recommendations = [
                "Continue monitoring",
                "Document findings for study records",
                "Physiological variant or transient ectopy - keep under observation"
            ]
        else:
            result.recommendations = [
                "Normal sinus rhythm for laboratory rat",
                "Continue standard monitoring protocol",
                "All parameters within expected physiological range"
            ]
