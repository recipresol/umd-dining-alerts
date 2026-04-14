# umd-dining-alerts

Alerts when favorite dining options are available at UMD dining halls.

## What is set up

This repository now includes a GitHub Actions workflow that:

- runs once per day at `15:00 UTC`
- can also be triggered manually with `workflow_dispatch`
- installs Python dependencies
- runs `scripts/check_menu.py`
- sends a Gmail alert only when the script reports a match

`15:00 UTC` is `11:00 AM` in `America/New_York` during daylight saving time. GitHub Actions cron uses UTC, so you may want to adjust that later when Eastern Time shifts for standard time.

## Local development

Create and activate a virtual environment, then install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Run the menu check locally:

```bash
python3 scripts/check_menu.py
```

The script prints exactly one JSON object to stdout on success.

## Script contract

`scripts/check_menu.py` is the interface consumed by GitHub Actions.

Success behavior:

- exits with code `0`
- prints one JSON object to stdout

Failure behavior:

- exits non-zero
- prints an error message to stderr

Expected payload shape:

```json
{
  "matched": true,
  "subject": "UMD dining match found",
  "body": "North Dining Hall has ...",
  "matches": [
    {
      "location": "North Dining Hall",
      "item": "Example item"
    }
  ]
}
```

Current scaffold behavior:

- the script fetches breakfast, lunch, and dinner items from the UMD dining menu pages
- the matching hook lives in `find_matches(...)`
- if `UMD_DINING_FAVORITES` is set to a comma-separated list, the script treats those values as exact item-name matches
- if `UMD_DINING_FAVORITES` is not set, the script reports no matches

That gives you a working place to experiment without locking you into a final preference system yet.

## GitHub Actions setup

Add these repository secrets in GitHub:

- `ALERT_EMAIL_TO`
- `ALERT_EMAIL_FROM`
- `GMAIL_APP_PASSWORD`
- `UMD_DINING_FAVORITES`

Recommended values:

- `ALERT_EMAIL_TO`: the email address you want alerts sent to
- `ALERT_EMAIL_FROM`: your Gmail address
- `GMAIL_APP_PASSWORD`: a Gmail app password for that account
- `UMD_DINING_FAVORITES`: a comma-separated list of exact menu item names to alert on

The workflow uses Gmail SMTP at:

- host: `smtp.gmail.com`
- port: `465`

## Testing the workflow

Recommended testing flow:

1. Run `python3 scripts/check_menu.py` locally and confirm the output is valid JSON.
2. Set `UMD_DINING_FAVORITES` locally if you want an easy way to force matches while testing.
3. Push the repo to GitHub.
4. Add the required repository secrets.
5. Trigger the workflow manually from the Actions tab using `workflow_dispatch`.
6. Confirm:
   - the dependency install succeeds
   - the script output is shown in the workflow logs
   - no email is sent when `matched` is `false`
   - an email is sent when `matched` is `true`