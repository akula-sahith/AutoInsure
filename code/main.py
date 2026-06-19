import asyncio
from pathlib import Path
import pandas as pd

from code.config import Config
from code.io_utils import load_csv, save_csv, encode_image_base64
from code.groq_client import get_token_summary
from code.stages import (
    claim_understanding, 
    vision_analysis, 
    evidence_assessment, 
    risk_assessment, 
    cross_modal_decision, 
    output_generation
)

async def process_claim(row, evidence_reqs_df, user_history_df):
    user_id = row.get('user_id', 'unknown')
    try:
        print(f"\n[{user_id}] Starting processing...")
        
        # Load risk history
        user_history = user_history_df[user_history_df['user_id'] == user_id].to_dict('records')
        user_history_record = user_history[0] if user_history else {}
        
        # 1. Claim Understanding
        print(f"[{user_id}] Stage 1: Claim Understanding...")
        claim_target = await claim_understanding.run(row['claim_object'], row['user_claim'])
        print(f"[{user_id}] Stage 1 Output: {claim_target.model_dump_json()}")
        
        # 2. Vision Analysis
        print(f"[{user_id}] Stage 2: Vision Analysis...")
        image_paths = str(row['image_paths']).split(';')
        image_records = []
        for path in image_paths:
            # Fix: resolve relative to DATASET_DIR
            full_path = Config.DATASET_DIR / path
            print(f"[{user_id}] Loading image: {full_path}")
            b64 = encode_image_base64(full_path)
            image_id = Path(path).stem
            image_records.append({"image_id": image_id, "base64": b64})
            
        obs_set = await vision_analysis.run(row['claim_object'], claim_target.claimed_part, image_records)
        print(f"[{user_id}] Stage 2 Output: {obs_set.model_dump_json()}")
        
        # 3. Evidence Assessment
        print(f"[{user_id}] Stage 3: Evidence Assessment...")
        evidence_reqs = evidence_reqs_df.to_dict('records')
        ev_assess = evidence_assessment.run(claim_target, obs_set, evidence_reqs)
        print(f"[{user_id}] Stage 3 Output: {ev_assess.model_dump_json()}")
        
        # 4. Risk Assessment
        print(f"[{user_id}] Stage 4: Risk Assessment...")
        risk_assess = risk_assessment.run(user_history_record, obs_set)
        print(f"[{user_id}] Stage 4 Output: {risk_assess.model_dump_json()}")
        
        # 5. Cross-Modal Decision
        print(f"[{user_id}] Stage 5: Cross-Modal Decision...")
        decision = await cross_modal_decision.run(claim_target, obs_set, ev_assess, risk_assess)
        print(f"[{user_id}] Stage 5 Output: {decision.model_dump_json()}")
        
        # 6. Output Generation
        print(f"[{user_id}] Stage 6: Output Generation...")
        output_row = output_generation.run(row, ev_assess, risk_assess, decision)
        
        print(f"[{user_id}] Processing complete successfully.")
        return output_row.model_dump()
        
    except Exception as e:
        print(f"[{user_id}] ERROR: {type(e).__name__} - {str(e)}")
        import traceback
        traceback.print_exc()
        return None

async def main(input_csv: Path, output_csv: Path):
    df = load_csv(input_csv)
    evidence_reqs_df = load_csv(Config.DATASET_DIR / "evidence_requirements.csv")
    user_history_df = load_csv(Config.DATASET_DIR / "user_history.csv")
    
    print(f"Processing {len(df)} claims sequentially to respect rate limits...")
    results = []
    for idx, row in df.iterrows():
        res = await process_claim(row, evidence_reqs_df, user_history_df)
        results.append(res)
        if idx < len(df) - 1:
            print("Sleeping 12s to respect Groq TPM limit...")
            await asyncio.sleep(12)
    
    # Filter out failures
    valid_results = [r for r in results if r is not None]
    
    if valid_results:
        out_df = pd.DataFrame(valid_results)
        save_csv(out_df, output_csv)
        print(f"\nSaved {len(valid_results)} rows to {output_csv}")
    else:
        print("\nNo valid results were produced.")
    
    print("\n--- Processing complete ---")
    print("Token Summary:", get_token_summary())

if __name__ == "__main__":
    asyncio.run(main(Config.DATASET_DIR / "claims.csv", Config.DATASET_DIR / "output.csv"))
