# UK outreach rules for TrueQuote lead generation

Not legal advice. Check with the ICO guidance on PECR before scaling.

| Channel | Who | Rule here |
|---|---|---|
| Cold email | Limited company, LLP, PLC (corporate subscribers) | Allowed with clear sender identity, a working opt-out, and a relevant reason (legitimate interest). |
| Cold email | Sole traders, most partnerships (individual subscribers) | **Never** without prior consent. `split_leads.py` keeps them out of the email list; Precleared (enabled in config) holds back any it spots. |
| Cold email | Personal mailboxes (gmail.com, hotmail.com...) | Treated as individual: excluded. |
| Phone | Any business | Screen the number against **TPS** (individuals/sole traders) and **CTPS** (companies) before any call. Never call a registered number. Nothing in this repo calls. |

## Workflow
1. `tools/setup.sh`, then `leads/scripts/run_scrape.sh`.
2. `leads/out/email_candidates.csv` is the only list that can go to Sellbird. Set `COMPANIES_HOUSE_API_KEY` so each company is confirmed active and limited on the register.
3. `leads/out/review_unknown.csv`: legal form unclear. No cold email. Research by hand (Companies House search) and move across only if confirmed limited.
4. `leads/out/call_list_tps_pending.csv`: upload to a TPS/CTPS screening service (the ICO-recommended way is the paid TPS check; it cannot be automated from here). Only numbers cleared by it, and dated, may be called.
5. Sellbird: `require_approval: true`. Every draft waits in the Outbox. `leads/scripts/check_approval_gate.sh` must pass before `sellbird run`.
6. Honour opt-outs immediately; add to `do_not_contact` in the Sellbird config.

Lead CSVs are personal data under UK GDPR and are gitignored. Scraping Google Maps is against Google's Terms of Service: that is a business risk you are accepting, kept to a low volume here.
