# Real-Time Irish Grid & Carbon-Intensity Pipeline
## Local Postgres & Gold Load

```powershell
docker compose -f docker/docker-compose.yml up -d
Get-Content infra\sql\001_gold_carbon_intensity.sql | docker exec -i irish_grid_postgres psql -U grid_user -d irish_grid
\$env:DATABASE_URL="postgresql://grid_user:grid_password@127.0.0.1:5433/irish_grid"
python loaders\silver_to_gold.py