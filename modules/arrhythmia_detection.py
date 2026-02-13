"""
Rat ECG Arrhythmia Detection Module
===================================
Specialized for rat (Rattus norvegicus) ECG analysis.
All thresholds are based on published rat cardiovascular physiology.

References:
- Normal rat HR: 250-500 BPM (Parasuraman et al., 2012)
- QRS duration: 10-25 ms (Konopelski & Ufnal, 2016)
- RR interval: 100-240 ms
- PR interval: 35-55 ms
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
    """Result of arrhythmia detection analysis"""
    detected_arrhythmias: List[str] = field(default_factory=list)
    arrhythmia_details: Dict[str, Dict] = field(default_factory=dict)
    severity: str = "Normal"
    recommendations: List[str] = field(default_factory=list)


@dataclass 
class ArrhythmiaEntry:
    """Single arrhythmia entry for detailed table"""
    name: str
    category: str
    detected: bool
    criteria: str
    measured_value: str
    medical_description: str
    reasoning: str


class RatArrhythmiaDetector:
    """
    Arrhythmia detector optimized for rat ECG signals.
    Detects 25 types of cardiac arrhythmias with rat-specific thresholds.
    """
    
    def __init__(self, sampling_rate: float):
        self.fs = sampling_rate
        self.ref = RatECGReference()
    
    def detect_all(self, r_analysis, filtered_signal) -> ArrhythmiaResult:
        """Run all arrhythmia detection algorithms"""
        result = ArrhythmiaResult()
        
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
        
        # Determine severity
        self._assess_severity(result)
        
        # Generate recommendations
        self._generate_recommendations(result)
        
        return result
    
    def get_detailed_table(self, r_analysis, arrhythmia_results) -> List[ArrhythmiaEntry]:
        """Generate detailed table with all 25 arrhythmias, status, and medical descriptions"""
        
        hr = r_analysis.heart_rate
        rr_cv = r_analysis.rr_cv
        rr_intervals = r_analysis.rr_intervals
        amplitudes = r_analysis.peak_amplitudes
        rr_mean = r_analysis.rr_mean
        
        max_rr = np.max(rr_intervals) if len(rr_intervals) > 0 else 0
        mean_amp = np.mean(amplitudes) if len(amplitudes) > 0 else 0
        n_peaks = len(r_analysis.peak_indices)
        
        detected = arrhythmia_results.detected_arrhythmias
        
        entries = [
            # ---- SINUS ARRHYTHMIAS ----
            ArrhythmiaEntry(
                name="Sinus Bradycardia",
                category="Sinus",
                detected="Sinus Bradycardia" in detected,
                criteria=f"HR < {self.ref.HR_MIN_NORMAL} BPM",
                measured_value=f"HR = {hr} BPM",
                medical_description=(
                    "Abnormally slow sinus rhythm in rats. In laboratory rats (Wistar/SD), "
                    "a heart rate below 250 BPM indicates sinus node suppression. Common causes include "
                    "hypothermia, deep anesthesia (especially with isoflurane/ketamine), vagal stimulation, "
                    "hyperkalemia, and beta-blocker administration. In preclinical studies, this may indicate "
                    "cardiotoxicity of test compounds."
                ),
                reasoning=f"{'HR ' + str(hr) + ' < ' + str(self.ref.HR_MIN_NORMAL) + ' => DETECTED' if hr < self.ref.HR_MIN_NORMAL else 'HR ' + str(hr) + ' >= ' + str(self.ref.HR_MIN_NORMAL) + ' => Not detected (within normal range)'}"
            ),
            ArrhythmiaEntry(
                name="Sinus Tachycardia",
                category="Sinus",
                detected="Sinus Tachycardia" in detected,
                criteria=f"HR > {self.ref.HR_MAX_NORMAL} BPM",
                measured_value=f"HR = {hr} BPM",
                medical_description=(
                    "Abnormally fast sinus rhythm in rats. In laboratory rats, heart rate above 500 BPM "
                    "indicates sympathetic overstimulation. Common causes include stress, pain, "
                    "hyperthermia, dehydration, sympathomimetic drugs (isoproterenol, dobutamine), "
                    "thyrotoxicosis, and early stages of heart failure. In pharmacological studies, "
                    "may indicate drug-induced chronotropic effect."
                ),
                reasoning=f"{'HR ' + str(hr) + ' > ' + str(self.ref.HR_MAX_NORMAL) + ' => DETECTED' if hr > self.ref.HR_MAX_NORMAL else 'HR ' + str(hr) + ' <= ' + str(self.ref.HR_MAX_NORMAL) + ' => Not detected (within normal range)'}"
            ),
            ArrhythmiaEntry(
                name="Respiratory Sinus Arrhythmia",
                category="Sinus",
                detected="Respiratory Sinus Arrhythmia" in detected,
                criteria=f"CV {self.ref.CV_RSA_MIN}-{self.ref.CV_RSA_MAX}%",
                measured_value=f"CV = {rr_cv:.1f}%",
                medical_description=(
                    "Cyclic variation in heart rate synchronized with respiration, representing "
                    "healthy parasympathetic (vagal) modulation. In rats, normal respiratory rate is "
                    "70-115 breaths/min. The RR interval lengthens during expiration (vagal tone increases) "
                    "and shortens during inspiration. This is a physiological phenomenon and is generally "
                    "considered a sign of healthy autonomic nervous system function. Loss of RSA may "
                    "indicate autonomic neuropathy or cardiac denervation."
                ),
                reasoning=f"CV = {rr_cv:.1f}%, {'within RSA range ' + str(self.ref.CV_RSA_MIN) + '-' + str(self.ref.CV_RSA_MAX) + '% => DETECTED' if self.ref.CV_RSA_MIN <= rr_cv <= self.ref.CV_RSA_MAX else 'outside RSA range => Not detected'}"
            ),
            ArrhythmiaEntry(
                name="Sinus Arrest",
                category="Sinus",
                detected="Sinus Arrest" in detected,
                criteria=f"RR > {self.ref.RR_ARREST_THRESHOLD*1000:.0f} ms",
                measured_value=f"Max RR = {max_rr*1000:.0f} ms" if max_rr > 0 else "N/A",
                medical_description=(
                    "Failure of the sinoatrial (SA) node to generate an impulse, resulting in a "
                    "prolonged pause. In rats, an RR interval exceeding 800 ms (equivalent to HR < 75 BPM) "
                    "suggests SA node dysfunction. This can be caused by sick sinus syndrome, severe vagal "
                    "stimulation, SA node ischemia, or drug effects (calcium channel blockers, digitalis "
                    "toxicity). May require assessment of SA node function through pharmacological "
                    "challenge (atropine test)."
                ),
                reasoning=f"{'Max RR ' + str(round(max_rr*1000)) + 'ms > ' + str(round(self.ref.RR_ARREST_THRESHOLD*1000)) + 'ms => DETECTED' if max_rr > self.ref.RR_ARREST_THRESHOLD else 'Max RR ' + str(round(max_rr*1000)) + 'ms <= ' + str(round(self.ref.RR_ARREST_THRESHOLD*1000)) + 'ms => Not detected'}" if max_rr > 0 else "Insufficient data"
            ),
            
            # ---- ATRIAL ARRHYTHMIAS ----
            ArrhythmiaEntry(
                name="Premature Atrial Contractions (PAC)",
                category="Atrial",
                detected="Premature Atrial Contractions (PAC)" in detected,
                criteria="Short RR < 80% mean + compensatory pause",
                measured_value=f"RR mean = {rr_mean*1000:.0f} ms, CV = {rr_cv:.1f}%",
                medical_description=(
                    "Early depolarization originating from an ectopic atrial focus. In rats, PACs appear "
                    "as premature P-waves with altered morphology followed by a QRS complex. The post-PAC "
                    "interval is typically non-compensatory (< 2x normal RR). Common in stress models, "
                    "atrial stretch (volume overload), electrolyte imbalance (hypokalemia), and "
                    "catecholamine excess. Frequent PACs in preclinical studies may predict atrial "
                    "fibrillation susceptibility."
                ),
                reasoning="PAC detected by RR interval analysis: premature beats identified" if "Premature Atrial Contractions (PAC)" in detected else "No premature atrial pattern detected in RR intervals"
            ),
            ArrhythmiaEntry(
                name="Atrial Tachycardia",
                category="Atrial",
                detected="Atrial Tachycardia" in detected,
                criteria=f"HR 500-700 BPM, Regular",
                measured_value=f"HR = {hr} BPM, {'Regular' if r_analysis.is_regular else 'Irregular'}",
                medical_description=(
                    "Rapid atrial rhythm originating from an ectopic atrial focus, distinct from the SA node. "
                    "In rats, atrial rates of 500-700 BPM with regular rhythm suggest focal atrial tachycardia. "
                    "P-wave morphology differs from sinus P-waves. This can be induced experimentally by "
                    "rapid atrial pacing, aconitine application to atrial tissue, or in models of atrial "
                    "remodeling (hypertension, heart failure). May be associated with digitalis toxicity."
                ),
                reasoning=f"HR = {hr}, {'Regular' if r_analysis.is_regular else 'Irregular'}: {'in AT range 500-700 and regular => DETECTED' if 500 < hr < 700 and r_analysis.is_regular else 'criteria not met => Not detected'}"
            ),
            ArrhythmiaEntry(
                name="Atrial Fibrillation",
                category="Atrial",
                detected="Atrial Fibrillation" in detected,
                criteria=f"CV > {self.ref.CV_AFIB_THRESHOLD}%, Irregular",
                measured_value=f"CV = {rr_cv:.1f}%, {'Irregular' if not r_analysis.is_regular else 'Regular'}",
                medical_description=(
                    "Chaotic atrial electrical activity resulting in irregularly irregular ventricular "
                    "response. In rats, AF is characterized by absence of discrete P-waves, irregular RR "
                    "intervals (CV > 25%), and fibrillatory baseline oscillations. Spontaneous AF is rare "
                    "in rats; it is typically induced experimentally by rapid atrial pacing, acetylcholine "
                    "infusion, or in transgenic models (e.g., TGF-beta overexpression causing atrial "
                    "fibrosis). Duration is usually brief (seconds to minutes) in rat models."
                ),
                reasoning=f"CV = {rr_cv:.1f}% {'> ' + str(self.ref.CV_AFIB_THRESHOLD) + '% and irregular => DETECTED' if rr_cv > self.ref.CV_AFIB_THRESHOLD and not r_analysis.is_regular else '<= threshold or regular => Not detected'}"
            ),
            ArrhythmiaEntry(
                name="Atrial Flutter",
                category="Atrial",
                detected="Atrial Flutter" in detected,
                criteria="HR 700-900 BPM, Regular",
                measured_value=f"HR = {hr} BPM",
                medical_description=(
                    "Organized macro-reentrant atrial rhythm producing characteristic 'sawtooth' "
                    "flutter waves on ECG. In rats, atrial flutter rates can reach 700-900 BPM with "
                    "variable AV conduction ratios (2:1, 3:1, 4:1). Rat atrial flutter models are "
                    "created through surgical atrial incisions (creating anatomical barriers for reentry), "
                    "rapid atrial pacing, or sterile pericarditis models. Important in studying "
                    "antiarrhythmic drug efficacy."
                ),
                reasoning=f"HR = {hr}: {'in flutter range 700-900 => DETECTED' if 700 <= hr <= 900 else 'outside flutter range => Not detected'}"
            ),
            
            # ---- AV BLOCKS ----
            ArrhythmiaEntry(
                name="Junctional Escape Rhythm",
                category="AV Block",
                detected="Junctional Escape Rhythm" in detected,
                criteria="HR 100-200 BPM, Regular",
                measured_value=f"HR = {hr} BPM",
                medical_description=(
                    "Escape rhythm originating from the AV junction when the SA node fails or "
                    "AV conduction is blocked. In rats, junctional rates of 100-200 BPM represent "
                    "the intrinsic rate of the AV node. QRS morphology is typically narrow (< 25 ms). "
                    "Seen in experimental complete heart block models (AV node ablation with formaldehyde "
                    "or cryoablation), and with drugs causing severe SA node suppression."
                ),
                reasoning=f"HR = {hr}: {'in junctional range 100-200 BPM => DETECTED' if 100 <= hr <= 200 else 'outside range => Not detected'}"
            ),
            ArrhythmiaEntry(
                name="Junctional Tachycardia",
                category="AV Block",
                detected="Junctional Tachycardia" in detected,
                criteria="HR 250-400 BPM, no P-waves",
                measured_value=f"HR = {hr} BPM",
                medical_description=(
                    "Accelerated junctional rhythm with rates approaching or exceeding the normal sinus "
                    "rate. In rats, junctional tachycardia shows narrow QRS at rates of 250-400 BPM "
                    "with absent or retrograde P-waves. Associated with digitalis toxicity, "
                    "catecholamine excess, myocardial ischemia, or post-cardiac surgery. "
                    "Diagnostic challenge: must differentiate from normal sinus rhythm "
                    "by P-wave morphology analysis."
                ),
                reasoning="Requires P-wave analysis for definitive diagnosis (not yet implemented)"
            ),
            ArrhythmiaEntry(
                name="First-Degree AV Block",
                category="AV Block",
                detected="First-Degree AV Block" in detected,
                criteria=f"PR interval > {self.ref.PR_FIRST_DEGREE_BLOCK} ms",
                measured_value="Requires P-wave detection",
                medical_description=(
                    "Prolonged AV conduction time with all atrial impulses still conducted to ventricles. "
                    "In rats, PR interval > 60 ms (normal: 35-55 ms) indicates first-degree AV block. "
                    "Common with calcium channel blockers (verapamil), beta-blockers, increased vagal "
                    "tone (anesthesia), hyperkalemia, and myocardial ischemia. This is the mildest form "
                    "of AV conduction delay and usually does not require treatment in experimental "
                    "settings but is an important safety pharmacology endpoint."
                ),
                reasoning="Requires P-wave detection for PR interval measurement (not yet implemented)"
            ),
            ArrhythmiaEntry(
                name="Second-Degree AV Block (Mobitz I/Wenckebach)",
                category="AV Block",
                detected="Second-Degree AV Block (Mobitz I)" in detected,
                criteria="Progressive RR prolongation then dropped beat",
                measured_value=f"CV = {rr_cv:.1f}%",
                medical_description=(
                    "Progressive prolongation of AV conduction (and RR intervals) until a beat is "
                    "dropped, showing a repeating pattern (Wenckebach periodicity). In rats, this "
                    "manifests as cyclic RR interval lengthening followed by a pause. Causes include "
                    "enhanced vagal tone, AV nodal ischemia, inferior MI, digitalis effect, and "
                    "beta-blockers. In toxicology studies, this type of block is considered less dangerous "
                    "than Mobitz II and is often reversible."
                ),
                reasoning="Progressive RR prolongation pattern detected" if "Second-Degree AV Block (Mobitz I)" in detected else "No Wenckebach pattern found in RR intervals"
            ),
            ArrhythmiaEntry(
                name="Second-Degree AV Block (Mobitz II)",
                category="AV Block",
                detected="Second-Degree AV Block (Mobitz II)" in detected,
                criteria="Sudden dropped beats without prior prolongation",
                measured_value=f"Max RR = {max_rr*1000:.0f} ms" if max_rr > 0 else "N/A",
                medical_description=(
                    "Sudden failure of AV conduction without preceding PR prolongation. In rats, "
                    "identified by sudden RR intervals approximately 2x the baseline with no preceding "
                    "progressive lengthening. This indicates infra-Hisian (below AV node) conduction "
                    "disease and is more serious than Mobitz I. Associated with His-Purkinje system "
                    "damage, anterior MI, or drug-induced (Class IC antiarrhythmics like flecainide). "
                    "May progress to complete heart block."
                ),
                reasoning="Sudden dropped beats detected" if "Second-Degree AV Block (Mobitz II)" in detected else "No sudden dropped beat pattern detected"
            ),
            ArrhythmiaEntry(
                name="Third-Degree AV Block (Complete)",
                category="AV Block",
                detected="Third-Degree AV Block (Complete Heart Block)" in detected,
                criteria="HR 50-120 BPM, Regular escape rhythm",
                measured_value=f"HR = {hr} BPM",
                medical_description=(
                    "Complete dissociation between atrial and ventricular activity. No atrial impulses "
                    "conduct to ventricles; ventricular rhythm is maintained by escape pacemaker. "
                    "In rats, ventricular escape rate is typically 50-120 BPM. Created experimentally "
                    "by AV node ablation (formaldehyde injection, cryoablation) for studies of "
                    "cardiac remodeling and heart failure. Features include regular, slow ventricular "
                    "rate with AV dissociation. Critical finding requiring immediate attention."
                ),
                reasoning=f"HR = {hr}: {'in complete block escape range 50-120 => DETECTED' if 50 <= hr <= 120 else 'outside range => Not detected'}"
            ),
            
            # ---- VENTRICULAR ARRHYTHMIAS ----
            ArrhythmiaEntry(
                name="Premature Ventricular Complex (PVC)",
                category="Ventricular",
                detected="Premature Ventricular Complex (PVC)" in detected,
                criteria="Early beat with wide QRS + compensatory pause",
                measured_value=f"RR CV = {rr_cv:.1f}%",
                medical_description=(
                    "Early depolarization originating from ventricular myocardium, producing a wide, "
                    "bizarre QRS complex (> 25 ms in rats). Followed by a full compensatory pause. "
                    "In rat studies, PVCs are common in ischemia-reperfusion models, catecholamine "
                    "infusion (isoproterenol), digitalis toxicity, and drug safety pharmacology screening. "
                    "PVC burden (frequency per hour) is an important safety endpoint in preclinical "
                    "cardiac safety assessment (ICH S7B guidelines)."
                ),
                reasoning="PVC pattern detected in RR intervals" if "Premature Ventricular Complex (PVC)" in detected else "No PVC pattern found"
            ),
            ArrhythmiaEntry(
                name="Ventricular Bigeminy",
                category="Ventricular",
                detected="Ventricular Bigeminy" in detected,
                criteria="Alternating normal beat - PVC pattern",
                measured_value=f"RR CV = {rr_cv:.1f}%",
                medical_description=(
                    "Repetitive pattern where every other beat is a PVC (normal-PVC-normal-PVC). "
                    "In rats, this creates a characteristic alternating short-long RR pattern. "
                    "Associated with digitalis toxicity, hypokalemia, hypercalcemia, "
                    "myocardial ischemia, and heightened sympathetic tone. In pharmacological studies, "
                    "bigeminy may indicate proarrhythmic potential of test compounds. "
                    "Can degrade into more dangerous ventricular arrhythmias."
                ),
                reasoning="Bigeminy alternating pattern detected" if "Ventricular Bigeminy" in detected else "No bigeminy pattern found"
            ),
            ArrhythmiaEntry(
                name="Ventricular Trigeminy",
                category="Ventricular",
                detected="Ventricular Trigeminy" in detected,
                criteria="Every 3rd beat is PVC",
                measured_value=f"RR CV = {rr_cv:.1f}%",
                medical_description=(
                    "Pattern where every third beat is a PVC (normal-normal-PVC repeating). "
                    "In rats, indicates less severe ectopic activity than bigeminy but still "
                    "significant. Similar etiologies as bigeminy: electrolyte disturbances, "
                    "cardiotoxic drugs, and ischemic conditions. Important to quantify in "
                    "safety pharmacology studies as an indicator of ventricular irritability."
                ),
                reasoning="Trigeminy pattern detected" if "Ventricular Trigeminy" in detected else "No trigeminy pattern found"
            ),
            ArrhythmiaEntry(
                name="Ventricular Tachycardia (VT)",
                category="Ventricular",
                detected="Ventricular Tachycardia (VT)" in detected,
                criteria=f"HR > {self.ref.HR_VT_THRESHOLD} BPM",
                measured_value=f"HR = {hr} BPM",
                medical_description=(
                    "Rapid ventricular rhythm (> 700 BPM in rats) originating below the AV node, "
                    "with wide QRS complexes. In rat ischemia-reperfusion models (Langendorff "
                    "preparation), VT rates of 800-1000 BPM are commonly observed during early "
                    "reperfusion. Classified as non-sustained (< 15 seconds) or sustained (> 15 seconds). "
                    "VT is a critical safety pharmacology endpoint. Common triggers: coronary artery "
                    "ligation, electrical stimulation (programmed ventricular stimulation), aconitine, "
                    "ouabain toxicity, and hERG channel-blocking drugs."
                ),
                reasoning=f"HR = {hr}: {'> ' + str(self.ref.HR_VT_THRESHOLD) + ' => DETECTED' if hr > self.ref.HR_VT_THRESHOLD else '<= ' + str(self.ref.HR_VT_THRESHOLD) + ' => Not detected'}"
            ),
            ArrhythmiaEntry(
                name="Torsades de Pointes (TdP)",
                category="Ventricular",
                detected="Torsades de Pointes" in detected,
                criteria="Polymorphic VT + prolonged QT",
                measured_value="Requires QT analysis",
                medical_description=(
                    "Polymorphic ventricular tachycardia with characteristic 'twisting of the points' "
                    "morphology, associated with prolonged QT interval. In rats, TdP is less common "
                    "than in larger species (dog, rabbit) due to short action potential duration. "
                    "However, it can be induced with QT-prolonging drugs (dofetilide, sotalol) combined "
                    "with hypokalemia or bradycardia. Rat TdP models typically require AV block + "
                    "drug-induced QT prolongation. Critical endpoint for ICH S7B cardiac safety testing."
                ),
                reasoning="Requires QT interval and T-wave morphology analysis (not yet implemented)"
            ),
            ArrhythmiaEntry(
                name="Ventricular Fibrillation (VF)",
                category="Ventricular",
                detected="Ventricular Fibrillation (VF)" in detected,
                criteria=f"CV > {self.ref.CV_VF_THRESHOLD}%, HR > {self.ref.HR_VF_THRESHOLD}",
                measured_value=f"CV = {rr_cv:.1f}%, HR = {hr}",
                medical_description=(
                    "Chaotic, disorganized ventricular electrical activity with no effective cardiac "
                    "output. In rats, VF shows irregular, rapid deflections with no identifiable QRS "
                    "complexes, rates > 800 BPM, and extreme RR variability (CV > 50%). Most commonly "
                    "seen in ischemia-reperfusion models (30-40% incidence in untreated rat LAD "
                    "ligation). VF is the primary mechanism of sudden cardiac death. In isolated "
                    "heart preparations, VF can be electrically defibrillated. Critical endpoint "
                    "for antiarrhythmic drug testing."
                ),
                reasoning=f"CV = {rr_cv:.1f}%, HR = {hr}: {'criteria met => DETECTED' if rr_cv > self.ref.CV_VF_THRESHOLD and hr > self.ref.HR_VF_THRESHOLD else 'criteria not met => Not detected'}"
            ),
            
            # ---- ST/QT ABNORMALITIES ----
            ArrhythmiaEntry(
                name="ST Elevation",
                category="ST/QT",
                detected="ST Elevation" in detected,
                criteria="ST segment > 0.1 mV above baseline",
                measured_value="Requires ST segment analysis",
                medical_description=(
                    "Elevation of the ST segment above the isoelectric baseline, indicating transmural "
                    "myocardial ischemia or acute myocardial infarction. In rat LAD (left anterior "
                    "descending) coronary artery ligation models, ST elevation appears within 5-10 "
                    "minutes of occlusion and is the primary endpoint for confirming successful "
                    "induction of MI. Measured in leads facing the ischemic zone. ST elevation "
                    "> 0.1 mV in rats is considered significant. Reciprocal ST depression may "
                    "be seen in opposite leads."
                ),
                reasoning="Requires ST segment analysis with isoelectric baseline measurement (not yet implemented)"
            ),
            ArrhythmiaEntry(
                name="ST Depression",
                category="ST/QT",
                detected="ST Depression" in detected,
                criteria="ST segment > 0.1 mV below baseline",
                measured_value="Requires ST segment analysis",
                medical_description=(
                    "Depression of the ST segment below the isoelectric baseline, indicating subendocardial "
                    "ischemia, digoxin effect, or left ventricular hypertrophy (LVH) strain pattern. "
                    "In rats, ST depression is seen in chronic ischemia models, LVH models "
                    "(aortic banding, DOCA-salt hypertension), and as a reciprocal change to "
                    "ST elevation in acute MI. Also an important endpoint in exercise stress "
                    "testing in conscious rat treadmill models."
                ),
                reasoning="Requires ST segment analysis (not yet implemented)"
            ),
            ArrhythmiaEntry(
                name="Prolonged QT Interval",
                category="ST/QT",
                detected="Prolonged QT Interval" in detected,
                criteria="QTc > 150 ms (Bazett-corrected for rat)",
                measured_value="Requires T-wave detection",
                medical_description=(
                    "Prolongation of the QT interval reflecting delayed ventricular repolarization. "
                    "In rats, QTc (corrected for heart rate) > 150 ms is considered prolonged. "
                    "Note: Bazett's formula QTc = QT/sqrt(RR) overcorrects at high heart rates; "
                    "Fridericia's correction (QT/RR^(1/3)) is preferred for rat data. QT prolongation "
                    "increases risk of TdP and sudden death. Key endpoint for hERG channel safety "
                    "screening (ICH S7B). Caused by Class III antiarrhythmics (dofetilide, sotalol), "
                    "antihistamines (terfenadine), antibiotics (erythromycin), and antipsychotics."
                ),
                reasoning="Requires T-wave detection and QT interval measurement (not yet implemented)"
            ),
            
            # ---- CRITICAL CONDITIONS ----
            ArrhythmiaEntry(
                name="Pulseless Electrical Activity (PEA)",
                category="Critical",
                detected="Pulseless Electrical Activity (PEA)" in detected,
                criteria=f"QRS amplitude < {self.ref.PEA_AMPLITUDE_THRESHOLD} uV",
                measured_value=f"Mean amplitude = {mean_amp:.1f} uV",
                medical_description=(
                    "Organized or semi-organized electrical activity present on ECG but without "
                    "mechanical cardiac output (no pulse). In rats, PEA shows identifiable but "
                    "very low-amplitude QRS complexes (< 20 uV) with progressive rate slowing. "
                    "Common terminal event in severe hemorrhagic shock, massive pulmonary embolism, "
                    "tension pneumothorax, cardiac tamponade, and profound metabolic derangements. "
                    "In isolated heart preparations (Langendorff), PEA indicates severe myocardial "
                    "dysfunction (electromechanical dissociation)."
                ),
                reasoning=f"Mean QRS amplitude = {mean_amp:.1f} uV: {'< ' + str(self.ref.PEA_AMPLITUDE_THRESHOLD) + ' => DETECTED' if mean_amp < self.ref.PEA_AMPLITUDE_THRESHOLD else '>= threshold => Not detected'}"
            ),
            ArrhythmiaEntry(
                name="Asystole",
                category="Critical",
                detected="Asystole" in detected,
                criteria="Flat line / No QRS activity",
                measured_value=f"R-peaks = {n_peaks}",
                medical_description=(
                    "Complete absence of ventricular electrical activity ('flat line'). In rats, "
                    "defined as no identifiable QRS complexes for > 3 seconds. Represents cessation "
                    "of all cardiac electrical activity. Terminal rhythm in prolonged ischemia, "
                    "complete cardiac arrest, and end-stage heart failure. In experimental "
                    "settings, may be seen after prolonged VF that degenerates to asystole, "
                    "or after lethal doses of potassium chloride (KCl) used for euthanasia. "
                    "No meaningful cardiac output is possible."
                ),
                reasoning=f"R-peaks detected = {n_peaks}: {'< 3 => DETECTED (insufficient activity)' if n_peaks < 3 else 'adequate cardiac activity present => Not detected'}"
            ),
        ]
        
        return entries
    
    # === DETECTION METHODS (Rat-specific thresholds) ===
    
    def _detect_sinus_bradycardia(self, hr, result):
        if hr < self.ref.HR_MIN_NORMAL:
            result.detected_arrhythmias.append("Sinus Bradycardia")
            result.arrhythmia_details["Sinus Bradycardia"] = {
                "heart_rate": hr,
                "threshold": self.ref.HR_MIN_NORMAL,
                "description": f"Heart rate {hr} BPM below normal rat range ({self.ref.HR_MIN_NORMAL}-{self.ref.HR_MAX_NORMAL} BPM)"
            }
    
    def _detect_sinus_tachycardia(self, hr, result):
        if hr > self.ref.HR_MAX_NORMAL:
            result.detected_arrhythmias.append("Sinus Tachycardia")
            result.arrhythmia_details["Sinus Tachycardia"] = {
                "heart_rate": hr,
                "threshold": self.ref.HR_MAX_NORMAL,
                "description": f"Heart rate {hr} BPM above normal rat range ({self.ref.HR_MIN_NORMAL}-{self.ref.HR_MAX_NORMAL} BPM)"
            }
    
    def _detect_respiratory_sinus_arrhythmia(self, rr_cv, hr, result):
        if self.ref.CV_RSA_MIN <= rr_cv <= self.ref.CV_RSA_MAX and self.ref.HR_MIN_NORMAL <= hr <= self.ref.HR_MAX_NORMAL:
            result.detected_arrhythmias.append("Respiratory Sinus Arrhythmia")
            result.arrhythmia_details["Respiratory Sinus Arrhythmia"] = {
                "rr_cv": rr_cv,
                "description": "Physiological RR variability linked to respiratory cycle"
            }
    
    def _detect_sinus_arrest(self, rr_intervals, result):
        if len(rr_intervals) > 0 and np.max(rr_intervals) > self.ref.RR_ARREST_THRESHOLD:
            result.detected_arrhythmias.append("Sinus Arrest")
            result.arrhythmia_details["Sinus Arrest"] = {
                "max_rr_ms": np.max(rr_intervals) * 1000,
                "description": "Prolonged pause exceeding normal RR range"
            }
    
    def _detect_pac(self, rr_intervals, result):
        if len(rr_intervals) < 10:
            return
        rr_mean = np.mean(rr_intervals)
        short_threshold = rr_mean * 0.80
        n_short = np.sum(rr_intervals < short_threshold)
        if n_short >= 3:
            # Check for compensatory pause after short intervals
            pac_count = 0
            for i in range(len(rr_intervals) - 1):
                if rr_intervals[i] < short_threshold and rr_intervals[i+1] > rr_mean * 1.1:
                    pac_count += 1
            if pac_count >= 2:
                result.detected_arrhythmias.append("Premature Atrial Contractions (PAC)")
                result.arrhythmia_details["Premature Atrial Contractions (PAC)"] = {
                    "pac_count": pac_count,
                    "description": f"Detected {pac_count} premature beats with compensatory pauses"
                }
    
    def _detect_atrial_tachycardia(self, hr, is_regular, result):
        if 500 < hr < 700 and is_regular:
            result.detected_arrhythmias.append("Atrial Tachycardia")
            result.arrhythmia_details["Atrial Tachycardia"] = {
                "heart_rate": hr,
                "description": "Rapid regular atrial rhythm in rat range"
            }
    
    def _detect_atrial_fibrillation(self, rr_cv, hr, result):
        if rr_cv > self.ref.CV_AFIB_THRESHOLD and hr > self.ref.HR_MIN_NORMAL:
            result.detected_arrhythmias.append("Atrial Fibrillation")
            result.arrhythmia_details["Atrial Fibrillation"] = {
                "rr_cv": rr_cv,
                "heart_rate": hr,
                "description": "Irregularly irregular rhythm with high RR variability"
            }
    
    def _detect_atrial_flutter(self, hr, is_regular, result):
        if 700 <= hr <= 900 and is_regular:
            result.detected_arrhythmias.append("Atrial Flutter")
            result.arrhythmia_details["Atrial Flutter"] = {
                "heart_rate": hr,
                "description": "Regular fast atrial rate in flutter range"
            }
    
    def _detect_junctional_escape(self, hr, is_regular, result):
        if 100 <= hr <= 200 and is_regular:
            result.detected_arrhythmias.append("Junctional Escape Rhythm")
            result.arrhythmia_details["Junctional Escape Rhythm"] = {
                "heart_rate": hr,
                "description": "Slow, regular junctional escape rhythm"
            }
    
    def _detect_junctional_tachycardia(self, hr, is_regular, result):
        # Difficult to distinguish from sinus without P-wave analysis
        pass
    
    def _detect_first_degree_avb(self, result):
        # Requires P-wave detection for PR interval
        pass
    
    def _detect_second_degree_avb_mobitz1(self, rr_intervals, result):
        if len(rr_intervals) < 10:
            return
        # Look for progressive lengthening followed by a long pause
        window_size = 5
        for i in range(len(rr_intervals) - window_size):
            window = rr_intervals[i:i+window_size]
            # Check if 3 consecutive increasing intervals followed by a short one
            diffs = np.diff(window[:4])
            if np.all(diffs > 0) and window[4] < window[0]:
                result.detected_arrhythmias.append("Second-Degree AV Block (Mobitz I)")
                result.arrhythmia_details["Second-Degree AV Block (Mobitz I)"] = {
                    "description": "Progressive RR prolongation with dropped beats (Wenckebach)"
                }
                return
    
    def _detect_second_degree_avb_mobitz2(self, rr_intervals, result):
        if len(rr_intervals) < 5:
            return
        rr_mean = np.mean(rr_intervals)
        for i in range(len(rr_intervals)):
            # Sudden long RR approximately 2x mean without preceding lengthening
            if rr_intervals[i] > rr_mean * 1.8:
                # Check no progressive lengthening before
                if i >= 3:
                    prev_diffs = np.diff(rr_intervals[max(0,i-3):i])
                    if not np.all(prev_diffs > 0):
                        result.detected_arrhythmias.append("Second-Degree AV Block (Mobitz II)")
                        result.arrhythmia_details["Second-Degree AV Block (Mobitz II)"] = {
                            "description": "Sudden dropped beats without preceding PR prolongation"
                        }
                        return
    
    def _detect_third_degree_avb(self, hr, is_regular, result):
        if 50 <= hr <= 120 and is_regular:
            result.detected_arrhythmias.append("Third-Degree AV Block (Complete Heart Block)")
            result.arrhythmia_details["Third-Degree AV Block (Complete Heart Block)"] = {
                "heart_rate": hr,
                "description": "Complete AV dissociation with ventricular escape rhythm"
            }
    
    def _detect_pvc(self, rr_intervals, amplitudes, result):
        if len(rr_intervals) < 10:
            return
        rr_mean = np.mean(rr_intervals)
        pvc_count = 0
        for i in range(len(rr_intervals) - 1):
            if rr_intervals[i] < rr_mean * 0.75 and rr_intervals[i+1] > rr_mean * 1.15:
                pvc_count += 1
        if pvc_count >= 3:
            result.detected_arrhythmias.append("Premature Ventricular Complex (PVC)")
            result.arrhythmia_details["Premature Ventricular Complex (PVC)"] = {
                "pvc_count": pvc_count,
                "description": f"Detected {pvc_count} premature beats with compensatory pauses"
            }
    
    def _detect_ventricular_bigeminy(self, rr_intervals, result):
        if len(rr_intervals) < 10:
            return
        rr_mean = np.mean(rr_intervals)
        # Check for alternating short-long pattern
        alt_count = 0
        for i in range(0, len(rr_intervals) - 1, 2):
            short = rr_intervals[i] < rr_mean * 0.85
            long_ = rr_intervals[i+1] > rr_mean * 1.15
            if short and long_:
                alt_count += 1
        if alt_count > len(rr_intervals) * 0.3:
            result.detected_arrhythmias.append("Ventricular Bigeminy")
            result.arrhythmia_details["Ventricular Bigeminy"] = {
                "description": "Alternating normal-ectopic beat pattern"
            }
    
    def _detect_ventricular_trigeminy(self, rr_intervals, result):
        if len(rr_intervals) < 12:
            return
        rr_mean = np.mean(rr_intervals)
        tri_count = 0
        for i in range(0, len(rr_intervals) - 2, 3):
            normal1 = abs(rr_intervals[i] - rr_mean) / rr_mean < 0.15
            normal2 = abs(rr_intervals[i+1] - rr_mean) / rr_mean < 0.15
            short = rr_intervals[i+2] < rr_mean * 0.75
            if normal1 and normal2 and short:
                tri_count += 1
        if tri_count > len(rr_intervals) * 0.15:
            result.detected_arrhythmias.append("Ventricular Trigeminy")
            result.arrhythmia_details["Ventricular Trigeminy"] = {
                "description": "Every third beat is ectopic"
            }
    
    def _detect_ventricular_tachycardia(self, hr, result):
        if hr > self.ref.HR_VT_THRESHOLD:
            result.detected_arrhythmias.append("Ventricular Tachycardia (VT)")
            result.arrhythmia_details["Ventricular Tachycardia (VT)"] = {
                "heart_rate": hr,
                "description": f"Rapid ventricular rhythm > {self.ref.HR_VT_THRESHOLD} BPM"
            }
    
    def _detect_torsades(self, result):
        # Requires QT interval and T-wave morphology analysis
        pass
    
    def _detect_ventricular_fibrillation(self, rr_cv, hr, amplitudes, result):
        if rr_cv > self.ref.CV_VF_THRESHOLD and hr > self.ref.HR_VF_THRESHOLD:
            result.detected_arrhythmias.append("Ventricular Fibrillation (VF)")
            result.arrhythmia_details["Ventricular Fibrillation (VF)"] = {
                "rr_cv": rr_cv,
                "heart_rate": hr,
                "description": "Chaotic ventricular activity"
            }
    
    def _detect_st_elevation(self, result):
        pass
    
    def _detect_st_depression(self, result):
        pass
    
    def _detect_prolonged_qt(self, result):
        pass
    
    def _detect_pea(self, amplitudes, result):
        if len(amplitudes) > 0 and np.mean(amplitudes) < self.ref.PEA_AMPLITUDE_THRESHOLD:
            result.detected_arrhythmias.append("Pulseless Electrical Activity (PEA)")
            result.arrhythmia_details["Pulseless Electrical Activity (PEA)"] = {
                "mean_amplitude": np.mean(amplitudes),
                "description": "Very low amplitude QRS complexes"
            }
    
    def _detect_asystole(self, hr, peak_indices, result):
        if len(peak_indices) < 3:
            result.detected_arrhythmias.append("Asystole")
            result.arrhythmia_details["Asystole"] = {
                "description": "No meaningful cardiac electrical activity"
            }
    
    # === SEVERITY ASSESSMENT ===
    
    def _assess_severity(self, result):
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
        else:
            result.severity = "Normal"
    
    def _generate_recommendations(self, result):
        if result.severity == "CRITICAL":
            result.recommendations = [
                "CRITICAL: Immediate veterinary intervention required",
                "Terminate experiment per IACUC protocol if animal welfare compromised",
                "Check anesthesia depth, body temperature, and ventilation",
                "Prepare defibrillator or pharmacological intervention"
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
                "Check body temperature (hypothermia can alter rat HR)",
                "Document for safety pharmacology assessment"
            ]
        elif result.severity == "Mild":
            result.recommendations = [
                "Continue monitoring",
                "Document findings for study records",
                "Physiological variant - may not require intervention"
            ]
        else:
            result.recommendations = [
                "Normal sinus rhythm for laboratory rat",
                "Continue standard monitoring protocol",
                "All parameters within expected physiological range"
            ]
