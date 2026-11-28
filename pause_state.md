# Dakhm3 Pause State Snapshot (Ag04 Jesse)
**Timestamp:** 2026-11-16T16:04:00Z
**Project:** Dr. Saber Rat ECG Analysis (v6.0.2)
**Trigger:** Sovereign Pause Directive («توقف») from Commander Behrang

---

## 1. Current Task & File in Progress
- **Refactoring:** Decomposition of monolithic `saber_nicegui.py` (~1450 lines) into decoupled single-responsibility modules under `modules/ui/` following SOLID principles.
- **Completed Components:**
  - `modules/storage_paths.py`: Win32 `SHGetFolderPathW` for dynamic user Documents path resolution across any Windows machine.
  - `modules/ui/theme.py`: UI Theme palette SSOT.
  - `modules/ui/state.py`: Centralized reactive `AppState` (`S`), `DataLoader` (`loader`), and `_ui` registry with re-entrancy prevention (`is_loading` guard).
  - `modules/ui/export_service.py`: Dynamic export and native Windows "Save As" handlers (`Export Report Excel As...`, `Save Raw Signal As...`).
  - `modules/ui/dialogs/builder_dialog.py`: Custom Arrhythmia Builder dialog (`no-wrap`, `min-h-0`).
  - `modules/ui/dialogs/matrix_dialog.py`: 25 Rat Arrhythmia Matrix dialog (`no-wrap`, `min-h-0`).
  - `modules/ui/dialogs/file_picker_dialog.py`: ADI file selection dialog.
  - `modules/ui/dialogs/metadata_dialog.py`: Channel metadata dialog.
  - `modules/studio_workspace.py` & `modules/dossier_workspace.py`: Layout fixes for builder & dossier tabs.
  - Splitter & Dialog CSS fixes: Solved horizontal panel collapse and dialog flex-wrap clipping bugs.

---

## 2. Half-Finished Items
1. **Pending UI Modules Extraction:**
   - `modules/ui/dialogs/references_dialog.py`: Scientific references dialog.
   - `modules/ui/service.py`: Signal analysis pipeline & state synchronization.
   - `modules/ui/components/header.py`: Top bar.
   - `modules/ui/components/time_window_bar.py`: Time window controller (needs spacing fix for `From:` / `To:` inputs seen in image 2).
   - `modules/ui/components/charts.py`: Main waveform chart & research sub-tabs.
   - `modules/ui/components/sidebar.py`: Metric cards (needs spacing fix for `Signal Quality` / `Lambeth Score` overlap seen in image 5).
   - `modules/ui/components/footer.py`: Footer status bar.
   - `saber_nicegui.py`: Final trimming to clean ~150-line entry point.
2. **Scientific Dossier:**
   - Academic writeup by Heinrich (`B3hgents/Ag18/SCIENTIFIC_ARRHYTHMIA_DETECTION_ALGORITHMS.md`) detailing mathematical predicates for all 25 rat arrhythmias based on codebase.
3. **Packaging:**
   - Regenerating PyInstaller standalone executable `dist/SaberECG.exe` for v6.0.2.

---

## 3. Immediate Next Step Upon Resumption
- Resume extraction of `modules/ui/service.py` and UI component submodules, fix the two visual label overlap glitches (`time_window_bar` and `sidebar`), verify the clean orchestrator with headless CDP tests, and deliver Heinrich's scientific dossier.
