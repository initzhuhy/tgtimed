@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo 🚀 Telegram定时任务应用 - 快速开始
echo ==================================
echo.

REM 检查Docker
echo 🔍 检查系统要求...
docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker未安装
    echo 请访问 https://docs.docker.com/get-docker/ 安装Docker
    pause
    exit /b 1
)

docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker Compose未安装
    echo 请访问 https://docs.docker.com/compose/install/ 安装Docker Compose
    pause
    exit /b 1
)

echo ✅ 系统要求检查通过
echo.

REM 配置环境变量
if not exist .env (
    echo ⚙️  配置环境变量...
    copy .env.example .env >nul
    
    echo 请输入您的Telegram Bot Token:
    echo （从 @BotFather 获取，格式：123456789:ABCdefGHIjklMNOpqrsTUVwxyz）
    set /p BOT_TOKEN="Bot Token: "
    
    if "!BOT_TOKEN!"=="" (
        echo ❌ Bot Token不能为空
        pause
        exit /b 1
    )
    
    REM 更新.env文件
    powershell -Command "(Get-Content .env) -replace 'your_telegram_bot_token_here', '!BOT_TOKEN!' | Set-Content .env"
    
    echo ✅ 环境变量配置完成
) else (
    echo ℹ️  .env文件已存在，跳过配置
)

echo.

REM 创建必要目录
echo 📁 创建数据目录...
if not exist data mkdir data
if not exist backup mkdir backup
echo ✅ 目录创建完成
echo.

REM 构建和启动应用
echo 🔨 构建Docker镜像...
docker-compose build

echo.
echo 🚀 启动应用...
docker-compose up -d

echo.
echo ⏳ 等待服务启动...
timeout /t 15 /nobreak >nul

REM 检查服务状态
echo 🔍 检查服务状态...
curl -s http://localhost:8000/health >nul 2>&1
if errorlevel 1 (
    echo ⚠️  后端服务可能未完全启动，请稍后再试
) else (
    echo ✅ 后端服务正常
)

curl -s http://localhost:8080 >nul 2>&1
if errorlevel 1 (
    echo ⚠️  前端服务可能未完全启动，请稍后再试
) else (
    echo ✅ 前端服务正常
)

echo.
echo 🎉 部署完成！
echo ===============
echo.
echo 📱 Web界面: http://localhost:8080
echo 🔧 API文档: http://localhost:8000/docs
echo 💚 健康检查: http://localhost:8000/health
echo.
echo 📋 常用命令:
echo    查看日志: docker-compose logs -f
echo    停止服务: docker-compose down
echo    重启服务: docker-compose restart
echo.
echo 📖 详细文档:
echo    部署指南: docs\deployment.md
echo    使用指南: docs\usage.md
echo.
echo 🔧 创建第一个任务:
echo    1. 访问 http://localhost:8080
echo    2. 点击'添加任务'
echo    3. 填写任务信息（例如：目标@LSMCDLXBOT，消息/sign，定时0 9 * * *）
echo    4. 保存并启用任务
echo.
echo ✨ 享受自动化的乐趣吧！
echo.
pause