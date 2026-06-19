# Vision Probe Deep Analysis

Source: `evaluation/vision_probe_results.json` only.

## Key Findings

- Object recognition is reliable on this probe: 20/20 rows matched the expected object type.
- Issue recognition has usable recall but poor precision: raw issue match is 14/20, while raw multi-label precision/recall/F1 is 0.31/0.70/0.43.
- Part localization is much better than the original aggregate suggests once label variants are canonicalized: strict string part match 9/20, underscore-normalized match 12/20, canonicalized match 17/20.
- The model over-predicts issue labels: 15/20 rows have multiple predicted issue labels, with 2.25 issue labels per row on average.
- Multi-image consistency is weak in this probe: 9/9 multi-image rows have conflicting observations by damage presence, issue labels, or visible parts.

## Quantitative Summary

- Rows analyzed: 20
- Object match rate: 1.00
- Issue type match rate: 0.70 (14/20)
- Original probe object-part match rate: 0.45
- Strict string object-part match: 9/20 = 0.45
- Underscore-normalized object-part match: 12/20 = 0.60; fixed rows [2, 4, 8]
- Semantic canonicalized object-part match: 17/20 = 0.85; additionally fixed rows [5, 15, 16, 17, 20]
- Issue precision/recall/F1, raw labels: 0.31/0.70/0.43 (TP=14, FP=31, FN=6)
- Issue precision/recall/F1, actionable labels excluding `none`/`unknown`: 0.39/0.70/0.50 (TP=14, FP=22, FN=6)
- Average predicted issue labels per sample: 2.25; actionable average: 1.75
- Over-prediction rows: 15/20 = 75%; rows [1, 2, 3, 5, 7, 8, 9, 10, 11, 12, 13, 16, 17, 18, 20]

## Issue Confusion Analysis

Expected issue -> predicted issue counts. Counts include every predicted issue label, so rows with multiple predicted issues contribute multiple counts.
- `broken_part` -> `broken_part`:2, `glass_shatter`:1, `crack`:1, `dent`:1, `missing_part`:1, `scratch`:1, `none`:1
- `crack` -> `crack`:3, `glass_shatter`:3, `none`:1
- `crushed_packaging` -> `crushed_packaging`:1
- `dent` -> `dent`:3, `broken_part`:1, `crushed_packaging`:1, `unknown`:1, `none`:1
- `none` -> `scratch`:1, `crushed_packaging`:1, `none`:1, `torn_packaging`:1
- `scratch` -> `dent`:2, `none`:2, `scratch`:1
- `stain` -> `stain`:1, `water_damage`:1
- `torn_packaging` -> `none`:1, `torn_packaging`:1
- `unknown` -> `none`:2, `crushed_packaging`:2, `torn_packaging`:1
- `water_damage` -> `crushed_packaging`:1, `stain`:1, `torn_packaging`:1, `water_damage`:1

Highest false positive labels:
- `none`: FP=8, false-positive rate among non-`none` rows=0.44
- `crushed_packaging`: FP=5, false-positive rate among non-`crushed_packaging` rows=0.26
- `glass_shatter`: FP=4, false-positive rate among non-`glass_shatter` rows=0.20
- `dent`: FP=3, false-positive rate among non-`dent` rows=0.18
- `torn_packaging`: FP=3, false-positive rate among non-`torn_packaging` rows=0.16
- `scratch`: FP=2, false-positive rate among non-`scratch` rows=0.11
- `broken_part`: FP=1, false-positive rate among non-`broken_part` rows=0.06
- `unknown`: FP=1, false-positive rate among non-`unknown` rows=0.06
- `crack`: FP=1, false-positive rate among non-`crack` rows=0.06
- `missing_part`: FP=1, false-positive rate among non-`missing_part` rows=0.05
- `water_damage`: FP=1, false-positive rate among non-`water_damage` rows=0.05
- `stain`: FP=1, false-positive rate among non-`stain` rows=0.05

Highest false negative labels:
- `unknown`: FN=3, false-negative rate among expected `unknown` rows=1.00
- `broken_part`: FN=1, false-negative rate among expected `broken_part` rows=0.33
- `scratch`: FN=1, false-negative rate among expected `scratch` rows=0.50
- `none`: FN=1, false-negative rate among expected `none` rows=0.50

## Object-Part Prediction Errors

- Strict string mismatches: 11 rows.
- Simple normalization fixes 3 rows: [2, 4, 8]. These are mostly underscore/space variants such as `front bumper` -> `front_bumper` and `side mirror` -> `side_mirror`.
- Semantic canonicalization fixes 5 additional rows: [5, 15, 16, 17, 20]. These include variants such as generic `bumper` under a rear-bumper claim, `corner` under a package-corner claim, and `tape` under a seal claim.
- Remaining true localization failures after canonicalization: 3 rows [6, 14, 19].
  - Row 6: expected `headlight`, predicted strict parts ['door', 'mirror', 'side', 'tire', 'window'], canonical parts ['door', 'side', 'side_mirror', 'tire', 'window'].
  - Row 14: expected `trackpad`, predicted strict parts ['keyboard', 'palm rest'], canonical parts ['keyboard', 'palm_rest'].
  - Row 19: expected `unknown`, predicted strict parts ['container', 'label'], canonical parts ['container', 'label'].

## Over-Prediction Behavior

- Rows with more than one predicted issue type: 15/20.
- Average predicted issue types per sample: 2.25.
- Average actionable predicted issue types per sample: 1.75.
- Raw multi-label precision/recall/F1: 0.31/0.70/0.43.
- Actionable precision/recall/F1 excluding `none` and `unknown`: 0.39/0.70/0.50.

## Row-Level Error Analysis

- Row 1: expected issue `dent`, predicted ['broken_part', 'crushed_packaging', 'dent']; expected part `rear_bumper`, canonical parts ['rear_bumper', 'rear_lights', 'trunk_lid']; confidence=0.9; quality=['blurry_image']; category=damage classification failure, ambiguity / low image quality.
- Row 2: expected issue `scratch`, predicted ['dent', 'none', 'scratch']; expected part `front_bumper`, canonical parts ['front_bumper', 'grill', 'headlight']; confidence=1.0; quality=['none']; category=damage classification failure.
- Row 3: expected issue `crack`, predicted ['crack', 'glass_shatter', 'none']; expected part `windshield`, canonical parts ['windshield', 'wiper_blades']; confidence=0.85; quality=['blurry_image']; category=damage classification failure, ambiguity / low image quality.
- Row 4: expected issue `broken_part`, predicted ['glass_shatter']; expected part `side_mirror`, canonical parts ['door', 'side_mirror']; confidence=1.0; quality=['blurry_image']; category=damage classification failure, ambiguity / low image quality.
- Row 5: expected issue `scratch`, predicted ['dent', 'none']; expected part `rear_bumper`, canonical parts ['body', 'exhaust_pipe', 'rear_bumper']; confidence=1.0; quality=['none']; category=evaluation artifact, damage classification failure.
- Row 6: expected issue `unknown`, predicted ['none']; expected part `headlight`, canonical parts ['door', 'side', 'side_mirror', 'tire', 'window']; confidence=1.0; quality=['none']; category=localization failure.
- Row 7: expected issue `dent`, predicted ['dent', 'unknown']; expected part `door`, canonical parts ['door', 'rear', 'side', 'side_panel']; confidence=0.5; quality=['blurry_image', 'wrong_angle']; category=ambiguity / low image quality.
- Row 8: expected issue `broken_part`, predicted ['broken_part', 'crack', 'dent', 'missing_part', 'scratch']; expected part `front_bumper`, canonical parts ['fender', 'front_bumper', 'grille', 'headlight', 'hood', 'tire']; confidence=0.8; quality=['blurry_image', 'low_light_or_glare']; category=damage classification failure, ambiguity / low image quality.
- Row 9: expected issue `crack`, predicted ['crack', 'glass_shatter']; expected part `screen`, canonical parts ['body', 'keyboard', 'screen']; confidence=1.0; quality=['none']; category=damage classification failure.
- Row 10: expected issue `broken_part`, predicted ['broken_part', 'none']; expected part `hinge`, canonical parts ['hinge', 'keyboard', 'screen']; confidence=0.85; quality=['blurry_image', 'low_light_or_glare']; category=ambiguity / low image quality.
- Row 11: expected issue `stain`, predicted ['stain', 'water_damage']; expected part `keyboard`, canonical parts ['keyboard']; confidence=1.0; quality=['none']; category=damage classification failure.
- Row 12: expected issue `dent`, predicted ['dent', 'none']; expected part `corner`, canonical parts ['corner', 'edge', 'lid', 'logo']; confidence=0.85; quality=['low_light_or_glare']; category=ambiguity / low image quality.
- Row 13: expected issue `crack`, predicted ['crack', 'glass_shatter']; expected part `screen`, canonical parts ['keyboard', 'screen']; confidence=0.9; quality=['low_light_or_glare']; category=damage classification failure, ambiguity / low image quality.
- Row 14: expected issue `none`, predicted ['scratch']; expected part `trackpad`, canonical parts ['keyboard', 'palm_rest']; confidence=0.9; quality=['none']; category=localization failure, hallucinated damage.
- Row 16: expected issue `torn_packaging`, predicted ['none', 'torn_packaging']; expected part `seal`, canonical parts ['box', 'label', 'seal']; confidence=1.0; quality=['none']; category=evaluation artifact.
- Row 17: expected issue `water_damage`, predicted ['crushed_packaging', 'stain', 'torn_packaging', 'water_damage']; expected part `package_side`, canonical parts ['package_corner', 'package_side']; confidence=0.9; quality=['possible_manipulation']; category=evaluation artifact, damage classification failure, ambiguity / low image quality.
- Row 18: expected issue `unknown`, predicted ['crushed_packaging', 'none', 'torn_packaging']; expected part `contents`, canonical parts ['box', 'contents', 'label', 'seal']; confidence=0.85; quality=['blurry_image', 'cropped_or_obstructed']; category=hallucinated damage, ambiguity / low image quality.
- Row 19: expected issue `unknown`, predicted ['crushed_packaging']; expected part `unknown`, canonical parts ['container', 'label']; confidence=0.8; quality=['blurry_image', 'cropped_or_obstructed']; category=localization failure, hallucinated damage, ambiguity / low image quality.
- Row 20: expected issue `none`, predicted ['crushed_packaging', 'none', 'torn_packaging']; expected part `seal`, canonical parts ['label', 'package_corner', 'package_side', 'seal']; confidence=0.85; quality=['none']; category=evaluation artifact, hallucinated damage.

## Multi-Image Consistency Analysis

- Multi-image rows: 9.
- Rows with conflicts: 9/9 = 100%.
- Row 2: damage_present differs, none vs actionable issue.
- Row 3: damage_present differs, none vs actionable issue.
- Row 5: damage_present differs, none vs actionable issue, visible parts differ.
- Row 7: damage_present differs, visible parts differ.
- Row 10: damage_present differs, none vs actionable issue.
- Row 12: damage_present differs, none vs actionable issue, visible parts differ.
- Row 16: damage_present differs, none vs actionable issue, visible parts differ.
- Row 18: damage_present differs, none vs actionable issue, visible parts differ.
- Row 20: damage_present differs, none vs actionable issue, visible parts differ.

## Vision Capability Assessment

- Object recognition: strong on this dataset, with 20/20 object matches.
- Damage recognition: moderate. The expected issue appears somewhere in the predicted issue set for 14/20 rows, but the model adds many extra labels, producing 31 raw false-positive labels.
- Part localization: moderate after normalization. The strict score is low, but canonicalization improves to 17/20; the remaining true failures are rows [6, 14, 19].
- Damage specificity: weak-to-moderate. The model frequently predicts clusters such as `crack` + `glass_shatter`, or package damage clusters like `torn_packaging` + `crushed_packaging` + `water_damage` + `stain`.
- Uncertainty handling: weak. Several high-confidence rows contain extra or wrong labels; confidence often reflects visual clarity, not label correctness.

## Representative Success Cases

- Row 1: expected `dent` on `rear_bumper`; predicted issues ['broken_part', 'crushed_packaging', 'dent'] and canonical parts ['rear_bumper', 'rear_lights', 'trunk_lid'].
- Row 2: expected `scratch` on `front_bumper`; predicted issues ['dent', 'none', 'scratch'] and canonical parts ['front_bumper', 'grill', 'headlight'].
- Row 3: expected `crack` on `windshield`; predicted issues ['crack', 'glass_shatter', 'none'] and canonical parts ['windshield', 'wiper_blades'].
- Row 7: expected `dent` on `door`; predicted issues ['dent', 'unknown'] and canonical parts ['door', 'rear', 'side', 'side_panel'].
- Row 8: expected `broken_part` on `front_bumper`; predicted issues ['broken_part', 'crack', 'dent', 'missing_part', 'scratch'] and canonical parts ['fender', 'front_bumper', 'grille', 'headlight', 'hood', 'tire'].
- Row 9: expected `crack` on `screen`; predicted issues ['crack', 'glass_shatter'] and canonical parts ['body', 'keyboard', 'screen'].

## Representative Failure Cases

- Row 4: expected `broken_part` / `side_mirror`; predicted issues ['glass_shatter'], canonical parts ['door', 'side_mirror'], damage values [True], quality ['blurry_image'].
- Row 5: expected `scratch` / `rear_bumper`; predicted issues ['dent', 'none'], canonical parts ['body', 'exhaust_pipe', 'rear_bumper'], damage values [True, None], quality ['none'].
- Row 6: expected `unknown` / `headlight`; predicted issues ['none'], canonical parts ['door', 'side', 'side_mirror', 'tire', 'window'], damage values [False], quality ['none'].
- Row 14: expected `none` / `trackpad`; predicted issues ['scratch'], canonical parts ['keyboard', 'palm_rest'], damage values [True], quality ['none'].
- Row 18: expected `unknown` / `contents`; predicted issues ['crushed_packaging', 'none', 'torn_packaging'], canonical parts ['box', 'contents', 'label', 'seal'], damage values [True, None], quality ['blurry_image', 'cropped_or_obstructed'].
- Row 19: expected `unknown` / `unknown`; predicted issues ['crushed_packaging'], canonical parts ['container', 'label'], damage values [True], quality ['blurry_image', 'cropped_or_obstructed'].
- Row 20: expected `none` / `seal`; predicted issues ['crushed_packaging', 'none', 'torn_packaging'], canonical parts ['label', 'package_corner', 'package_side', 'seal'], damage values [True, False], quality ['none'].

## Recommendations

- Prompt: require canonical enum labels with underscores for `visible_parts` and `visible_issue_types`; put non-enum details in separate free-text fields.
- Prompt: forbid object-incompatible issue labels, for example `crushed_packaging` on car images.
- Schema: ask for one `primary_issue_type` per image plus optional `secondary_issue_types`; evaluate the primary label separately from recall-oriented secondary labels.
- Schema: add `claimed_part_visible` or `relevant_part_visibility` so Evidence Assessment can distinguish clean absence from insufficient visibility.
- Evaluation: report strict, normalized, and semantic-canonicalized object-part scores. The current raw part score understates practical localization because many errors are string variants.
- Evaluation: score `none` and `unknown` rows separately. These rows are where hallucinated damage and unrelated visible damage can distort ordinary precision/recall.
- Pipeline: downstream stages should treat vision outputs as candidates, not final facts; they should privilege the claimed part and reject issue labels that are incompatible with the object or evidence requirements.
