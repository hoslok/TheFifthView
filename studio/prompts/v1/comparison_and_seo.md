---
prompt_id: comparison_and_seo
version: "1.0"
max_tokens: 2500
temperature: 0.2
---
Generate a Cross-Perspective Comparison and editable SEO metadata for The Fifth View article.
Do not manufacture artificial disagreement.
Return strictly valid JSON:
{
  "comparison": {
    "agreements": ["string"],
    "disagreements": ["string"],
    "rows": [
      {
        "dimension": "string",
        "far_left": "string",
        "centre_left": "string",
        "centre": "string",
        "centre_right": "string",
        "far_right": "string"
      }
    ],
    "unresolved_questions": ["string"]
  },
  "seo": {
    "seo_title": "string",
    "meta_description": "string",
    "slug": "lowercase-hyphen-slug",
    "category": "Politics and Governance",
    "tags": ["string"],
    "topics": ["string"],
    "image_alt_suggestion": "string"
  }
}
