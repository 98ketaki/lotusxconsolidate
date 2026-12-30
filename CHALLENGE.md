# Different Names, Same Biology

**Consolidate Bio × Lotus Bio×AI 2027**

## The challenge

HER2 and ERBB2 are names for the same human gene. But if one record measures human HER2 and another measures mouse Erbb2, they should not be linked. Sometimes the deciding clue is in a sample sheet or an assay protocol rather than the record itself.

Build a tool that can tell whether two gene or protein names in different records refer to the same gene. It should show its evidence and say when there is not enough information to decide.

## Your task

For each case:

1. Map each name to its species-specific NCBI Gene ID. For proteins, use the gene that encodes them. Return null if you cannot establish its identity.
2. Classify the pair:

| Decision | Meaning |
| ----- | ----- |
| SAME | Both IDs are identical. |
| DISTINCT | Both IDs are known and different. |
| UNRESOLVED | At least one ID is unknown. |

3. Cite the relevant record excerpts and database entries, and briefly explain your decision.

The scope is human, mouse and rat protein-coding genes. A match means the names refer to the same gene. It does not mean the measurements or isoforms are interchangeable.

### Decision rules

* A matching alias alone is not enough. A family name such as AKT may refer to multiple genes.
* Use the records to determine the species. Do not rely on capitalization. The sample source, host animal and antibody host may differ.
* A correction takes priority over the original statement. Otherwise, trust assay specificity first, followed by sample sheets and general notes. If equally reliable records disagree or the evidence is incompatible, leave the mention unresolved.
* If multiple genes or species could explain the measurement, return null. Do not guess.
* Different proteins encoded by the same gene are SAME (e.g., p16INK4a and p14ARF). A protein encoded by multiple genes is unresolved unless the encoding gene is known.
* Prefer a named gene over a LOC placeholder that merely shares its alias.

## Getting started

You will receive:

* [`practice/`](practice/): 6 practice cases (`practice_questions.jsonl`) with answers (`practice_answer_key.jsonl`)
* [`scoring/score.py`](scoring/score.py): the scoring script
* [`template/prediction.json`](template/prediction.json): an example prediction. Your submission needs one such object per line.
* [Reference data](https://drive.google.com/drive/folders/1G2vY3sUVTO-oYk9rQYLSbcvN02aHFYY_?usp=sharing): copies of the public resources below

Round 1 cases will be added to `round1/`.

Score your predictions (Python 3.8+, nothing to install):

```bash
python scoring/score.py --answers practice/practice_answer_key.jsonl --pred predictions.jsonl
```

Public resources used in the data:

* NCBI Gene: [human](https://ftp.ncbi.nlm.nih.gov/gene/DATA/GENE_INFO/Mammalia/Homo_sapiens.gene_info.gz), [mouse](https://ftp.ncbi.nlm.nih.gov/gene/DATA/GENE_INFO/Mammalia/Mus_musculus.gene_info.gz), [rat](https://ftp.ncbi.nlm.nih.gov/gene/DATA/GENE_INFO/Mammalia/Rattus_norvegicus.gene_info.gz)
* [HGNC](https://www.genenames.org/download/): human gene names and aliases
* [UniProt](https://www.uniprot.org/): proteins and species
* [Cellosaurus](https://www.cellosaurus.org/): cell line origins
* [NLM-Gene](https://ftp.ncbi.nlm.nih.gov/pub/lu/NLMGene/): 550 annotated PubMed abstracts for multi-species gene identification.

**Input and output**

Each case contains scientific records and two highlighted names. Other records may help resolve the names or contradict what was reported earlier.

Example input

```json
{"case_id": "practice-01",
 "records": [
  {"record_id": "R1", "text": "Human BT-474 cells: HER2 protein decreased."},
  {"record_id": "R2", "text": "Mouse xenograft: ERBB2 expression decreased."},
  {"record_id": "R3", "text": "Primers amplify human and mouse transcripts. Host stroma was present."}
 ],
 "a": {"record_id": "R1", "term": "HER2", "start": 20, "end": 24},
 "b": {"record_id": "R2", "term": "ERBB2", "start": 17, "end": 22}}
```

Character offsets start at zero and count Unicode characters. The end position is not included.

**Example output**

```json
{"case_id": "practice-01",
 "gene_id_a": "2064",
 "gene_id_b": null,
 "decision": "UNRESOLVED",
 "confidence": 0.9,
 "evidence": [
  {"record_id": "R1", "quote": "Human BT-474 cells", "source_url": "https://www.ncbi.nlm.nih.gov/gene/2064"},
  {"record_id": "R3", "quote": "Primers amplify human and mouse transcripts.", "source_url": "https://www.ncbi.nlm.nih.gov/gene/13866"}
 ],
 "reason": "R1 measures human ERBB2. R2 could measure either species. A species-specific assay is needed."}
```

Return one JSON object per case in a JSON Lines file. Keep the case ID unchanged, use decimal strings or null for gene IDs, and ensure the decision follows from both IDs. Confidence (0–1) is not scored. Quotes must match the records exactly. Include at least one relevant database link per case. If a name is unresolved, cite the candidate genes. Individual evidence entries may have a null URL when no database entry applies.

## Evaluation

There are 30 synthetic cases describing real genes, ten per decision category.

* **Round 1:** All teams receive 20 unseen cases and submit pipeline-generated answers. Top-scoring teams advance.
* **Final:** Finalists receive 10 new cases on demo day and run their pipelines live. Final scores use all 30 cases.

### Judging (100 points)

| Criterion | Points | How it is scored |
| :---- | :---- | :---- |
| Gene normalization | 20 | Fraction of resolvable mentions mapped to the correct NCBI Gene ID |
| Same-gene matching | 20 | Fraction of same-gene pairs correctly resolved |
| Distinct-gene matching | 20 | Fraction of distinct-gene pairs correctly resolved |
| Handling uncertainty | 20 | Fraction of unresolved pairs correctly classified |
| Evidence | 10 | Five preselected final cases, two points each |
| Engineering | 10 | Five checks, two points each |

Round 1 uses only the 80 automated points. A correct pair requires the correct decision **and both expected IDs**, including nulls. An incorrect ID can cost points for both gene normalization and the pair decision.

**Deductions:** Lose 2 points for an incorrect SAME prediction, including a match with the wrong shared ID. Lose 1 point for predicting DISTINCT on an unresolved case. Only the larger deduction applies per case, even for invalid or duplicate rows. The automated score cannot go below zero.

A case earns zero if its output is missing, duplicated, unparseable, has an unknown case ID, or contains missing, invalid or inconsistent gene IDs or decisions. Evidence, confidence or reason errors do not invalidate a row, but may lose manual points.

**Evidence:** One point for accurate quotes and verifiable database citations. One point for the correct decision and both expected IDs, with an explanation supported by the evidence.

**Engineering:** Successful setup, new inputs without code changes, batch processing, valid machine-readable output, and documented dependencies, runtime and cost.

**Ties:** The team with fewer false merges wins. On demo day, the higher evidence score breaks any remaining tie. If teams are still tied, they share the place. In round 1, teams still tied at the cutoff all advance.

## What to submit

* Runnable pipeline and README with one batch command, setup, dependencies, model versions, prompts, data releases and API requirements.
* One-page report explaining conflict handling, hardware, runtime per pair and estimated cost per 1,000 pairs.
* Three example cases your tool gets wrong, with correct answers and explanations (required, not scored).
* JSON Lines answers for each evaluation round, generated by your pipeline without manual edits.
