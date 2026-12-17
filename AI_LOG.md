# AI assistance log

This draft records known AI interactions. Olive should review it, add any other AI sessions used, and replace the pending review notes with actual decisions and modifications before submission. Do not claim review or testing not personally completed.

## December 7, 2026 — Project design and data preparation
- Asked ChatGPT to explain the capstone proposal requirements, suggest appropriate government expenditure sources, compare OMB with Eurostat and OECD, and help plan the repository and interaction modes.
- The project direction evolved from US federal spending to comparative general government spending under COFOG. Olive downloaded the Eurostat and OECD datasets and created the GitHub repository.
- ChatGPT examined the exports and suggested using total expenditure, handling missing Level 2 data honestly, and comparing shares of total rather than absolute nominal amounts. It generated compact copies of both CSVs, preserving the rows and retained values so the files could be uploaded under GitHub's web limit.

## December 15, 2026 — Implementation and testing
- Asked ChatGPT to help complete the project. ChatGPT wrote the CSV ingestion logic, country/year/category index and taxonomy tree, five query methods, CLI, Streamlit interface, tests, source overlap validation, benchmark, and documentation.
- ChatGPT selected OECD as the preferred source for complete country-years, with Eurostat as a fallback, to avoid overlapping records and mixing currencies. It preserved reported zero and negative amounts and source flags.
- ChatGPT ran 17 tests through unittest, all five CLI interactions, the source validation and the benchmark, and checked Python syntax. It could not install pytest or Streamlit in its environment and therefore did not execute those tools.
- Student review pending: run the dashboard and pytest locally, inspect the data contracts and outputs, understand the data-structure choice, and document any changes or issues discovered. Record what was kept, changed, and why here after doing that work.

## December 17, 2026 — PPP extension
- Olive locally launched Streamlit and showed screenshots of Spending Breakdown and Country Comparison. She requested a PPP-adjusted per-capita measure and supplied population, PPP/exchange rate and GDP growth datasets.
- ChatGPT filtered total historical population and annual GDP PPP, excluded GDP growth and exchange rates, added a conversion index and dashboard measurement switch, and added six tests. It retained currency matching and missing values. The updated dashboard still needs local UI validation; Olive should record her own review and decisions here.
