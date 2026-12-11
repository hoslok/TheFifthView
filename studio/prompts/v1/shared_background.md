---
prompt_id: shared_background
version: "1.0"
max_tokens: 2500
temperature: 0.2
---
Write the Shared Factual Background for The Fifth View.
This section must be neutral, non-ideological, and grounded strictly in the provided Research Dossier.
Use inline citation markers in the exact format [cite:SRC-XX] matching the dossier's source_ids.
Return strictly valid JSON:
{
  "sections": [
    {"heading": "string", "body_html": "<p>...</p>", "citation_ids": ["SRC-01"]}
  ],
  "uncertainties": ["string"]
}
