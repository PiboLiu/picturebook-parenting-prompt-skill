# Picturebook Page Prompt Output

request_profile:
  applicable_age_months: <example: 10-12 or 24-36>
  image_count: <number of pages/images>
  theme: <core theme>
  style: <visual style>
  inferred_fields:
    - <field name if inferred>
  inference_basis:
    - <short reason for each inferred field>

pages:
  - page_no: <1-based index>
    prompt_cn: <final Chinese Seedream 4.5 prompt>
    prompt_en: <optional English mirror prompt>

source_grounding:
- technique_id: <id>
  source_locator: <chapter/page/section>
  applied_as: <how it was used in visuals>

safety_and_age_check:
- age_band_match: pass|fail - <reason>
- emotional_safety: pass|fail - <reason>
- visual_clarity: pass|fail - <reason>

inference_note:
- <empty if no inference>
- <if used, explain what was inferred and why bounded>

revision_suggestions:
- <specific revision 1>
- <specific revision 2>
