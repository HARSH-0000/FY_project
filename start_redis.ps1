Write-Host "Starting Redis container..." -ForegroundColor Cyan
$existing = docker ps -a --filter "name=irium-redis" --format "{{.Names}}"
if ($existing -eq "irium-redis") {
    Write-Host "Found existing container, starting it..." -ForegroundColor Yellow
    docker start irium-redis
} else {
    Write-Host "Creating new Redis container..." -ForegroundColor Yellow
    docker run -d --name irium-redis -p 6379:6379 redis:alpine
}
Start-Sleep -Seconds 2
Write-Host "`nRedis status:" -ForegroundColor Green
docker ps --filter "name=irium-redis"
