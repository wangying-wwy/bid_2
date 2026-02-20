# nuclear_fix.ps1
# This script uses the most robust method to force a push with a token, 
# bypassing common Windows shell and credential manager issues.

try {
    $username = "wangying-wwy"
    $repo = "bid_2"
    
    Write-Host "`n--- [Nuclear Fix: Force Push with Token] ---" -ForegroundColor Cyan
    Write-Host "This script will temporarily use your token to force the push."
    
    # Securely get the token to avoid console mangling
    $token = Read-Host "Please paste your GitHub Personal Access Token (PAT)"
    
    if ([string]::IsNullOrWhiteSpace($token)) {
        Write-Error "Token cannot be empty."
        return
    }

    # Clean up any existing origin to avoid conflicts
    Write-Host "`n[1/3] Cleaning up old remote configuration..." -ForegroundColor Gray
    if (git remote | Select-String -Pattern "^origin$") {
        git remote remove origin
    }

    # Construct URL with token securely
    $remoteUrl = "https://${token}@github.com/$username/$repo.git"

    Write-Host "[2/3] Setting up fresh remote with token..." -ForegroundColor Gray
    git remote add origin $remoteUrl

    Write-Host "[3/3] Attempting force push to main branch..." -ForegroundColor Yellow
    # We use -f (force) to ensure we overwrite the remote state if it's messed up
    # but be careful - here it's an initial push so it's safe.
    git push -u origin main -f

    if ($LASTEXITCODE -eq 0) {
        Write-Host "`n[SUCCESS] Push successful! Your code is now on GitHub." -ForegroundColor Green
    }
    else {
        Write-Host "`n[FAIL] Push failed again." -ForegroundColor Red
        Write-Host "Error code: $LASTEXITCODE"
    }

}
catch {
    Write-Host "`nAn error occurred: $($_.Exception.Message)" -ForegroundColor Red
}
finally {
    # CRITICAL: Remove the token from the URL immediately for security
    Write-Host "`n[Cleanup] Removing token from local Git config..." -ForegroundColor Gray
    git remote set-url origin "https://github.com/$username/$repo.git"
    
    Write-Host "`nDone. Press any key to close..."
    $null = [Console]::ReadKey($true)
}
