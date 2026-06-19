import asyncio
import sys
from pathlib import Path

# Ensure code module can be imported
sys.path.insert(0, str(Path(__file__).parent))

from code.stages import claim_understanding

async def test_claim():
    print("Testing claim_understanding...")
    claim_object = "car"
    user_claim = "Customer: The front bumper looks damaged. Agent: Anything else? Customer: No just the bumper."
    
    result = await claim_understanding.run(claim_object, user_claim)
    print("\nValidated Pydantic object:", result)

if __name__ == "__main__":
    asyncio.run(test_claim())
