# Shared Report Contract

Use the request defaults in `SKILL.md`. This reference is the single source for report structure and format rules; focused prompts add audit evidence, not alternative required fields.

## Common Structure

Include these sections (the HTML layout determines visual order): Executive Summary, Score Dashboard, Project Map, Coverage Matrix, Finding Statistics, Top Risks, Detailed Findings, selected-dimension analysis, principles analysis when relevant, Recommended Fix Order, and Quick Wins.

Scale prose to the scope. A small PR can have short sections. Never fill an empty section with invented findings, fixes, or praise. With zero findings, show zero counts and explain the inspected scope; top risks, findings, fix order, and quick wins may be empty. A verified checklist contains only checks actually performed, with evidence; never reuse a template's example observations.

Per selected dimension, include coverage (High / Medium / Low / Not assessed), inspected evidence, and exclusions/limits. Use canonical mode IDs from prompt filenames for machine keys. Audit dimensions differ from the seven score dimensions in `rubrics/scoring.md`.

## Findings

Use `templates/issue-card.md` as the common contract in every mode. Required information:

| Machine field | Meaning |
|---|---|
| `severity` | Critical / High / Medium / Low / Info |
| `confidence` | High / Medium / Low |
| `category` | Primary audit dimension |
| `status` | Confirmed / Suspected |
| `affectedArea` | Affected module or surface |
| `evidence` | File and location, function/module, relevant behavior; runtime evidence if available |
| `problem` | Concrete defect or engineering risk |
| `userVisibleImpact` | Why it matters: user impact or concrete engineering cost |
| `failureScenario` | Realistic trigger and sequence of events |
| `minimalFix` | Smallest practical risk reduction |
| `regressionTestSuggestion` | Meaningful automated or manual regression verification |
| `estimatedEffort` | Estimate with uncertainty when needed |

Give each finding a unique ID (e.g. `F1`) and title. `betterLongTermFix`, subtype, attack path, concurrency interleaving, change type, and other mode-specific evidence are optional additions. They cannot substitute for required fields. Deduplicate root causes across categories; count each finding once.

## Markdown and stdout

Read `templates/audit-report.md` and `templates/issue-card.md`. Localize visible text freely, preserving these invisible markers in generated Markdown files:

- Before each required heading, `<!-- section:executive-summary -->`, `score-dashboard`, `project-map`, `coverage`, `statistics`, `top-risks`, `findings`, `fix-order`, or `quick-wins`.
- Before each dimension heading, `<!-- section:<canonical-mode> -->`, for example `<!-- section:concurrency -->`.
- Before each finding heading, `<!-- finding:F1 -->`.
- On each required field's first bullet line, `<!-- field:<machine-field> -->`. Example: `- 严重程度: <!-- field:severity --> High`. Keep enum values canonical; explain them in localized prose if helpful.

Use a statistics table with severity / count / confirmed / suspected columns in that order. Include all five canonical severity rows and a `Total` row, including zero rows. English and common Chinese labels are also understood, but markers avoid ambiguity in any language. For conversational stdout, markers may be omitted; verify equivalent content manually.

## HTML

Prepare one UTF-8 JSON input using the JSON contract below. Keep it in a temporary directory outside the checkout unless the user requests the data file. Write plain text, including code excerpts. The renderer escapes text and supplies all markup from `templates/audit-report.html`. Correct the JSON and rerun the script when content changes.

- Set `metadata.reportLanguage` to a language tag such as `zh-CN` or `en`. Controls use Chinese for Chinese reports and English otherwise. Write prose in the requested language.
- Supply the evidence-based scores, justifications, and coverage confidence. Omit `findingStatistics`, `scoreDashboard.overall` and each score row's `grade` for automatic calculation. Existing complete JSON reports also work. The renderer checks supplied totals and grades.
- Use canonical mode IDs for `category` to link findings from their dimension. Put executed commands and outcomes in `verifiedChecks`, exclusions in `coverageMatrix`, and optional principles analysis in `principles`. Reference findings from `topRisks`, `fixOrder`, and `quickWins` by `findingId`.
- Pass the exact selected modes, including `incremental` when applicable. Pick a new output path for a new report. After validation, the renderer atomically replaces the designated file.

```sh
python3 <skill-dir>/scripts/render_report.py <content.json> --modes <selected-modes> -o <report.html>
```

The output works offline. The reader can switch layouts, search, filter, change light/dark mode, and print every finding. The optional `--theme` sets the initial view only. `legacy` selects Classic and `random` chooses one layout at generation time.

| Initial theme | Layout |
|---|---|
| `aurora` (default) | Indigo dashboard with a circular score |
| `classic` | Summary and severity counts side by side |
| `obsidian` | Dark engineering view with a severity column |
| `swiss` | Editorial layout with ruled sections |
| `atlas` | Sticky searchable outline for long reports |
| `brief` | Compact single column for PR reviews |

For `both`, build Markdown from the same content and validate both outputs. When JSON is a requested deliverable, provide all calculated fields required by the schema. Remove the temporary input after successful validation.

## JSON

Follow `templates/audit-report.json`, which is a schema, not a report to copy. Required sections include `dimensionSections`, `fixOrder`, and `quickWins`; use empty arrays when there is nothing to list. Key dimension analysis and coverage rows by canonical mode ID, such as `data-integrity`, rather than display labels or camelCase variants. Each dimension analysis has a `summary`; `verifiedChecks` is optional.

For incremental reviews, include `incremental` in `metadata.auditModes` alongside any focused modes and record the resolved Git comparison in `metadata.scope`. Pass the same selection to `--modes` so the linter can check both Git scope and dimensions.

Use `null` for commitHash outside Git and for score/grade of Not assessed score dimensions. If no score dimension was assessed, overall score and grade are also `null`. Otherwise aggregate only assessed scores using `rubrics/scoring.md`. Each score includes `coverageConfidence`. A JSON finding's `userVisibleImpact` corresponds to the issue card's "Why it matters" field, and `problem` is required. Top risks and remediation entries reference existing finding IDs.

The standard-library linter validates the constraints used by this bundled schema and fails when it encounters unsupported schema constraints. It is not a general-purpose JSON Schema implementation.

## Validation

Run for every generated file, including both files in `both` mode:

```bash
python3 <skill-dir>/scripts/report_lint.py --modes <selected-modes> <report-file>
```

It checks supported format, placeholders, required sections/fields, selected dimensions, canonical enums, finding counts/statuses, HTML tags/navigation, JSON structure/references, and JSON score aggregation. It cannot prove evidence quality, complete coverage, or absence of every secret. Inspect those manually. Never echo sensitive matches while repairing errors. Record unavailable checks or unresolved validator failures honestly.
