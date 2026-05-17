import pandas as pd
import numpy as np
from pathlib import Path

def load_har_dataset(data_dir: str = "../data/raw/UCI_HAR_Dataset"):
    """
    Carga el dataset UCI HAR completo.
    Returns: X_train, y_train, X_test, y_test
    """
    data_path = Path(data_dir)
    
    try:
        # Train
        X_train = pd.read_csv(data_path / "train/X_train.txt", sep=" ", header=None)
        y_train = pd.read_csv(data_path / "train/y_train.txt", header=None, names=["Activity"])
        
        # Test
        X_test = pd.read_csv(data_path / "test/X_test.txt", sep=" ", header=None)
        y_test = pd.read_csv(data_path / "test/y_test.txt", header=None, names=["Activity"])
        
        # Mapear números a nombres de actividades
        activity_map = {
            1: "WALKING",
            2: "WALKING_UPSTAIRS",
            3: "WALKING_DOWNSTAIRS",
            4: "SITTING",
            5: "STANDING",
            6: "LAYING"
        }
        y_train["Activity"] = y_train["Activity"].map(activity_map)
        y_test["Activity"] = y_test["Activity"].map(activity_map)
        
        print(f"✅ Dataset UCI HAR cargado: Train {X_train.shape}, Test {X_test.shape}")
        return X_train, y_train, X_test, y_test
    
    except FileNotFoundError:
        print("⚠️ Dataset UCI HAR no encontrado. Verifica la ruta o usa load_simulated_data()")
        return None, None, None, None

def load_simulated_data(n_samples: int = 1000):
    """
    Genera datos sintéticos para pruebas mientras no tengas el dataset real.
    """
    np.random.seed(42)
    X = np.random.randn(n_samples, 561)  # 561 features (igual que UCI HAR)
    
    activities = ["WALKING", "WALKING_UPSTAIRS", "WALKING_DOWNSTAIRS", 
                "SITTING", "STANDING", "LAYING"]
    y = np.random.choice(activities, n_samples)
    
    print(f"✅ Datos simulados generados: {X.shape}")
    return pd.DataFrame(X), pd.DataFrame({"Activity": y})

def get_data_paths():
    """Retorna rutas estándar relativas a la carpeta ml/"""
    base_path = Path(__file__).parent.parent
    return {
        "raw": base_path / "data" / "raw",
        "processed": base_path / "data" / "processed",
        "external": base_path / "data" / "external",
        "outputs": base_path / "outputs"
    }