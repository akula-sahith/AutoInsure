import io
import base64
import pandas as pd
from pathlib import Path
from PIL import Image

def load_csv(path: Path | str) -> pd.DataFrame:
    """Load a CSV file into a Pandas DataFrame."""
    return pd.read_csv(path)

def save_csv(df: pd.DataFrame, path: Path | str):
    """Save a Pandas DataFrame to a CSV file matching the expected format."""
    df.to_csv(path, index=False, sep=",", quoting=1)

def encode_image_base64(image_path: Path | str, max_size: tuple = (1024, 1024)) -> str:
    """
    Loads an image, resizes it while preserving aspect ratio to save API tokens,
    and returns a base64 encoded string.
    """
    try:
        with Image.open(image_path) as img:
            if img.mode != "RGB":
                img = img.convert("RGB")
            
            # Resizing helps stay under token and payload limits
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG", quality=85)
            encoded_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
            return f"data:image/jpeg;base64,{encoded_str}"
    except Exception as e:
        print(f"Error processing image {image_path}: {e}")
        return ""
