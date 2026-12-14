# PQC readiness tracker

Banks have been told to move to post quantum cryptography. They have mostly not been told by when. This repo keeps a dated table of what each regulator and standards body has said, shows which statements carry a year and which do not, and scores a bank's migration pace against the years that do exist.

## Connection to the research

This is the applied side of "Breaking the Vault: Quantum Computing, Artificial Intelligence and the Security of Banking and Cryptocurrency Systems" (Rehman, 2026). The paper recommends deadlines that carry obligation and notes that OSFI has set out the phases of quantum readiness without prescribing dates of its own. Events moved within days of the paper. On 2 December 2026 the NSA told operators of national security systems to accelerate their transition immediately. On 3 December NIST said it would publish a faster deprecation schedule. On 11 December OSFI wrote to federally regulated institutions that it expects them to accelerate immediately. None of the three set a new date. The tracker makes that pattern visible: of nineteen entries, six have no year, and none sets a binding date for a bank.

## What it does

`data/regulator_timeline.csv` lists each document with its publication date, the milestone, the target year if one exists, and a source link. `tracker.py` reads a bank self assessment and does three things. It computes a readiness score from the five phases in OSFI's March 2026 bulletin. It projects when the bank finishes critical systems and all systems at its current pace and compares that with 2030 (NIST deprecation), 2031 (Canadian and UK high priority systems), 2032 (the G7 outer bound for critical financial systems) and 2035 (full migration). It raises flags tied to the December 2026 OSFI letter, such as starting migration before the cryptographic inventory is complete.

For the fictional sample bank the score is 30 out of 100. At its current pace it finishes critical systems in 2033 and everything in 2039, and it would need to roughly double its pace on critical systems to meet 2030.

## How to run

```
pip install -r requirements.txt
python tracker.py
python tracker.py path/to/your_bank.json
pytest
```

## Outputs

`outputs/readiness_report.md` has the score, the pace table, the flags and the list of regulator positions that carry no date. `outputs/pace_assessment.csv` has the pace table. `outputs/regulator_timeline.png` plots every dated milestone with the bank's projected finish lines.

## Accuracy note

The timeline was compiled in December 2026. The OSFI letter, the OSFI bulletin and the UK guidance were read directly. Several other rows, including the United States executive order, the G7 statement and the European roadmap, come from secondary summaries linked in the source column. Check each row against the primary document before relying on it. NIST has said a revised schedule is coming, so the 2030 and 2035 rows are likely to change.

## Limitations

The phase weights are my own. Progress is assumed to be linear, when real migrations are slow at first and limited by vendors at the end. The sample bank is invented. A readiness score built from self reported percentages is only as honest as the inputs.

Saif Rehman, MMAI, Smith School of Business, Queen's University
