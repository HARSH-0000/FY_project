Write-Host "Recreating PostgreSQL container with password: root1234" -ForegroundColor Cyan
docker run -d --name irium-postgres `
    -e POSTGRES_PASSWORD=root1234 `
    -e POSTGRES_DB=irium_db `
    -p 5433:5432 `
    postgres:16-alpine

Write-Host "`nWaiting 15 seconds for PostgreSQL to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

Write-Host "`nPostgreSQL status:" -ForegroundColor Green
docker ps --filter "name=irium-postgres"

Write-Host "`nTesting connection..." -ForegroundColor Cyan
.\myenv_clean\Scripts\Activate.ps1
python -c "import psycopg2; conn = psycopg2.connect('postgresql://postgres:root1234@127.0.0.1:5433/irium_db'); print('✅ Connection successful!'); conn.close()"
