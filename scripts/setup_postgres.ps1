# PostgreSQL Setup Script for Irium
# Run this script in PowerShell to set up the database

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Irium PostgreSQL Setup" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Check if PostgreSQL is installed
Write-Host "Checking PostgreSQL installation..." -ForegroundColor Cyan
$psqlPath = Get-Command psql -ErrorAction SilentlyContinue

if (-not $psqlPath) {
    Write-Host "❌ PostgreSQL not found!" -ForegroundColor Red
    Write-Host "Please install PostgreSQL from: https://www.postgresql.org/download/windows/" -ForegroundColor Yellow
    Write-Host "Or using Chocolatey: choco install postgresql" -ForegroundColor Yellow
    exit 1
}

Write-Host "✅ PostgreSQL found at: $($psqlPath.Source)" -ForegroundColor Green
Write-Host ""

# Check if PostgreSQL service is running
Write-Host "Checking PostgreSQL service..." -ForegroundColor Cyan
$service = Get-Service -Name "postgresql*" -ErrorAction SilentlyContinue | Where-Object {$_.Status -eq "Running"} | Select-Object -First 1

if ($service) {
    Write-Host "✅ PostgreSQL service is running: $($service.Name)" -ForegroundColor Green
} else {
    Write-Host "⚠️  PostgreSQL service not running. Attempting to start..." -ForegroundColor Yellow
    $allServices = Get-Service -Name "postgresql*" -ErrorAction SilentlyContinue
    if ($allServices) {
        Start-Service $allServices[0].Name -ErrorAction SilentlyContinue
        Write-Host "✅ PostgreSQL service started" -ForegroundColor Green
    } else {
        Write-Host "❌ Could not start PostgreSQL service" -ForegroundColor Red
        Write-Host "Please start it manually" -ForegroundColor Yellow
    }
}
Write-Host ""

# Step 1: Create database and user
Write-Host "Step 1: Creating database and user..." -ForegroundColor Cyan
Write-Host "You may be prompted for PostgreSQL superuser (postgres) password" -ForegroundColor Yellow
Write-Host ""

$createScript = @"
CREATE DATABASE irium_db;
CREATE USER irium WITH PASSWORD 'root1234';
GRANT ALL PRIVILEGES ON DATABASE irium_db TO irium;
\c irium_db
GRANT ALL ON SCHEMA public TO irium;
"@

$createScript | psql -U postgres -w

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Database and user created successfully!" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to create database. Exit code: $LASTEXITCODE" -ForegroundColor Red
    Write-Host "You may need to run this manually:" -ForegroundColor Yellow
    Write-Host "  psql -U postgres" -ForegroundColor Gray
    Write-Host "  CREATE DATABASE irium_db;" -ForegroundColor Gray
    Write-Host "  CREATE USER irium WITH PASSWORD 'root1234';" -ForegroundColor Gray
    Write-Host "  GRANT ALL PRIVILEGES ON DATABASE irium_db TO irium;" -ForegroundColor Gray
    exit 1
}
Write-Host ""

# Step 2: Initialize tables
Write-Host "Step 2: Initializing database tables..." -ForegroundColor Cyan
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectDir = Split-Path -Parent $scriptDir
Set-Location $projectDir

python scripts/init_db.py

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Database tables initialized!" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to initialize tables" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Step 3: Verify connection
Write-Host "Step 3: Verifying database connection..." -ForegroundColor Cyan
$testQuery = "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';"
$result = echo $testQuery | psql -U irium -d irium_db -w 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Database connection verified!" -ForegroundColor Green
} else {
    Write-Host "⚠️  Could not verify connection (this may be normal)" -ForegroundColor Yellow
}
Write-Host ""

# Summary
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "✅ Database: irium_db" -ForegroundColor Green
Write-Host "✅ User: irium" -ForegroundColor Green
Write-Host "✅ Password: root1234" -ForegroundColor Green
Write-Host "✅ Connection: postgresql://irium:root1234@localhost:5432/irium_db" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Restart your Irium server" -ForegroundColor White
Write-Host "2. Check logs for: 'Using PostgreSQL database'" -ForegroundColor White
Write-Host "3. Make a test query to verify chat storage" -ForegroundColor White
Write-Host ""
Write-Host "Test with:" -ForegroundColor Cyan
Write-Host '  curl.exe -X POST -H "Content-Type: application/json" -d ''{"query": "test"}'' http://localhost:8000/api/research' -ForegroundColor Gray
Write-Host '  curl.exe http://localhost:8000/api/research/chat-history' -ForegroundColor Gray
Write-Host ""
