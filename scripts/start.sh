#!/bin/bash

# Telegram定时任务应用启动脚本

echo "🚀 启动Telegram定时任务应用..."

# 检查.env文件
if [ ! -f .env ]; then
    echo "❌ 未找到.env文件，请先复制.env.example并配置"
    echo "   cp .env.example .env"
    echo "   然后编辑.env文件，填入您的Telegram Bot Token"
    exit 1
fi

# 检查Docker和Docker Compose
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安装，请先安装Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 创建数据目录
mkdir -p data

# 启动服务
echo "📦 构建并启动容器..."
docker-compose up -d --build

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo "🔍 检查服务状态..."
docker-compose ps

# 显示访问信息
echo ""
echo "✅ 应用启动完成！"
echo ""
echo "📱 Web界面: http://localhost:8080"
echo "🔧 API文档: http://localhost:8000/docs"
echo "💚 健康检查: http://localhost:8000/health"
echo ""
echo "📋 常用命令:"
echo "   查看日志: docker-compose logs -f"
echo "   停止服务: docker-compose down"
echo "   重启服务: docker-compose restart"
echo ""