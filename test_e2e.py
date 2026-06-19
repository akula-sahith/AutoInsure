import asyncio
import sys
from pathlib import Path

# Ensure code module can be imported
sys.path.insert(0, str(Path(__file__).parent))

from code.config import Config
from code.io_utils import load_csv
from code.main import process_claim

async def test_e2e():
    print("Testing one claim end-to-end...")
    df = load_csv(Config.DATASET_DIR / "sample_claims.csv")
    evidence_reqs_df = load_csv(Config.DATASET_DIR / "evidence_requirements.csv")
    user_history_df = load_csv(Config.DATASET_DIR / "user_history.csv")
    
    # Take user_008
    row = df[df['user_id'] == 'user_008'].iloc[0]
    result = await process_claim(row, evidence_reqs_df, user_history_df)
    
    print("\n\n=== FINAL RESULT ===")
    print(result)

if __name__ == "__main__":
    asyncio.run(test_e2e())
