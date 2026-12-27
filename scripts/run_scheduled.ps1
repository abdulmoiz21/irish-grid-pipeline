$ErrorActionPreference = "Stop"
Set-Location "D:\de\irish-grid-pipeline"
$env:DATABASE_URL = "postgresql://grid_user:grid_password@127.0.0.1:5433/irish_grid"
& ".\.venv\Scripts\python.exe" run_pipeline.py *>> ".\logs\pipeline.log"
