# PostgreSQL Connection Fix Script
# This script will help you fix the PostgreSQL password issue

Write-Host "`n==================================================================" -ForegroundColor Cyan
Write-Host "         PostgreSQL Connection Fix for Irium Project" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

Write-Host "`nCurrent Issue:" -ForegroundColor Yellow
Write-Host "  - App expects PostgreSQL password: 'root'" -ForegroundColor White
Write-Host "  - PostgreSQL has different password" -ForegroundColor White
Write-Host "  - App is falling back to SQLite (data/irium.db)" -ForegroundColor White
Write-Host "  - You see empty tables in pgAdmin (PostgreSQL)" -ForegroundColor White

Write-Host "`n==================================================================" -ForegroundColor Cyan
Write-Host "                         SOLUTION OPTIONS" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

Write-Host "`nOption 1: Fix PostgreSQL Password (Recommended)" -ForegroundColor Green
Write-Host "  We'll update the PostgreSQL password to match the app" -ForegroundColor White

Write-Host "`nOption 2: Continue Using SQLite" -ForegroundColor Green
Write-Host "  SQLite is already working and has 3 chats saved" -ForegroundColor White

Write-Host "`nOption 3: Update App to Use Your PostgreSQL Password" -ForegroundColor Green
Write-Host "  Change the app's .env file to match your PostgreSQL password" -ForegroundColor White

Write-Host "`n==================================================================" -ForegroundColor Cyan

# Ask user for choice
$choice = Read-Host "`nEnter your choice (1, 2, or 3)"

switch ($choice) {
    "1" {
        Write-Host "`n[Option 1] Fixing PostgreSQL Password..." -ForegroundColor Cyan
        Write-Host "`nI need your PostgreSQL superuser (postgres) password." -ForegroundColor Yellow
        Write-Host "This is typically the password you set during PostgreSQL installation." -ForegroundColor Yellow
        
        $postgresPassword = Read-Host "`nEnter postgres superuser password" -AsSecureString
        $postgresPasswordPlain = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
            [Runtime.InteropServices.Marshal]::SecureStringToBSTR($postgresPassword)
        )
        
        Write-Host "`nAttempting to fix password..." -ForegroundColor Cyan
        
        # Set environment variable for password
        $env:PGPASSWORD = $postgresPasswordPlain
        
        # Try to connect and update password
        $output = psql -h localhost -p 5433 -U postgres -d postgres -c "ALTER USER irium WITH PASSWORD 'root'; GRANT ALL PRIVILEGES ON DATABASE irium_db TO irium;" 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "`n✅ SUCCESS! Password updated to 'root'" -ForegroundColor Green
            Write-Host "`nNow restart your application:" -ForegroundColor Cyan
            Write-Host "  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000" -ForegroundColor White
            Write-Host "`nYou should see: 'Database: PostgreSQL connected successfully'" -ForegroundColor Green
        } else {
            Write-Host "`n❌ Failed to update password" -ForegroundColor Red
            Write-Host "Error: $output" -ForegroundColor Red
            Write-Host "`nTrying alternative method..." -ForegroundColor Yellow
            
            # Try creating the user if it doesn't exist
            $output2 = psql -h localhost -p 5433 -U postgres -d postgres -c "DROP USER IF EXISTS irium; CREATE USER irium WITH PASSWORD 'root'; GRANT ALL PRIVILEGES ON DATABASE irium_db TO irium; GRANT ALL ON SCHEMA public TO irium;" 2>&1
            
            if ($LASTEXITCODE -eq 0) {
                Write-Host "✅ User recreated successfully!" -ForegroundColor Green
            } else {
                Write-Host "❌ Still failed. Manual intervention required." -ForegroundColor Red
                Write-Host "`nPlease run this in pgAdmin Query Tool:" -ForegroundColor Yellow
                Write-Host "  ALTER USER irium WITH PASSWORD 'root';" -ForegroundColor White
            }
        }
    }
    
    "2" {
        Write-Host "`n[Option 2] Continue Using SQLite" -ForegroundColor Cyan
        Write-Host "`nSQLite is already working! Your data is saved in:" -ForegroundColor Green
        Write-Host "  C:\Users\Harsh\OneDrive\Desktop\FY Project 11\data\irium.db" -ForegroundColor White
        
        Write-Host "`nTo view SQLite data, you can:" -ForegroundColor Cyan
        Write-Host "  1. Download DB Browser for SQLite: https://sqlitebrowser.org/" -ForegroundColor White
        Write-Host "  2. Open the irium.db file" -ForegroundColor White
        Write-Host "  3. Browse the 'anonymous_chats' table" -ForegroundColor White
        
        Write-Host "`nCurrent SQLite data: 3 chats saved" -ForegroundColor Green
        
        # Update .env to explicitly use SQLite
        Write-Host "`nWould you like to update .env to explicitly use SQLite? (y/n)" -ForegroundColor Yellow
        $updateEnv = Read-Host
        
        if ($updateEnv -eq "y") {
            $envContent = Get-Content ".env"
            $envContent = $envContent -replace "DATABASE_URL=postgresql.*", "# DATABASE_URL=postgresql://irium:root@localhost:5433/irium_db`nDATABASE_URL=sqlite:///./data/irium.db"
            $envContent | Set-Content ".env"
            Write-Host "✅ .env updated to use SQLite explicitly" -ForegroundColor Green
        }
    }
    
    "3" {
        Write-Host "`n[Option 3] Update App Configuration" -ForegroundColor Cyan
        Write-Host "`nWhat is the current password for PostgreSQL user 'irium'?" -ForegroundColor Yellow
        $currentPassword = Read-Host "Enter password"
        
        # Update .env file
        $envContent = Get-Content ".env"
        $envContent = $envContent -replace "DATABASE_URL=postgresql://irium:.*@localhost:5433/irium_db", "DATABASE_URL=postgresql://irium:$currentPassword@localhost:5433/irium_db"
        $envContent | Set-Content ".env"
        
        Write-Host "`n✅ .env file updated!" -ForegroundColor Green
        Write-Host "New connection string:" -ForegroundColor Cyan
        Write-Host "  DATABASE_URL=postgresql://irium:$currentPassword@localhost:5433/irium_db" -ForegroundColor White
        
        Write-Host "`nNow restart your application to use the new password." -ForegroundColor Yellow
    }
    
    default {
        Write-Host "`n❌ Invalid choice. Please run the script again." -ForegroundColor Red
    }
}

Write-Host "`n==================================================================" -ForegroundColor Cyan
Write-Host "                    VERIFICATION STEPS" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

Write-Host "`n1. Restart the application" -ForegroundColor Yellow
Write-Host "   cd 'C:\Users\Harsh\OneDrive\Desktop\FY Project 11'" -ForegroundColor White
Write-Host "   .\venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000" -ForegroundColor White

Write-Host "`n2. Check the startup logs for:" -ForegroundColor Yellow
Write-Host "   ✅ 'Database: PostgreSQL connected successfully'" -ForegroundColor Green
Write-Host "   OR" -ForegroundColor White
Write-Host "   ✅ 'Using SQLite database at ...'" -ForegroundColor Green

Write-Host "`n3. Make a test query at http://localhost:8000" -ForegroundColor Yellow

Write-Host "`n4. Check the database:" -ForegroundColor Yellow
Write-Host "   PostgreSQL: Use pgAdmin or psql" -ForegroundColor White
Write-Host "   SQLite: Use DB Browser or python" -ForegroundColor White

Write-Host "`n==================================================================" -ForegroundColor Cyan

Write-Host "`nFor more details, see:" -ForegroundColor Cyan
Write-Host "  documentation/DATABASE_SAVING_FIX.md" -ForegroundColor White

Write-Host "`nPress any key to exit..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
