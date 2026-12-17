# Video demo and final submission guide
Suggested duration: 3–5 minutes. Use your own words, and only describe what you have verified.

0:00–0:35 — Motivation and data
"My project is a public spending transparency tool. It helps users compare how governments allocate public resources across policy areas. The data comes from OECD and Eurostat, organized using the COFOG framework. After resolving overlap, the index has 80,800 observations across 39 countries and four regional aggregates."

0:35–1:15 — Data structure
Show spending.py: country -> year -> COFOG code -> Observation. Explain why repeated exact lookups in the dictionary take expected constant time, versus scanning a list. The CategoryTree derives each Level 2 parent from its code and uses DFS to explore a branch. Explain that the reported total is used instead of summing all levels.

1:15–2:55 — Live demonstration
1. Spending Breakdown: United States, 2024.
2. Country Comparison: Germany, United States, Japan; Health, 2024. Explain these are percentages of each government's own expenditure.
3. Historical Trends: Germany, Health, 2019–2024.
4. Country Ranking: Education, 2024; regional aggregates excluded.
5. Subcategory Explorer: Germany, Education, 2024, then United States to show unavailable detail rather than invented zeros.

2:55–3:45 — Tests and evidence
Show pytest results after running locally, benchmark_results.txt, and source_validation.txt. Highlight a test distinguishing missing from zero, a parent-total test preventing double counting, and the ranking tie test. Explain the benchmark only measures repeated lookup, not end-to-end latency.

3:45–4:15 — Limitations and conclusion
Explain incomplete Level 2 coverage, differing currencies, and data revisions. A higher spending share does not prove a government provides better services.

## Final submission checks
- Run Streamlit or CLI and demonstrate all five features.
- Run pytest locally; fix any failures.
- Read SPEC.md and explain the data contract and algorithm tradeoffs.
- Update AI_LOG.md after reviewing or modifying AI-generated work.
- Upload the files and data to the existing repository (not a single ZIP file inside it). Confirm access for course staff.
- Record a 3–5 minute video; use the submission link or format required by the separate Final Deliverables document.
- Check that separate document for any additional requirements; it was not available to the assistant.
- Submit repository link and video to Canvas. The provided combined check-in states the no-late-penalty window ends December 20 at 11:59 PM.
