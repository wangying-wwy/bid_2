@echo off
title GitHub Push Tool - bid_2
echo ======================================================
echo           Project: bid_2 - GitHub Initial Push
echo ======================================================
echo.
echo Step 1: Staging all files...
git add .
echo.
echo Step 2: Committing locally...
git commit -m "Deployment setup: security cleanup and workflow"
echo.
echo Step 3: Pushing to GitHub (main branch)...
echo ** NOTE: If a login window pops up, please complete the login. **
echo.
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [SUCCESS] Push completed successfully!
    echo You can now check your GitHub repo.
) else (
    echo.
    echo [ERROR] Push failed. 
    echo Please make sure you have Git installed and are logged in.
)

echo.
echo Press any key to close this window...
pause > nul
