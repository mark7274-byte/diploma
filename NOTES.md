# Test Case Manager - Quick Reference

## Files (keep only these)
- `app_enhanced.py` — main UI app
- `db_enhanced.py` — database layer (bcrypt, sessions, all DB funcs)
- `styles.qss` — dark theme stylesheet
- `setup_enhanced_database.py` — creates DB with sample data
- `password_field.py` — show/hide password widget
- `NOTES.md` — this file

## Run
```bash
pip install PySide6 bcrypt
python setup_enhanced_database.py   # first time only
python app_enhanced.py
```
Login: `admin` / `Admin123!`

## DB Schema (SQLite: app.db)
users, login_attempts, user_sessions, password_reset_tokens, projects, project_members, test_cases, executions, comments, attachments, activity_log, test_suites, suite_members

## Roles: owner > editor > viewer

## Key features done
- bcrypt password hashing, account lockout (5 attempts/15min), sessions (24hr)
- Back to Projects button in MainWindow sidebar
- All dialogs have ← Back buttons
- Bulk operations, import/export, test suites, activity log, statistics

## Turso (cloud DB option)
Config in turso_config.json. To migrate: replace sqlite3 in db_enhanced.py with libsql-experimental driver.
URL: libsql://test-mark7274-byte.aws-eu-west-1.turso.io

## PyInstaller
```bash
pyinstaller --onedir --windowed --name TestCaseManager --add-data "styles.qss;." app_enhanced.py
```
