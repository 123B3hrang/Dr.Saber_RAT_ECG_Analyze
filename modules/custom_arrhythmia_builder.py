"""
Custom Arrhythmia Builder & Evaluator Module
============================================
Allows Dr. Saber and experimental researchers to define custom cardiac arrhythmia rules,
parameter thresholds, and evaluate them dynamically on rat ECG records.
Supports persistence, preset research templates, and detailed diagnostic reporting.
"""

import json
import os
import shutil
import numpy as np
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple

from modules.storage_paths import get_custom_arrhythmias_file, ensure_workspace_initialized


@dataclass
class CustomArrhythmiaRule:
    """
    Definition of a researcher-defined arrhythmia criteria.
    Designed according to DSI Ponemah, emka ecgAUTO, and Lambeth Conventions II (5 Mandatory + 15 Optional fields).
    """
    # === 5 MANDATORY CORE FIELDS ===
    id: str
    name: str
    category: str = "Ventricular"              # Sinus, Atrial, AV_Block, Ventricular, ST_QT, Critical
    evaluation_mode: str = "BEAT_EPISODIC"     # BEAT_EPISODIC, RHYTHM_CONTINUOUS, MORPHOLOGY_INTERVAL
    burden_metric_type: str = "BEAT_BURDEN_PERCENT" # BEAT_BURDEN_PERCENT, TEMPORAL_BURDEN_PERCENT, MORPHOLOGY_DEVIATION

    # Primary Trigger & Physiological Bounds
    hr_min: Optional[float] = None             # Bradycardia trigger (BPM)
    hr_max: Optional[float] = None             # Tachycardia trigger (BPM)
    rr_cv_min: Optional[float] = None          # Irregularity lower bound (CV%)
    rr_cv_max: Optional[float] = None          # Regularity upper bound (CV%)
    max_rr_pause_ms: Optional[float] = None    # Conduction pause threshold (ms)
    require_regular: Optional[bool] = None     # Regularity requirement
    premature_ratio: Optional[float] = None    # Ectopy prematurity ratio (e.g. 0.75 of mean RR)
    compensatory_pause: bool = True            # Compensatory pause requirement after ectopic beat
    qrs_amp_min_uv: Optional[float] = None     # Minimum QRS voltage (uV)
    min_event_count: int = 3                   # Cluster-Invariant K-gate (min events for DETECTED)

    # === 15 ADVANCED / OPTIONAL SCIENTIFIC FIELDS ===
    pattern_structure: str = "ISOLATED"        # ISOLATED, COUPLET, SALVO, BIGEMINY, TRIGEMINY, RUN
    min_consecutive_beats: int = 1             # Consecutive beats for Salvo/Run
    min_duration_sec: float = 0.0              # Continuous rhythm duration requirement (s)
    compensatory_pause_ratio: float = 1.15     # Compensatory pause factor
    qrs_width_min_ms: Optional[float] = None   # Broad QRS for ventricular origin (ms)
    p_wave_requirement: str = "ANY"            # ANY, MUST_BE_PRESENT, MUST_BE_ABSENT, INVERTED
    pr_interval_max_ms: Optional[float] = None # 1st degree AV-block threshold (ms)
    st_deviation_uv: Optional[float] = None    # ST elevation/depression threshold (uV)
    min_sqi_score: float = 60.0                # Signal Quality Index minimum threshold (%)
    severity: str = "Moderate"                 # Normal, Mild, Moderate, Severe, Critical
    curtis_walker_score: int = 0               # Lambeth Conventions II score (0 to 6)
    medical_description: str = ""              # Mechanistic explanation & clinical notes
    description: str = ""                      # Short UI summary


@dataclass
class CustomRuleEvaluationResult:
    """Output of evaluating a custom arrhythmia rule against signal data"""
    rule: CustomArrhythmiaRule
    status: str                             # 'DETECTED' | 'Suspected / Transient' | 'Not Detected'
    event_count: int = 0
    frequency_per_min: float = 0.0
    burden_pct: float = 0.0
    passed_conditions: List[str] = field(default_factory=list)
    failed_conditions: List[str] = field(default_factory=list)
    matching_timestamps: List[float] = field(default_factory=list)
    summary_verdict: str = ""


# Default Research Templates for Dr. Saber's Laboratory (Persisted in Documents/Dakhm3/DrSaberECG/)
DEFAULT_TEMPLATES: List[CustomArrhythmiaRule] = [
    CustomArrhythmiaRule(
        id="tpl_ischemia_coupling",
        name="Post-Ischemia Premature Ectopy",
        category="Ventricular",
        evaluation_mode="BEAT_EPISODIC",
        burden_metric_type="BEAT_BURDEN_PERCENT",
        description="Focal premature ventricular beats with compensatory pause typical of ischemic zones",
        premature_ratio=0.75,
        compensatory_pause=True,
        min_event_count=3,
        pattern_structure="ISOLATED",
        severity="Moderate",
        curtis_walker_score=1,
        medical_description="Premature ventricular contraction with post-extrasystolic pause under Lambeth II score 1."
    ),
    CustomArrhythmiaRule(
        id="tpl_severe_brady_pause",
        name="Severe Bradycardia with Conduction Delay",
        category="AV_Block",
        evaluation_mode="BEAT_EPISODIC",
        burden_metric_type="BEAT_BURDEN_PERCENT",
        description="Severe suppression: HR below 220 BPM or sinus pause exceeding 600 ms",
        hr_min=220.0,
        max_rr_pause_ms=600.0,
        min_event_count=2,
        pattern_structure="ISOLATED",
        severity="Severe",
        curtis_walker_score=2,
        medical_description="Prolonged RR cessation indicative of high-grade sinoatrial exit block or complete nodal arrest."
    ),
    CustomArrhythmiaRule(
        id="tpl_extreme_tachy_flutter",
        name="Extreme Atrial Tachy-Flutter",
        category="Atrial",
        evaluation_mode="RHYTHM_CONTINUOUS",
        burden_metric_type="TEMPORAL_BURDEN_PERCENT",
        description="Rapid sustained regular rhythm exceeding 650 BPM in rat myocardium",
        hr_max=650.0,
        require_regular=True,
        min_event_count=1,
        pattern_structure="RUN",
        severity="Critical",
        curtis_walker_score=2,
        medical_description="Supraventricular macro-reentry tachycardia exhibiting high ventricular response rate."
    ),
    CustomArrhythmiaRule(
        id="tpl_testosterone_salvos",
        name="Testosterone Ventricular Salvos",
        category="Ventricular",
        evaluation_mode="BEAT_EPISODIC",
        burden_metric_type="BEAT_BURDEN_PERCENT",
        description="Repetitive ventricular salvos (3-9 beats) under androgenic myocardial stress",
        premature_ratio=0.78,
        compensatory_pause=True,
        min_consecutive_beats=3,
        min_event_count=2,
        pattern_structure="SALVO",
        severity="Severe",
        curtis_walker_score=3,
        medical_description="Non-sustained ventricular tachycardia (NSVT) runs fulfilling Lambeth II score 3 criteria."
    )
]


class CustomArrhythmiaManager:
    """Manages custom arrhythmia rules storage and evaluation in Documents/Dakhm3/DrSaberECG/"""

    def __init__(self, storage_path: Optional[str] = None):
        ensure_workspace_initialized()
        if storage_path is None:
            self.storage_path = str(get_custom_arrhythmias_file())
        else:
            self.storage_path = str(storage_path)
            
        self.rules: List[CustomArrhythmiaRule] = []
        self.load_rules()

    def load_rules(self):
        """Load stored rules or initialize default templates in user Documents directory."""
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.rules = []
                    for item in data:
                        # Gracefully handle any legacy schema missing fields
                        self.rules.append(CustomArrhythmiaRule(**item))
                    if self.rules:
                        return
            except Exception as e:
                print(f"[!] Warning reading custom rules from {self.storage_path}: {e}")
        
        # Check if legacy config/custom_arrhythmias.json exists for auto-migration
        legacy_path = os.path.join("config", "custom_arrhythmias.json")
        if os.path.exists(legacy_path):
            try:
                with open(legacy_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.rules = [CustomArrhythmiaRule(**item) for item in data]
                    self.save_rules()
                    return
            except Exception as e:
                print(f"[!] Warning migrating legacy rules: {e}")

        # Initialize defaults and persist to Documents/Dakhm3/DrSaberECG/CustomArrhythmias/
        self.rules = list(DEFAULT_TEMPLATES)
        self.save_rules()

    def save_rules(self):
        """Save active rules to persistent JSON storage in Documents/Dakhm3/DrSaberECG/"""
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        try:
            with open(self.storage_path, 'w', encoding='utf-8') as f:
                json.dump([asdict(r) for r in self.rules], f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[!] Error saving custom rules: {e}")

    def add_rule(self, rule: CustomArrhythmiaRule):
        """Add or update a custom rule"""
        self.rules = [r for r in self.rules if r.id != rule.id]
        self.rules.append(rule)
        self.save_rules()

    def delete_rule(self, rule_id: str):
        """Remove a rule by ID"""
        self.rules = [r for r in self.rules if r.id != rule_id]
        self.save_rules()

    def evaluate_rule(self, rule: CustomArrhythmiaRule, r_analysis, 
                      filtered_signal: np.ndarray, fs: float) -> CustomRuleEvaluationResult:
        """
        Evaluate a single custom rule against physiological R-peak analysis and signal data.
        Returns exhaustive condition-by-condition verdict and burden metrics.
        """
        res = CustomRuleEvaluationResult(rule=rule, status="Not Detected")
        
        if r_analysis is None or len(r_analysis.peak_indices) == 0:
            res.summary_verdict = "No R-peaks detected in the analyzed recording segment."
            return res

        hr = float(r_analysis.heart_rate)
        rr_intervals = np.asarray(r_analysis.rr_intervals, dtype=float)
        rr_cv = float(r_analysis.rr_cv)
        is_regular = bool(r_analysis.is_regular)
        amplitudes = np.asarray(r_analysis.peak_amplitudes, dtype=float)
        total_beats = len(r_analysis.peak_indices)
        duration_sec = float(len(filtered_signal) / fs) if fs > 0 else 1.0
        duration_min = max(duration_sec / 60.0, 0.001)

        passed = []
        failed = []
        is_sustained_condition_active = False
        event_count = 0
        matching_timestamps = []

        # 1. Heart Rate Min (Bradycardia check)
        if rule.hr_min is not None:
            if hr < rule.hr_min:
                passed.append(f"Heart Rate ({hr} BPM) < Threshold ({rule.hr_min} BPM)")
                is_sustained_condition_active = True
            else:
                failed.append(f"Heart Rate ({hr} BPM) >= Threshold ({rule.hr_min} BPM)")

        # 2. Heart Rate Max (Tachycardia check)
        if rule.hr_max is not None:
            if hr > rule.hr_max:
                passed.append(f"Heart Rate ({hr} BPM) > Threshold ({rule.hr_max} BPM)")
                is_sustained_condition_active = True
            else:
                failed.append(f"Heart Rate ({hr} BPM) <= Threshold ({rule.hr_max} BPM)")

        # 3. RR Variability (CV%)
        if rule.rr_cv_min is not None:
            if rr_cv > rule.rr_cv_min:
                passed.append(f"Variability CV ({rr_cv:.1f}%) > Threshold ({rule.rr_cv_min}%)")
                is_sustained_condition_active = True
            else:
                failed.append(f"Variability CV ({rr_cv:.1f}%) <= Threshold ({rule.rr_cv_min}%)")

        if rule.rr_cv_max is not None:
            if rr_cv < rule.rr_cv_max:
                passed.append(f"Variability CV ({rr_cv:.1f}%) < Threshold ({rule.rr_cv_max}%)")
            else:
                failed.append(f"Variability CV ({rr_cv:.1f}%) >= Threshold ({rule.rr_cv_max}%)")

        # 4. Rhythm Regularity
        if rule.require_regular is not None:
            if is_regular == rule.require_regular:
                passed.append(f"Rhythm Regularity is {'Regular' if is_regular else 'Irregular'} (Matches requirement)")
            else:
                failed.append(f"Rhythm is {'Regular' if is_regular else 'Irregular'} (Expected {'Regular' if rule.require_regular else 'Irregular'})")

        # 5. QRS Voltage Amplitude
        if rule.qrs_amp_min_uv is not None and len(amplitudes) > 0:
            mean_amp = float(np.mean(amplitudes))
            if mean_amp < rule.qrs_amp_min_uv:
                passed.append(f"Mean Amplitude ({mean_amp:.1f} uV) < Threshold ({rule.qrs_amp_min_uv} uV)")
                is_sustained_condition_active = True
            else:
                failed.append(f"Mean Amplitude ({mean_amp:.1f} uV) >= Threshold ({rule.qrs_amp_min_uv} uV)")

        # 6. Conduction Pauses (Discrete beat events)
        pause_events = 0
        if rule.max_rr_pause_ms is not None and len(rr_intervals) > 0:
            pause_thresh_sec = rule.max_rr_pause_ms / 1000.0
            pause_indices = np.where(rr_intervals > pause_thresh_sec)[0]
            pause_events = len(pause_indices)
            if pause_events > 0:
                passed.append(f"Found {pause_events} pauses exceeding {rule.max_rr_pause_ms:.0f} ms")
                event_count += pause_events
                for idx in pause_indices:
                    t_val = float(r_analysis.peak_indices[idx] / fs) if idx < len(r_analysis.peak_indices) else 0.0
                    matching_timestamps.append(round(t_val, 2))
            else:
                failed.append(f"No pauses exceeding {rule.max_rr_pause_ms:.0f} ms found")

        # 7. Premature Coupling (Discrete ectopic beat events)
        ectopic_events = 0
        if rule.premature_ratio is not None and len(rr_intervals) > 1:
            mean_rr = float(np.mean(rr_intervals))
            short_thresh = mean_rr * rule.premature_ratio
            for i in range(len(rr_intervals) - 1):
                is_short = rr_intervals[i] < short_thresh
                is_comp = (not rule.compensatory_pause) or (rr_intervals[i+1] > mean_rr * 1.1)
                if is_short and is_comp:
                    ectopic_events += 1
                    t_val = float(r_analysis.peak_indices[i] / fs) if i < len(r_analysis.peak_indices) else 0.0
                    matching_timestamps.append(round(t_val, 2))

            if ectopic_events > 0:
                passed.append(f"Found {ectopic_events} premature beats (< {rule.premature_ratio*100:.0f}% mean RR)")
                event_count += ectopic_events
            else:
                failed.append(f"No premature coupling beats (< {rule.premature_ratio*100:.0f}% mean RR) found")

        # Verdict and Burden Synthesis
        has_criteria = bool(
            rule.hr_min is not None or rule.hr_max is not None or
            rule.rr_cv_min is not None or rule.rr_cv_max is not None or
            rule.require_regular is not None or rule.qrs_amp_min_uv is not None or
            rule.max_rr_pause_ms is not None or rule.premature_ratio is not None
        )

        if not has_criteria:
            res.summary_verdict = "No active criteria configured for this rule."
            return res

        # For discrete beat rules (pauses, premature beats)
        if rule.max_rr_pause_ms is not None or rule.premature_ratio is not None:
            res.event_count = event_count
            res.frequency_per_min = round(event_count / duration_min, 2)
            res.burden_pct = round((event_count / max(total_beats, 1)) * 100.0, 2)
            
            # Check if all specified continuous conditions also passed
            all_continuous_passed = len(failed) == 0
            if event_count >= rule.min_event_count and all_continuous_passed:
                res.status = "DETECTED"
                res.summary_verdict = f"DETECTED: Found {event_count} events (Rate: {res.frequency_per_min}/min, Burden: {res.burden_pct:.1f}%). Satisfies K>={rule.min_event_count} gate."
            elif event_count > 0 and all_continuous_passed:
                res.status = "Suspected / Transient"
                res.summary_verdict = f"SUSPECTED: Found {event_count} events (Below K>={rule.min_event_count} gate threshold). Classified as transient artifact."
            else:
                res.status = "Not Detected"
                res.summary_verdict = "Not Detected: Criteria not satisfied in the analyzed recording segment."

        # For purely sustained state rules (e.g. Tachycardia, Bradycardia, Voltage)
        else:
            if len(failed) == 0 and is_sustained_condition_active:
                res.status = "DETECTED"
                res.event_count = 1
                res.frequency_per_min = 0.0
                res.burden_pct = 100.0
                res.summary_verdict = f"DETECTED (Sustained Pattern): All specified physiological thresholds satisfied across the segment."
            else:
                res.status = "Not Detected"
                res.event_count = 0
                res.burden_pct = 0.0
                res.summary_verdict = f"Not Detected: {len(failed)} condition(s) not met."

        res.passed_conditions = passed
        res.failed_conditions = failed
        res.matching_timestamps = matching_timestamps[:50]  # First 50 timestamps
        return res
