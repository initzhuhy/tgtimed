#!/bin/bash

# Telegram定时任务应用 - 快速开始脚本
# 一键部署和配置应用

set -e

echo "🚀 Telegram定时任务应用 - 快速开始"
echo "=================================="
echo ""

# 检查系统要求
echo "🔍 检查系统要求..."

# 检查Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安装"
    echo "请访问 https://docs.docker.com/get-docker/ 安装Docker"
    exit 1
fi

# 检查Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose未安装"
    echo "请访问 https://docs.docker.com/compose/install/ 安装Docker Compose"
    exit 1
fi

echo "✅ 系统要求检查通过"
echo ""

# 配置环境变量
if [ ! -f .env ]; then
    echo "⚙️  配置环境变量..."
    cp .env.example .env
    
    echo "请输入您的Telegram Bot Token:"
    echo "（从 @BotFather 获取，格式：123456789:ABCdefGHIjklMNOpqrsTUVwxyz）"
    read -p "Bot Token: " BOT_TOKEN
    
    if [ -z "$BOT_TOKEN" ]; then
        echo "❌ Bot Token不能为空"
        exit 1
    fi
    
    # 更新.env文件
    sed -i.bak "s/your_telegram_bot_token_here/$BOT_TOKEN/" .env
    rm .env.bak 2>/dev/null || true
    
    echo "✅ 环境变量配置完成"
else
    echo "ℹ️  .env文件已存在，跳过配置"
fi

echo ""

# 创建必要目录
echo "📁 创建数据目录..."
mkdir -p data
mkdir -p backup
echo "✅ 目录创建完成"
echo ""

# 设置脚本权限
chmod +x scripts/*.sh

# 构建和启动应用
echo "🔨 构建Docker镜像..."
docker-compose build

echo ""
echo "🚀 启动应用..."
docker-compose up -d

echo ""
echo "⏳ 等待服务启动..."
sleep 15

# 检查服务状态
echo "🔍 检查服务状态..."
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ 后端服务正常"
else
    echo "⚠️  后端服务可能未完全启动，请稍后再试"
fi

if curl -s http://localhost:8080 > /dev/null; then
    echo "✅ 前端服务正常"
else
    echo "⚠️  前端服务可能未完全启动，请稍后再试"
fi

echo ""
echo "🎉 部署完成！"
echo "==============="
echo ""
echo "📱 Web界面: http://localhost:8080"
echo "🔧 API文档: http://localhost:8000/docs"
echo "💚 健康检查: http://localhost:8000/health"
echo ""
echo "📋 常用命令:"
echo "   查看日志: docker-compose logs -f"
echo "   停止服务: docker-compose down"
echo "   重启服务: docker-compose restart"
echo "   或使用: make help"
echo ""
echo "📖 详细文档:"
echo "   部署指南: docs/deployment.md"
echo "   使用指南: docs/usage.md"
echo ""
echo "🔧 创建第一个任务:"
echo "   1. 访问 http://localhost:8080"
echo "   2. 点击'添加任务'"
echo "   3. 填写任务信息（例如：目标@LSMCDLXBOT，消息/sign，定时0 9 * * *）"
echo "   4. 保存并启用任务"
echo ""
echo "✨ 享受自动化的乐趣吧！"