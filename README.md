<!-- ryze-readme-header-v7 -->

<p align="center">
  <a href="https://www.get-ryze.ai/?utm_source=github&amp;utm_medium=readme&amp;utm_campaign=ryze-offline-conversion-import-preflight&amp;utm_content=readme_logo">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/ryze-wordmark-dark.png">
      <img alt="Ryze AI" src="assets/ryze-wordmark-light.png" width="270">
    </picture>
  </a>
</p>

<h1 align="center">Ryze AI - Offline Conversion Import Preflight</h1>

<p align="center">Before importing conversions to Google Ads, check a GCLID conversion CSV against local click times and conversion action names. The CLI lists ready and rejected rows with source line numbers and consistent diagnostic codes.</p>

<p align="center"><a href="#workflow-preview">Workflow preview</a> · <a href="#quick-start">Quick start</a> · <a href="#related-ryze-repositories">Related repositories</a> · <a href="#license">License</a></p>

<p align="center">
  <a href="https://www.get-ryze.ai/?utm_source=github&amp;utm_medium=readme&amp;utm_campaign=ryze-offline-conversion-import-preflight&amp;utm_content=readme_badge"><img alt="Ryze AI" src="https://img.shields.io/badge/Ryze_AI-FF6B35"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-16a34a"></a>
</p>

## Workflow preview

<p align="center"><img src="assets/features/skill-and-ryze.gif" width="1280" height="640" alt="Ryze AI - Offline Conversion Import Preflight workflow comparison"></p>

| Capability | Without [Ryze](https://www.get-ryze.ai/) | With [Ryze](https://www.get-ryze.ai/) |
| --- | :---: | :---: |
| Check click identifiers and exact action names against local reference files | ✅ | ✅ |
| Flag duplicate conversions and conversions that precede their click | ✅ | ✅ |
| Get line-by-line diagnostics before import | ✅ | ✅ |
| Read the live conversion actions configured in a connected ad account | ❌ | ✅ |
| Read reported conversions for the target action before reviewing an import | ❌ | ✅ |
| Compare connected conversion totals for reporting periods on either side of an import | ❌ | ✅ |

The tool validates local conversion import files without Ryze. [Connect Ryze](https://help.get-ryze.ai/claude/connect) to save time checking the conversion action in a connected ad account.

## Quick start

Use Python 3.10 or later and make sure you can read all three CSV files. Extract the release ZIP, open a terminal in the extracted folder, and run:

```sh
python -B preflight.py --actions examples/actions.csv --clicks examples/clicks.csv examples/events.csv
```

The sample prints `"ready": 2` and `"rejected": 4`, then exits with status 2. The two ready rows share a click ID and action name, but have different UTC conversion times.

| CSV line | Code |
| --- | --- |
| 3 | READY |
| 4 | READY |
| 5 | DUPLICATE_CONVERSION |
| 6 | CONVERSION_BEFORE_CLICK |
| 7 | MISSING_TIMEZONE |
| 8 | UNKNOWN_ACTION |

Run `python -B -m unittest discover -s tests -v` to test the six-row sample, a missing required column, and the first-row format rules. Exit 0 means all records are ready. Exit 1 means a file or reference error, with details on stderr. Exit 2 means at least one row was rejected. The full JSON report goes to stdout in that case.

## Supported inputs

Use comma-delimited UTF-8 CSV files. A BOM and blank lines between records are allowed. Header names are case-sensitive. Each reported row number is the actual line where the record starts in the file.

- **Events** follow a limited version of Google's legacy GCLID import format. Start with the unquoted field `Parameters:TimeZone=+0000` or another numeric `±HHMM` offset. Any trailing fields on that row must be empty. On the next row, include `Google Click ID`, `Conversion Name`, and `Conversion Time`. Optionally add `Conversion Value` (nonnegative decimal) and `Conversion Currency` (three uppercase letters, format check only). Omit other columns.
- **Actions** contain a single `Conversion Name` column. Use the spelling and capitalization from the account you plan to use.
- **Clicks** contain `Google Click ID` and `Click Time`. Each ID must be unique in the reference file. Use `YYYY-MM-DD HH:MM:SS±HHMM` for click and conversion times. Include an offset on each row even if the file parameter sets one. The tool compares times in UTC and requires the conversion to occur after the click.
- The first locally valid row for a click ID, action, and UTC conversion time is ready. The tool flags later rows with the same combination as duplicates.

The checker uses only the event file and the two supplied references. Google Ads account state, click eligibility, consent, prior imports, action counting settings, and account-specific rules need separate checks. This profile does not cover enhanced conversions for leads, Data Manager mappings, order IDs, named time zones, or other date formats supported by Google Ads.

The CLI reads the three files and prints diagnostics. It needs no credentials or network access. The consistent exit codes and line numbers make it suitable for a local script or a CI check before import.

[Google Ads legacy file import formats](https://support.google.com/google-ads/answer/7014069?hl=en) · [Google Ads offline conversion deduplication guidelines](https://support.google.com/google-ads/answer/15081888?hl=en)

## Related [Ryze](https://www.get-ryze.ai/) repositories

- [Ryze AI - Google Ads Claude Skills for Audits, Search Terms, Smart Bidding, Performance Max, and Budget Pacing](https://github.com/Ryze-AI-Adgent/ryze-ai-agent-google-ads-skills): Google Ads Claude skills by [Ryze AI](https://www.get-ryze.ai/) for account audits, search terms, Smart Bidding, and Performance Max.
- [Ryze AI - Conversion Tracking Claude Skills for Google Ads, Meta Ads, and GA4](https://github.com/Ryze-AI-Adgent/ryze-ai-agent-conversion-tracking-skills): Claude skills to audit conversion counts, reconcile order IDs and gate checkout tracking changes from exports.
- [Ryze AI - Google Ads + Meta Ads + GA4 - MCP Server](https://github.com/Ryze-AI-Adgent/ryze-google-ads-meta-ads-ga4-mcp-client-guides): Setup guides, example prompts, and a tool reference for using Google Ads, Meta Ads, and GA4 through the hosted [Ryze AI](https://www.get-ryze.ai/) MCP connector.

## License

[MIT](LICENSE)

See [NOTICE](NOTICE) for attribution.

---

<p align="center"><a href="https://www.get-ryze.ai/">Ryze AI</a> · <a href="https://help.get-ryze.ai/">Help Center</a></p>
