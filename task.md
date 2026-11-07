# Simple Saber Project Tasks

- [x] Clean up workspace <!-- id: clean -->
- [x] Create `saber_app.py` (Single file solution) <!-- id: app -->
  - [x] Implement `try_read_adicht` (Attempt real read, fallback to mock) <!-- id: reader -->
    - [x] Implement Simple GUI (Flet) <!-- id: gui -->
    - [x] Implement Signal Processing (Filter/Peaks) <!-- id: process -->
- [x] Create `run_saber.bat` for Python 3.13 <!-- id: bat -->
- [x] Verify with `Sample.adicht` (Fallback to Matplotlib) <!-- id: verify -->

## Phase 2: Real File Reading (Completed ✅)

- [x] Fix ADI Library Import (Switched to Python 3.12) <!-- id: adi_fix -->
- [x] Test reading Sample.adicht and Sample 2.adicht <!-- id: test_samples -->
- [x] Update saber_app.py to read real files <!-- id: real_read -->
- [x] Implement file selection (Command-line args) <!-- id: file_select -->
- [x] Final verification with Sample 2.adicht <!-- id: final_verify -->

## Phase 3: Advanced ECG Analysis (Completed ✅)

### 3.1 R-Peak Analysis

- [x] Calculate RR intervals <!-- id: rr_intervals -->
- [x] Display RR statistics (mean, std, CV) <!-- id: rr_stats -->
- [x] Check rhythm regularity <!-- id: rhythm_check -->
- [x] Measure R-peak amplitudes <!-- id: r_amplitude -->

### 3.2 P-Wave Detection (In Development)

- [/] Implement P-wave detection algorithm <!-- id: p_detect -->
- [ ] Calculate PP intervals <!-- id: pp_intervals -->
- [ ] Calculate PR intervals <!-- id: pr_intervals -->
- [ ] Measure P-wave amplitudes <!-- id: p_amplitude -->

## Phase 4: Arrhythmia Detection (Completed ✅)

- [x] Implement 25 arrhythmia detection algorithms <!-- id: arr_detect -->
- [x] Rat-specific thresholds (HR 250-500 normal) <!-- id: rat_thresholds -->
- [x] Detailed analysis dialog (6-column table) <!-- id: detail_dialog -->
- [x] Medical descriptions for all arrhythmias <!-- id: medical_desc -->
- [x] Severity assessment & recommendations <!-- id: severity -->
- [x] Fix Close button on modal <!-- id: fix_close -->
- [x] Excel export (3 sheets) <!-- id: excel_export -->

## Phase 5: File Loading (Completed ✅)

- [x] Implement file loading solution (FilePicker) <!-- id: file_load -->
- [x] Test with multiple .adicht files <!-- id: test_files -->
- [x] Add "Open File" button to main chart (Fixed Async/Sync)
- [x] Refactor Codebase (Modularization) <!-- id: refactor --> `[Completed]`

## Phase 5.5: UI Migration (Replacing Flet) <!-- id: migration -->

- [x] Research & Select Stable UI Framework (PyQt6 / NiceGUI) <!-- id: select_ui -->
- [x] Port Core Logic (Chart, Analysis) <!-- id: port_core -->
- [x] Re-implement FilePicker (Standard Dialog) <!-- id: port_filepicker -->
- [x] Quality Assurance & Stability Testing <!-- id: qa_migration -->

## Phase 6: MVP Deployment (Standalone Executable)

- [x] **6.1 Preparation**
  - [x] 6.1.1 Modify `saber_nicegui.py` (Added `freeze_support`)
  - [x] 6.1.2 Create `build_saber.py`
  - [x] 6.1.3 Install PyInstaller
- [x] **6.2 Packaging**
  - [x] 6.2.1 Run `build_saber.py`
  - [x] 6.2.2 Verify EXE functionality
- [x] **6.3 Delivery**
  - [x] 6.3.1 Create distribution content (`README_DIST.txt`)
  - [x] 6.3.2 Zip final package <!-- id: zip_package -->

## Phase 7: Multi-Channel Support (Post-MVP)

- [ ] Read all channels from file <!-- id: read_channels -->
- [ ] Display channel list with names/units <!-- id: channel_list -->
- [ ] Channel selection UI <!-- id: channel_select -->
- [ ] Multi-channel plot view <!-- id: multi_plot -->

## Phase 7: Multi-Record Support

- [ ] Detect number of records <!-- id: detect_records -->
- [ ] Record navigation (Next/Prev) <!-- id: record_nav -->
- [ ] Record selection UI <!-- id: record_select -->

## Phase 8: Metadata & Export

- [ ] Display file/channel metadata <!-- id: metadata -->
- [ ] CSV Export functionality <!-- id: csv_export -->
- [ ] Advanced filters UI <!-- id: filters_ui -->

## Phase 11: Dr. Saber's Advanced Research Suite (NeuroKit2)

- [ ] Signal Quality Assessment (SQI) <!-- id: sqi -->
- [ ] Wave Delineation (P, Q, S, T) <!-- id: wave_del -->
- [ ] HRV Analysis (Time/Freq) <!-- id: hrv -->
- [ ] ECG-Derived Respiration (EDR) <!-- id: edr -->
