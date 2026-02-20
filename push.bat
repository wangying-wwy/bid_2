@echo off
title GitHub Push Tool (Clean Refresh) - bid_2
echo ======================================================
echo           Project: bid_2 - GitHub Initial Push
echo ======================================================
echo.
echo [1/3] Clearing old credentials...
git credential-manager clear https://github.com
echo.
echo [2/3] Adding changes...
git add .
git commit -m "Deployment setup: repository and workflow"
echo.
echo [3/3] Pushing to GitHub (main branch)...
echo.
echo >> USE YOUR PERSONAL ACCESS TOKEN (PAT) AS THE PASSWORD.
echo >> Username: wangying-wwy
echo >> Password: (Paste your PAT here - it will be invisible)
echo.
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [SUCCESS] Push completed successfully!
) else (
    echo.
    echo [FAIL] Authentication failed again. 
    echo Please ensure your PAT has 'repo' permissions.
)

echo.
pause
