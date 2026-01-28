# Telegram定时任务应用 Makefile

.PHONY: help build start stop restart logs clean backup

# 默认目标
help:
	@echo "Telegram定时任务管理系统"
	@echo ""
	@echo "可用命令:"
	@echo "  make build    - 构建Docker镜像"
	@echo "  make start    - 启动应用"
	@echo "  make stop     - 停止应用"
	@echo "  make restart  - 重启应用"
	@echo "  make logs     - 查看日志"
	@echo "  make clean    - 清理Docker资源"
	@echo "  make backup   - 备份数据"
	@echo "  make setup    - 初始化环境"

# 初始化环境
setup:
	@echo "🔧 初始化环境..."
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✅ 已创建.env文件，请编辑并填入您的Telegram Bot Token"; \
	else \
		echo "ℹ️  .env文件已存在"; \
	fi
	@mkdir -p data
	@mkdir -p backup
	@chmod +x scripts/*.sh
	@echo "✅ 环境初始化完成"

# 构建镜像
build:
	@echo "🔨 构建Docker镜像..."
	docker-compose build

# 启动应用
start: setup
	@echo "🚀 启动应用..."
	docker-compose up -d
	@echo "✅ 应用已启动"
	@echo "📱 Web界面: http://localhost:8080"
	@echo "🔧 API文档: http://localhost:8000/docs"

# 停止应用
stop:
	@echo "🛑 停止应用..."
	docker-compose down
	@echo "✅ 应用已停止"

# 重启应用
restart:
	@echo "🔄 重启应用..."
	docker-compose restart
	@echo "✅ 应用已重启"

# 查看日志
logs:
	docker-compose logs -f

# 清理Docker资源
clean:
	@echo "🧹 清理Docker资源..."
	docker-compose down --rmi all --volumes --remove-orphans
	docker system prune -f
	@echo "✅ 清理完成"

# 备份数据
backup:
	@echo "💾 备份数据..."
	@mkdir -p backup
	@if [ -f data/tasks.db ]; then \
		cp data/tasks.db backup/tasks_$(shell date +%Y%m%d_%H%M%S).db; \
		echo "✅ 数据库备份完成"; \
	else \
		echo "⚠️  未找到数据库文件"; \
	fi
	@tar -czf backup/data_$(shell date +%Y%m%d_%H%M%S).tar.gz data/
	@echo "✅ 数据目录备份完成"

# 开发模式
dev:
	@echo "🔧 启动开发模式..."
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up --build

# 查看状态
status:
	@echo "📊 应用状态:"
	@docker-compose ps
	@echo ""
	@echo "🔍 健康检查:"
	@curl -s http://localhost:8000/health | python -m json.tool || echo "❌ 后端服务不可用"

# 更新应用
update:
	@echo "🔄 更新应用..."
	git pull
	docker-compose down
	docker-compose up -d --build
	@echo "✅ 更新完成"