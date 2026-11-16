import os
import sys
import nicegui
import PyInstaller.__main__

def build():
    print("========================================")
    print("   Saber ECG - Application Builder V2")
    print("========================================")
    
    # Paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    nicegui_dir = os.path.dirname(nicegui.__file__)
    modules_dir = os.path.join(base_dir, "modules")

    print(f"Base Dir: {base_dir}")
    print(f"NiceGUI Dir: {nicegui_dir}")

    # Check Sample dir
    sample_dir = os.path.join(base_dir, "Sample")

    import adi
    adi_dir = os.path.dirname(adi.__file__)

    add_data = [
        f"--add-data={nicegui_dir}{os.pathsep}nicegui",
        f"--add-data={adi_dir}{os.pathsep}adi",
        f"--add-data={modules_dir}{os.pathsep}modules",
        f"--add-data={sample_dir}{os.pathsep}Sample",
        f"--add-data={os.path.join(base_dir, 'saber_icon.png')}{os.pathsep}.", # Bundle Icon
    ]
    
    # Build Arguments
    args = [
        "saber_nicegui.py", # Main Script
        "--name=SaberECG",
        "--onefile",
        f"--icon={os.path.join(base_dir, 'saber_icon.ico')}", # EXE Icon
        "--windowed", # Windowed mode: No terminal / console window
        "--clean",
        "--noconfirm",
    ] + add_data + [
        # Hidden Imports (Critical for Science Libs)
        "--hidden-import=adi",
        "--hidden-import=scipy.signal",
        "--hidden-import=scipy.io",
        "--hidden-import=scipy.special",
        "--hidden-import=scipy.integrate",
        "--hidden-import=scipy.interpolate",
        "--hidden-import=scipy.stats",
        "--hidden-import=plotly",
        "--hidden-import=plotly.graph_objects",
        "--hidden-import=plotly.io",
        "--hidden-import=pandas",
        "--hidden-import=openpyxl",
        "--hidden-import=webview", # pywebview
        "--hidden-import=webview.platforms.winforms",
        "--hidden-import=webview.platforms.edgechromium",
        "--hidden-import=webview.platforms.mshtml",
        "--hidden-import=pythonnet", # needed for pywebview on windows
        "--hidden-import=clr",       # needed for pythonnet
        "--hidden-import=tkinter",
        "--hidden-import=tkinter.filedialog",
        
        # Application Modules
        "--hidden-import=modules",
        "--hidden-import=modules.storage_paths",
        "--hidden-import=modules.data_loader",
        "--hidden-import=modules.ecg_analysis",
        "--hidden-import=modules.arrhythmia_detection",
        "--hidden-import=modules.advanced_research",
        "--hidden-import=modules.report_generator",
        "--hidden-import=modules.scientific_references",
        "--hidden-import=modules.custom_arrhythmia_builder",
        "--hidden-import=modules.studio_workspace",
        "--hidden-import=modules.dossier_workspace",
        "--hidden-import=modules.ui",
        "--hidden-import=modules.ui.theme",
        "--hidden-import=modules.ui.state",
        "--hidden-import=modules.ui.export_service",
        "--hidden-import=modules.ui.service",
        "--hidden-import=modules.ui.components.header",
        "--hidden-import=modules.ui.components.time_window_bar",
        "--hidden-import=modules.ui.components.charts",
        "--hidden-import=modules.ui.components.sidebar",
        "--hidden-import=modules.ui.components.footer",
        "--hidden-import=modules.ui.dialogs.builder_dialog",
        "--hidden-import=modules.ui.dialogs.matrix_dialog",
        "--hidden-import=modules.ui.dialogs.file_picker_dialog",
        "--hidden-import=modules.ui.dialogs.metadata_dialog",
        "--hidden-import=modules.ui.dialogs.references_dialog",
    ]

    print("Running PyInstaller...")
    try:
        PyInstaller.__main__.run(args)
        print("[SUCCESS] Build likely successful. Check dist/SaberECG.exe")
    except Exception as e:
        print(f"[ERROR] Build failed: {e}")

if __name__ == "__main__":
    build()
