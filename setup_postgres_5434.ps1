Write-Host "Creating PostgreSQL on port 5434 (avoiding port 5433 conflict)..." -ForegroundColor Cyan
docker run -d --name irium-postgres `
    -e POSTGRES_PASSWORD=root1234 `
    -e POSTGRES_DB=irium_db `
    -p 5434:5432 `
    postgres:16-alpine

Write-Host "`nWaiting for PostgreSQL to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

Write-Host "`nSetting password via SQL..." -ForegroundColor Cyan
docker exec irium-postgres psql -U postgres -c "ALTER USER postgres WITH PASSWORD 'root1234';"

Write-Host "`nPostgreSQL ready!" -ForegroundColor Green
docker ps --filter "name=irium-postgres"

Write-Host "`nTesting connection on port 5434..." -ForegroundColor Cyan
.\myenv_clean\Scripts\Activate.ps1
python -c "import psycopg2; conn = psycopg2.connect('postgresql://postgres:root1234@127.0.0.1:5434/irium_db'); print('✅ Connection successful!'); conn.close()"
