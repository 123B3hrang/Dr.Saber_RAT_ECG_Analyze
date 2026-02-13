import os

def create_backup():
    files = [
        "saber_nicegui.py",
        "build_saber.py",
        "generate_icon.py",
        "modules/arrhythmia_detection.py",
        "modules/data_loader.py",
        "modules/ecg_analysis.py",
        "modules/file_manager.py",
        "modules/report_generator.py",
        "dist/README.txt",
        "task.md"
    ]
    
    output_file = "DrSaber_Project.b3haic"
    
    with open(output_file, "w", encoding="utf-8") as out:
        out.write("# Dr. Saber Project Backup\n")
        out.write(f"# Generated: {os.path.basename(output_file)}\n\n")
        
        for fpath in files:
            if os.path.exists(fpath):
                out.write(f"=== FILE: {fpath} ===\n")
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        out.write(f.read())
                except Exception as e:
                    out.write(f"Error reading file: {e}")
                out.write("\n\n")
            else:
                out.write(f"=== FILE NOT FOUND: {fpath} ===\n\n")

    print(f"Created {output_file}")

if __name__ == "__main__":
    create_backup()
