# What changed

Existing files edited
- sleep/models.py: SleepRecord gains `source`, `start_time`, `end_time`
- sleep/views.py: new `sync_sleep` API, real analysis in `insights`, tracking page shows real state
- sleeply/urls.py: route `api/sleep/sync/`
- sleep/templates/insights.html, tracking.html, dashboard.html: static sample text replaced by real values; autotrack.js added (no CSS or layout changes)

New files
- sleep/migrations/0004_sleeprecord_auto_tracking.py (run `python manage.py migrate`)
- sleep/analysis.py and sleep/test_analysis.py
- sleep/static/sleep/autotrack.js
- mobile/ (Android app shell and the sleep-tracking plugin)

Untouched: style.css, dashboard.css, sleep.js, forms, admin pages, settings.
