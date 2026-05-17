import os
import zipfile
import tarfile
from pathlib import Path
import shutil

def extract_efficiently(zip_path, extract_to=None, delete_after=False):
    """
    Extrae archivos ZIP/TAR de manera eficiente
    """
    zip_path = Path(zip_path)
    if extract_to is None:
        extract_to = zip_path.parent / zip_path.stem
    
    print(f"Extrayendo: {zip_path.name}")
    
    try:
        if zip_path.suffix == '.gz':
            with tarfile.open(zip_path, 'r:gz') as tar:
                tar.extractall(path=extract_to)
        else:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_to)
        
        print(f"✓ Extraído en: {extract_to}")
        
        if delete_after:
            zip_path.unlink()
            print(f"✓ Eliminado: {zip_path.name}")
            
    except Exception as e:
        print(f"✗ Error extrayendo {zip_path.name}: {e}")

def main():
    raw_dir = Path("data/raw")
    
    # Archivos a extraer
    archives = [
        "diabetes.zip",
        "heart+disease.zip",
        "human+activity+recognition+using+smartphones.zip",
        "mhealth+dataset.zip",
        "Nutrition-Dataset.zip",
        "synthea_sample_data_csv_nov2021.zip",
        "WISDM_ar_latest.tar.gz"
    ]
    
    print("="*50)
    print("EXTRACCIÓN DE DATASETS")
    print("="*50)
    
    for archive in archives:
        archive_path = raw_dir / archive
        if archive_path.exists():
            # Extraer sin eliminar el original (por seguridad)
            extract_efficiently(archive_path, delete_after=False)
        else:
            print(f"⚠ No encontrado: {archive}")
    
    print("\n" + "="*50)
    print("Proceso completado")
    print("="*50)

if __name__ == "__main__":
    main()