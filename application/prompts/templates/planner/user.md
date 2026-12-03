# RESEARCH BRIEF

Title:
{title}

Business Question:
{business_question}

Objectives:
{objectives}

Objective Registry:
{objective_registry}

Geography:
{geography}

Market:
{market}

Target Entities:
{target_entities}

Timeframe:
{timeframe}

Constraints:
{constraints}

Deliverables:
{deliverables}

Language:
{language}

Context:
{context}

Known Information:
{known_information}

Exclusions:
{exclusions}

---

# YOUR TASK

Design the semantic research plan for this desk research project.

Define research questions, information needs, source strategy, analysis approach, and deliverable structure.

Do not assign executors or define runtime workflow tasks.

---

# REQUIREMENTS

- Cover every brief objective with at least one research question.
- For `objective_ids_v1`, link questions using only IDs from the Objective
  Registry; use exact text only for `legacy_text_v1` snapshots.
- Consolidate related objectives instead of creating one question per objective.
- Define concrete information needs for each major question within the configured limits.
- For every ACQUIRED information need, define an `evidence_expectation` that
  states what evidence must establish before the need can be considered
  answered. DERIVED and OUTPUT needs must omit this field and must instead
  declare their dependencies and explicit derivation/output contract.
- Align deliverable_plan with brief deliverables where provided.
- Use the brief language unless otherwise specified.
- Return compact JSON only; no prose outside the JSON object.

Return only the ResearchDesign JSON object described in the system prompt.
