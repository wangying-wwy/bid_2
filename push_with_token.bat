@echo off
setlocal
title GitHub Force Push Tool - bid_2
echo ======================================================
echo           Project: bid_2 - GitHub Force Push
echo ======================================================
echo.
echo [!] This script will help you push using your Token directly.
echo.

set /p GITHUB_TOKEN="Please paste your GitHub Personal Access Token (PAT): "

if "%GITHUB_TOKEN%"=="" (
    echo.
    echo ERROR: Token cannot be empty.
    pause
    exit /b
)

echo.
echo [1/3] Setting up temporary remote with token...
git remote set-url origin https://%GITHUB_TOKEN%@github.com/wangying-wwy/bid_2.git

echo.
echo [2/3] Pushing to GitHub...
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [SUCCESS] Push completed successfully!
) else (
    echo.
    echo [FAIL] Push failed. 
    echo 1. Check if the Token has 'repo' permissions.
    echo 2. Check if the Token is correctly copied.
)

echo.
echo [3/3] Cleaning up... (Removing token from local config)
git remote set-url origin https://github.com/wangying-wwy/bid_2.git

echo.
echo Done. Press any key to close...
pause > nul
