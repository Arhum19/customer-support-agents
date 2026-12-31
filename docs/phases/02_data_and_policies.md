# Phase 2: Data and policies

**Goal:** prepare the documents and records the AI is allowed to use.

| File | What it holds |
|---|---|
| `data/policies/*.md` | 10 policy documents with 34 sections: shipping, returns, refunds, payments and so on |
| `data/orders.json` | 5 orders in different situations: late, delivered, not shipped, refund in progress, final sale |
| `data/customers.json` | 3 demo customers |
| `evals/cases.yaml` | 56 exam questions with expected results |

Everything is made up for this project. No real person or company is described.

## Choices
- **One topic per section.** Each `##` heading becomes one search result, so an answer can point to its exact source.
- **Orders cover hard cases on purpose.** For example, a Final Sale item tests whether the AI wrongly offers a return.
- **Some answers are missing on purpose.** Gift wrapping and student discounts are not in the documents, to test whether the AI admits it.

## Change a policy
Edit the file and restart the API. The system sees the new content, builds a new search index, and records a new knowledge version in the logs.

## Questions you may be asked
- **Why Markdown and not PDF?** Headings give clean sections. PDFs need extra text extraction and can lose structure.
- **How do you version the documents?** A fingerprint of all policy text. If one word changes, the version changes.
