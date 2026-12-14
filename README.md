# truequote-leads

Finding TrueQuote's first 100 UK customers: solo tradespeople (plumbers, electricians, builders and others) who quote, invoice and chase payment by hand.

Two open-source tools, in this order:

1. **[gosom/google-maps-scraper](https://github.com/gosom/google-maps-scraper)** pulls UK trades from Google Maps: name, phone, website, rating and any email on their website.
2. **[Sellbird](https://github.com/ethanplusai/sellbird)** writes a short personal first email to each confirmed limited company. It is set up to **draft only**: every email waits for your approval, and nothing can send until you connect a mailbox yourself.

> This repo is public. Lead lists never go into git: `output/` and every `.csv` are in `.gitignore`.

---

## UK rules (read before any outreach)

**Email (PECR, regulation 22)**
- Cold marketing email is allowed only to **corporate subscribers**: limited companies, LLPs, PLCs, Scottish partnerships and public bodies.
- **Sole traders and ordinary partnerships count as individuals.** They need to have given consent before you email them. Most solo trades are sole traders, so most of the scraped list can't be cold emailed.
- Check each business on [Companies House](https://find-and-update.company-information.service.gov.uk/) before it gets an email. A name with "Ltd" is a hint, not proof.
- Every email must say who you are and give an easy way to opt out. Honour opt-outs straight away and keep a suppression list.

**Calls**
- Screen every number against the **TPS** (individuals and sole traders) and **CTPS** (companies) before any marketing call. Don't call a registered number.

**UK GDPR**
- A director's name or a named email address is personal data. Use it under legitimate interest, keep only what you need, say where you got it if asked, and delete people who aren't a fit.

**Google**
- Google's terms don't allow scraping Maps. Keep runs small and slow; whether to run it is your call.

---

## Step 1: pull UK trades with the gosom scraper

Needs Docker.

```bash
# Sample run: 2 searches (plumbers in Manchester, electricians in Leeds)
scraper/run.sh

# Full list: 8 trades x 5 cities, 3 result batches each
scraper/run.sh scraper/queries-uk-trades.txt 3
```

- Searches live in `scraper/queries-uk-trades.txt`, one per line, like `plumber in Manchester, UK`. Add cities or trades there.
- `-email` is on, so the scraper visits each website for a public email. That makes runs slower.
- Results land in `output/results-<date>.csv` (37 columns, see the scraper's README).
- First run downloads the image and a browser. It exits after 3 minutes with no activity.

No Docker? Build the binary instead (Go 1.27+):

```bash
git clone https://github.com/gosom/google-maps-scraper && cd google-maps-scraper
go build -o google-maps-scraper .
./google-maps-scraper -input ../scraper/queries-sample.txt -results ../output/results.csv -lang en -depth 1 -email -exit-on-inactivity 3m
```

## Step 2: make a review sheet

```bash
python3 tools/prepare_leads.py review output/results-<date>.csv
```

Writes `output/leads-review.csv`: open UK businesses only, duplicates removed, one row each. It guesses `likely_ltd` from the name and leaves these for you:

| Column | What to put |
|---|---|
| `ltd_confirmed` | `yes` only after you find it active on Companies House |
| `company_number` | The Companies House number |
| `tps_checked` | `yes` once the number is screened against TPS/CTPS (only if you'll call) |
| `notes` | Anything useful for the email |

Then build the Sellbird import, which keeps only `ltd_confirmed = yes` rows with an email:

```bash
python3 tools/prepare_leads.py sellbird output/leads-review.csv
# -> output/sellbird-import.csv
```

## Step 3: draft emails with Sellbird (nothing sends)

Needs Python 3.11+ and the Claude Code CLI signed in to your Claude plan (`claude login`).

```bash
git clone https://github.com/ethanplusai/sellbird.git ../sellbird
cp sellbird/sellbird.local.yaml ../sellbird/sellbird.local.yaml   # fill the TODO lines first
cd ../sellbird
python3 -m venv .venv && source .venv/bin/activate && pip install -e .
cp .env.example .env            # leave the mail provider empty for now

sellbird sending pause          # second lock: no sending, even if approved
sellbird import ../truequoteleads/output/sellbird-import.csv
sellbird dashboard              # private link to http://127.0.0.1:5555
sellbird run                    # writes drafts into the Outbox
```

How this stays draft-only:

- `require_approval: true`: every email waits in the Outbox until you press Approve.
- `sellbird sending pause`: the kill switch, so approved emails still don't go.
- No mailbox in `.env`: Sellbird has nothing to send from.
- `follow_ups: false`: only the first email of a sequence is ever staged.
- Precleared is on with `sender_country: GB`, `address_source: scraped`: it checks each address against PECR and holds back any it can't clear, with the reason in the Outbox.

Before you approve anything:
- Read each draft and open the trade's website: a claim like "no online quotes" comes from one automated page read and can be wrong.
- Fill `postal_address` in the config and keep the opt-out line.
- When you're ready to send, use a separate sending domain, warm it up for 2 weeks, connect it in `.env`, and only then run `sellbird sending resume`.

## Files

```
scraper/queries-uk-trades.txt   full search list (8 trades x 5 cities)
scraper/queries-sample.txt      2 searches for a test run
scraper/run.sh                  runs the scraper in Docker
tools/prepare_leads.py          scraper CSV -> review sheet -> Sellbird import
sellbird/sellbird.local.yaml    TrueQuote config for Sellbird, draft-only
output/                         lead files (git-ignored)
```
