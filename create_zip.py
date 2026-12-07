import os
import zipfile
from pathlib import Path

def create_project_zip():
    base_dir = Path(r"C:\Users\annap\.gemini\antigravity\scratch\classcheck")
    output_zip_1 = Path(r"C:\Users\annap\.gemini\antigravity\scratch\ClassCheck_Project_Tamalampudi_Annapurrna.zip")
    output_zip_2 = base_dir / "ClassCheck_Project_Tamalampudi_Annapurrna.zip"

    # Files / Folders to exclude
    exclude_dirs = {"node_modules", "__pycache__", ".git", ".vscode", ".idea"}
    exclude_extensions = {".pyc", ".pyo", ".tmp"}

    print("Creating ClassCheck Project ZIP archive...")

    def should_exclude(path: Path):
        for part in path.parts:
            if part in exclude_dirs:
                return True
        if path.suffix.lower() in exclude_extensions:
            return True
        if path.name.endswith(".zip"):
            return True
        return False

    with zipfile.ZipFile(output_zip_1, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(base_dir):
            root_path = Path(root)
            
            # Prune excluded dirs
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            for file in files:
                file_path = root_path / file
                if should_exclude(file_path):
                    continue
                
                # Relative path inside the archive with root folder 'ClassCheck'
                rel_path = file_path.relative_to(base_dir.parent)
                zipf.write(file_path, arcname=str(rel_path))

    # Also save a copy inside classcheck/ directory
    import shutil
    shutil.copy2(output_zip_1, output_zip_2)

    zip_size_mb = output_zip_1.stat().st_size / (1024 * 1024)
    print(f"ZIP successfully created!")
    print(f"Location 1: {output_zip_1} ({zip_size_mb:.2f} MB)")
    print(f"Location 2: {output_zip_2} ({zip_size_mb:.2f} MB)")

if __name__ == "__main__":
    create_project_zip()
