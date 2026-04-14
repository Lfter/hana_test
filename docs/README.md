# Hana Test Workspace

## Folder Layout
- `scripts/`: executable Python scripts.
  - `hana_pyside6.py` (WebEngine loader)
  - `test_pyqt6_rebuild.py` (native PyQt6 rebuild)
- `scenes/current/`: active scene bundle.
  - `test.devtools`, `test.html`, `hana.wasm`
- `scenes/archive/`: historical scene files.
- `.venv/`: project virtual environment (prompt set to `hana_test`).
- `.vscode/settings.json`: VS Code interpreter binding to project `.venv`.
- `requirements.txt`: project dependencies snapshot.

## Run
```bash
cd /Users/ltzz/Desktop/Python/hana_test
./.venv/bin/python scripts/hana_pyside6.py
./.venv/bin/python scripts/test_pyqt6_rebuild.py
```

## Reinstall Dependencies
```bash
cd /Users/ltzz/Desktop/Python/hana_test
./.venv/bin/python -m pip install -r requirements.txt
```
