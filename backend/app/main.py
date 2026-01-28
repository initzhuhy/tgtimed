import os
import logging
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import sqlite3
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from croniter import croniter
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError, PhoneCodeInvalidError

# 配置日志
import time
import os
# 设置时区
os.environ['TZ'] = 'Asia/Shanghai'
if hasattr(time, 'tzset'):
    time.tzset()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# 全局变量
scheduler = AsyncIOScheduler()
telegram_client = None
db_path = "/app/data/tasks.db"

# Pydantic模型
class TaskCreate(BaseModel):
    name: str
    target_id: str
    message_content: str
    cron_expression: str
    is_active: bool = True

class TaskUpdate(BaseModel):
    name: Optional[str] = None
    target_id: Optional[str] = None
    message_content: Optional[str] = None
    cron_expression: Optional[str] = None
    is_active: Optional[bool] = None

class LoginRequest(BaseModel):
    phone: Optional[str] = None
    code: Optional[str] = None
    password: Optional[str] = None

# 数据库初始化
def init_db():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            target_id TEXT NOT NULL,
            message_content TEXT NOT NULL,
            cron_expression TEXT NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS task_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            task_name TEXT NOT NULL,
            executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL,
            response_message TEXT,
            error_message TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

# Telegram客户端管理
async def get_telegram_client():
    global telegram_client
    if telegram_client is None:
        api_id = os.getenv("TELEGRAM_API_ID")
        api_hash = os.getenv("TELEGRAM_API_HASH")
        
        if not api_id or not api_hash:
            raise ValueError("TELEGRAM_API_ID and TELEGRAM_API_HASH are required")
        
        telegram_client = TelegramClient(
            "/app/data/user_session", 
            int(api_id), 
            api_hash
        )
    
    return telegram_client

# 任务执行函数
async def execute_task(task_id: int):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        task = cursor.fetchone()
        
        if not task:
            logger.error(f"Task {task_id} not found")
            return
        
        task_name = task[1]
        target_id = task[2]
        message_content = task[3]
        
        logger.info(f"Executing task {task_id}: {task_name}")
        
        client = await get_telegram_client()
        
        if not client.is_connected():
            await client.connect()
        
        if not await client.is_user_authorized():
            logger.error("Telegram client not authorized")
            cursor.execute('''
                INSERT INTO task_logs (task_id, task_name, status, error_message)
                VALUES (?, ?, ?, ?)
            ''', (task_id, task_name, "failed", "Telegram client not authorized"))
            conn.commit()
            return
        
        sent_message = await client.send_message(target_id, message_content)
        
        await asyncio.sleep(3)
        
        response_text = "消息发送成功"
        try:
            async for msg in client.iter_messages(target_id, limit=1):
                if msg.id > sent_message.id and msg.text:
                    response_text = msg.text
                    break
        except Exception as e:
            logger.warning(f"Failed to get response: {e}")
        
        cursor.execute('''
            INSERT INTO task_logs (task_id, task_name, status, response_message)
            VALUES (?, ?, ?, ?)
        ''', (task_id, task_name, "success", response_text))
        
        logger.info(f"Task {task_id} executed successfully")
        
    except Exception as e:
        logger.error(f"Error executing task {task_id}: {e}")
        cursor.execute('''
            INSERT INTO task_logs (task_id, task_name, status, error_message)
            VALUES (?, ?, ?, ?)
        ''', (task_id, task_name, "failed", str(e)))
    
    finally:
        conn.commit()
        conn.close()

# 调度器管理
def add_job(task_id: int, cron_expression: str, task_name: str):
    try:
        trigger = CronTrigger.from_crontab(cron_expression)
        scheduler.add_job(
            func=execute_task,
            trigger=trigger,
            args=[task_id],
            id=f"task_{task_id}",
            name=task_name,
            replace_existing=True
        )
        logger.info(f"Added job for task {task_id}: {task_name}")
    except Exception as e:
        logger.error(f"Failed to add job for task {task_id}: {e}")

def remove_job(task_id: int):
    try:
        scheduler.remove_job(f"task_{task_id}")
        logger.info(f"Removed job for task {task_id}")
    except Exception as e:
        logger.error(f"Failed to remove job for task {task_id}: {e}")

def load_tasks():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id, cron_expression, name FROM tasks WHERE is_active = 1")
    tasks = cursor.fetchall()
    conn.close()
    
    for task in tasks:
        add_job(task[0], task[1], task[2])
    
    logger.info(f"Loaded {len(tasks)} active tasks")

# 应用生命周期
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Telegram Scheduler Application")
    
    init_db()
    logger.info("Database initialized")
    
    scheduler.start()
    logger.info("Scheduler started")
    
    load_tasks()
    
    yield
    
    scheduler.shutdown()
    logger.info("Scheduler stopped")

# 创建FastAPI应用
app = FastAPI(
    title="Telegram定时任务管理系统",
    description="轻量级Telegram定时任务管理和执行系统",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """根路径重定向到API文档"""
    return RedirectResponse(url="/docs")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "Telegram Scheduler is running"}

@app.get("/api/status")
async def get_status():
    jobs = scheduler.get_jobs()
    return {
        "scheduler_running": scheduler.running,
        "active_jobs": len(jobs),
        "jobs": [
            {
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None
            }
            for job in jobs
        ]
    }

@app.get("/api/auth/status")
async def get_auth_status():
    try:
        client = await get_telegram_client()
        if not client.is_connected():
            await client.connect()
        
        if await client.is_user_authorized():
            me = await client.get_me()
            return {
                "authenticated": True,
                "message": f"已连接到Telegram: {me.first_name}"
            }
        else:
            return {
                "authenticated": False,
                "message": "需要登录"
            }
    except Exception as e:
        return {
            "authenticated": False,
            "message": f"连接失败: {str(e)}"
        }

@app.post("/api/auth/login")
async def login(request: LoginRequest):
    try:
        client = await get_telegram_client()
        if not client.is_connected():
            await client.connect()
        
        if request.code:
            try:
                await client.sign_in(
                    phone=os.getenv("TELEGRAM_PHONE") or request.phone,
                    code=request.code
                )
                return {"success": True, "message": "登录成功"}
            except SessionPasswordNeededError:
                if request.password:
                    await client.sign_in(password=request.password)
                    return {"success": True, "message": "登录成功"}
                else:
                    return {"success": False, "message": "需要两步验证密码", "needs_password": True}
            except PhoneCodeInvalidError:
                return {"success": False, "message": "验证码无效"}
        
        elif request.phone:
            os.environ["TELEGRAM_PHONE"] = request.phone
            await client.send_code_request(request.phone)
            return {"success": False, "message": "验证码已发送", "needs_code": True}
        
        else:
            return {"success": False, "message": "需要手机号码"}
            
    except Exception as e:
        return {"success": False, "message": f"登录失败: {str(e)}"}

@app.get("/api/tasks/")
async def get_tasks():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks ORDER BY created_at DESC")
    tasks = cursor.fetchall()
    conn.close()
    
    return [
        {
            "id": task[0],
            "name": task[1],
            "target_id": task[2],
            "message_content": task[3],
            "cron_expression": task[4],
            "is_active": bool(task[5]),
            "created_at": task[6],
            "updated_at": task[7]
        }
        for task in tasks
    ]

@app.post("/api/tasks/")
async def create_task(task_data: TaskCreate):
    if not croniter.is_valid(task_data.cron_expression):
        raise HTTPException(status_code=400, detail="Invalid cron expression")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO tasks (name, target_id, message_content, cron_expression, is_active)
        VALUES (?, ?, ?, ?, ?)
    ''', (
        task_data.name,
        task_data.target_id,
        task_data.message_content,
        task_data.cron_expression,
        task_data.is_active
    ))
    
    task_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    if task_data.is_active:
        add_job(task_id, task_data.cron_expression, task_data.name)
    
    return {"id": task_id, "message": "Task created successfully"}

@app.post("/api/tasks/{task_id}/execute")
async def execute_task_now(task_id: int):
    try:
        await execute_task(task_id)
        return {"message": "Task executed successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to execute task: {str(e)}")

@app.put("/api/tasks/{task_id}")
async def update_task(task_id: int, task_data: TaskUpdate):
    """更新任务"""
    if task_data.cron_expression and not croniter.is_valid(task_data.cron_expression):
        raise HTTPException(status_code=400, detail="Invalid cron expression")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 检查任务是否存在
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    task = cursor.fetchone()
    if not task:
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    # 构建更新语句
    updates = []
    values = []
    
    if task_data.name is not None:
        updates.append("name = ?")
        values.append(task_data.name)
    if task_data.target_id is not None:
        updates.append("target_id = ?")
        values.append(task_data.target_id)
    if task_data.message_content is not None:
        updates.append("message_content = ?")
        values.append(task_data.message_content)
    if task_data.cron_expression is not None:
        updates.append("cron_expression = ?")
        values.append(task_data.cron_expression)
    if task_data.is_active is not None:
        updates.append("is_active = ?")
        values.append(task_data.is_active)
    
    updates.append("updated_at = CURRENT_TIMESTAMP")
    values.append(task_id)
    
    cursor.execute(f'''
        UPDATE tasks SET {", ".join(updates)}
        WHERE id = ?
    ''', values)
    
    conn.commit()
    
    # 获取更新后的任务
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    updated_task = cursor.fetchone()
    conn.close()
    
    # 更新调度器
    remove_job(task_id)
    if updated_task[5]:  # is_active
        add_job(task_id, updated_task[4], updated_task[1])  # id, cron_expression, name
    
    return {"message": "Task updated successfully"}

@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: int):
    """删除任务"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    conn.commit()
    conn.close()
    
    # 从调度器中移除
    remove_job(task_id)
    
    return {"message": "Task deleted successfully"}

@app.post("/api/tasks/{task_id}/toggle")
async def toggle_task(task_id: int):
    """切换任务启用/禁用状态"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT is_active, name, cron_expression FROM tasks WHERE id = ?", (task_id,))
    result = cursor.fetchone()
    
    if not result:
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    current_status, task_name, cron_expression = result
    new_status = not bool(current_status)
    
    cursor.execute("UPDATE tasks SET is_active = ? WHERE id = ?", (new_status, task_id))
    conn.commit()
    conn.close()
    
    # 更新调度器
    remove_job(task_id)
    if new_status:
        add_job(task_id, cron_expression, task_name)
    
    return {"message": f"Task {'enabled' if new_status else 'disabled'} successfully"}

@app.get("/api/logs/")
async def get_logs(task_id: Optional[int] = None, status: Optional[str] = None, limit: int = 50):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    query = "SELECT * FROM task_logs"
    conditions = []
    values = []
    
    if task_id:
        conditions.append("task_id = ?")
        values.append(task_id)
    
    if status:
        conditions.append("status = ?")
        values.append(status)
    
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    
    query += " ORDER BY executed_at DESC LIMIT ?"
    values.append(limit)
    
    cursor.execute(query, values)
    logs = cursor.fetchall()
    conn.close()
    
    return [
        {
            "id": log[0],
            "task_id": log[1],
            "task_name": log[2],
            "executed_at": log[3],
            "status": log[4],
            "response_message": log[5],
            "error_message": log[6]
        }
        for log in logs
    ]

@app.delete("/api/logs/")
async def clear_logs(task_id: Optional[int] = None):
    """清理日志"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    if task_id:
        cursor.execute("DELETE FROM task_logs WHERE task_id = ?", (task_id,))
    else:
        cursor.execute("DELETE FROM task_logs")
    
    deleted_count = cursor.rowcount
    conn.commit()
    conn.close()
    
    return {"message": f"已删除 {deleted_count} 条日志记录"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)