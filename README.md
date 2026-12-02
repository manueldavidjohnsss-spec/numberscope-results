# NumberScope results

Recent Philippine lotto draw results used by the NumberScope app.

- `results.json` holds the latest ~120 days of results for 6/58, 6/55, 6/49, 6/45, 6/42, 6D, 4D, 3D and 2D (EZ2).
- A scheduled GitHub Action (`.github/workflows/update-results.yml`) refreshes it every night from the community [pcso-lotto-api](https://github.com/jiseeeh/pcso-lotto-api). It can also be run by hand from the **Actions** tab.
- Rows can also be added by hand. The updater never overwrites an existing row.

Format:

```json
{"results": [{"game": "1-55", "date": "2026-11-28", "time": "21:00", "numbers": "16 28 18 29 39 31"}]}
```

Results are provided for convenience only. Always confirm winning numbers with PCSO.
