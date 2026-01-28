#!/bin/bash

# Telegram定时任务应用停止脚本

echo "🛑 停止Telegram定时任务应用..."

# 停止并移除容器
docker-compose down

echo "✅ 应用已停止"
echo ""
echo "💡 提示:"
echo "   重新启动: ./scripts/start.sh"
echo "   查看数据: ls -la data/"
echo ""