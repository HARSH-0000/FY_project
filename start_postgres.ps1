Write-Host "Starting PostgreSQL container..." -ForegroundColor Cyan
$existing = docker ps -a --filter "name=irium-postgres" --format "{{.Names}}"
if ($existing -eq "irium-postgres") {
    Write-Host "Found existing container, starting it..." -ForegroundColor Yellow
    docker start irium-postgres
} else {
    Write-Host "Creating new PostgreSQL container..." -ForegroundColor Yellow
    docker run -d --name irium-postgres `
        -e POSTGRES_PASSWORD=root1234 `
        -e POSTGRES_DB=irium_db `
        -p 5433:5432 `
        postgres:16-alpine
}
Start-Sleep -Seconds 5
Write-Host "`nPostgreSQL status:" -ForegroundColor Green
docker ps --filter "name=irium-postgres"
Write-Host "`nTesting connection..." -ForegroundColor Yellow
$test = Test-NetConnection -ComputerName localhost -Port 5433 -WarningAction SilentlyContinue
if ($test.TcpTestSucceeded) {
    Write-Host "✅ PostgreSQL is accessible on localhost:5433" -ForegroundColor Green
} else {
    Write-Host "❌ PostgreSQL is not yet accessible" -ForegroundColor Red
}
