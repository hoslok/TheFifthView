---
prompt_id: cross_perspective
version: "1.0"
max_tokens: 2048
temperature: 0.0
---
Compare the Shared Factual Background and all five ideological perspectives for factual contradictions (dates, statistics, legal status, historical events, attributed statements).
Perspectives MAY disagree on values, priorities, and policy conclusions, but MUST NOT contradict established factual records.

Return strictly valid JSON:
{
  "inconsistencies": [
    {
      "perspectives_involved": "string",
      "severity": "critical|high|medium",
      "explanation": "string",
      "recommended_action": "string"
    }
  ]
}
