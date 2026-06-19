import asyncio
import sys
from pathlib import Path

# Ensure code module can be imported, prioritizing local directory over stdlib
sys.path.insert(0, str(Path(__file__).parent.parent))

from code.config import Config
from code.main import main as run_pipeline

async def eval_main():
    sample_csv = Config.DATASET_DIR / "sample_claims.csv"
    output_csv = Config.EVAL_DIR / "sample_predictions.csv"
    
    print(f"Running evaluation on {sample_csv}...")
    await run_pipeline(sample_csv, output_csv)
    
    print(f"Evaluation output saved to {output_csv}")

if __name__ == "__main__":
    asyncio.run(eval_main())
