import json

from groq import Groq
from dotenv import load_dotenv

load_dotenv()

groq_client = Groq()


def extract_graph(text: str) -> dict:
    prompt = f"""
Extract important entities and their relationships from this legal document.

Return only valid JSON in this format:
{{
  "nodes": [
    {{"id": "company_a", "label": "Company A", "type": "Organization"}}
  ],
  "edges": [
    {{"source": "company_a", "target": "contract_1", "label": "signed"}}
  ]
}}

Use entity IDs in edge source and target.
Do not add information that is not present in the document.

Document:
{text[:12000]}
"""

    response = groq_client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": "Extract entities and relationships. Return valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
    )

    result = response.choices[0].message.content
    return json.loads(result)