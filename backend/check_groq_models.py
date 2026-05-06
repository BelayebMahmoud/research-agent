"""List all Groq models available for this API key."""
import os
from dotenv import load_dotenv

load_dotenv()

from groq import Groq
client = Groq(api_key=os.environ["GROQ_API_KEY"])

models = client.models.list()
print(f"{'ID':<50} {'OWNED BY'}")
print("-" * 70)
for m in sorted(models.data, key=lambda x: x.id):
    print(f"{m.id:<50} {m.owned_by}")
