@echo off
title GitHub Push Tool (PAT Edition) - bid_2
echo ======================================================
echo           Project: bid_2 - GitHub Initial Push
echo ======================================================
echo.
echo [IMPORTANT] GitHub requires a Personal Access Token (PAT) instead of a password.
echo.
echo Step 1: Staging files...
git add .
echo.
echo Step 2: Committing locally...
git commit -m "Deployment setup: security cleanup and workflow"
echo.
echo Step 3: Pushing to GitHub...
echo.
echo 1. When prompted for Username: Enter your GitHub username.
echo 2. When prompted for Password: Paste your Personal Access Token (PAT).
echo.
echo >> TIP: When you paste the token, nothing will appear on screen (no dots or stars). 
echo >> THIS IS NORMAL. Just paste it and press Enter.
echo.
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [SUCCESS] Push completed successfully!
) else (
    echo.
    echo [ERROR] Push failed. 
    echo Please ensure you used your Personal Access Token as the password.
)

echo.
echo Press any key to close...
pause > nul
