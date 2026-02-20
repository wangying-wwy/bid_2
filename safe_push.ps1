# safe_push.ps1
# 使用此脚本安全地推送到 GitHub
try {
    $username = "wangying-wwy"
    $repo = "bid_2"

    Write-Host "正在准备安全推送到 GitHub..." -ForegroundColor Cyan

    # 使用标准 HTTPS URL。Git 将使用您的凭据管理器或提示输入
    $remoteUrl = "https://github.com/$($username)/$($repo).git"

    if (git remote | Select-String -Pattern "^origin$") {
        git remote set-url origin $remoteUrl
    }
    else {
        git remote add origin $remoteUrl
    }

    Write-Host "正在推送到 main 分支..." -ForegroundColor Yellow
    git branch -M main
    git add .
    git commit -m "部署设置：安全清理和工作流导入"
    
    Write-Host "提示：如果弹出登录窗口，请完成登录过程。" -ForegroundColor Gray
    git push -u origin main

    Write-Host "`n推送完成！" -ForegroundColor Green
}
catch {
    Write-Host "`n推送失败: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "提示：请确保已安装 Git 并且已在本地配置 GitHub 访问权限。" -ForegroundColor Yellow
}
finally {
    Write-Host "`n窗口将在按键后关闭..."
    pause
}
