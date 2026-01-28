const { createApp } = Vue;

createApp({
    data() {
        return {
            // 认证状态
            authStatus: {
                authenticated: false
            },
            
            // 登录相关
            showLogin: false,
            loginForm: {
                phone: '',
                code: '',
                password: ''
            },
            loginStep: {
                needsCode: false,
                needsPassword: false
            },
            
            // 系统状态
            systemStatus: {
                scheduler_running: false,
                active_jobs: 0,
                jobs: []
            },
            
            // 界面状态
            activeTab: 'tasks',
            showAddTask: false,
            editingTask: null,
            
            // 数据
            tasks: [],
            logs: [],
            
            // 表单数据
            taskForm: {
                name: '',
                target_id: '',
                message_content: '',
                cron_expression: '',
                is_active: true
            },
            
            // 日志过滤
            logFilter: {
                task_id: '',
                status: ''
            },
            
            // 消息提示
            message: {
                text: '',
                type: ''
            },
            
            // 自动刷新
            autoRefresh: {
                enabled: true,
                interval: 30000, // 30秒
                timerId: null,
                lastLogCount: 0
            }
        };
    },
    
    mounted() {
        this.init();
        this.startAutoRefresh();
    },
    
    beforeUnmount() {
        this.stopAutoRefresh();
    },
    
    methods: {
        async init() {
            await this.checkAuthStatus();
            await this.loadTasks();
            await this.loadLogs();
            await this.refreshStatus();
        },
        
        // API请求基础方法
        async apiRequest(url, options = {}) {
            try {
                const response = await axios({
                    url: `/api${url}`,
                    timeout: 10000,
                    ...options
                });
                return response.data;
            } catch (error) {
                console.error('API请求失败:', error);
                if (error.response) {
                    throw new Error(error.response.data.detail || '请求失败');
                } else if (error.request) {
                    throw new Error('网络连接失败');
                } else {
                    throw new Error('请求配置错误');
                }
            }
        },
        
        // 加载任务列表
        async loadTasks() {
            try {
                this.tasks = await this.apiRequest('/tasks/');
            } catch (error) {
                this.showMessage('加载任务失败: ' + error.message, 'error');
            }
        },
        
        // 加载执行日志
        async loadLogs() {
            try {
                const params = new URLSearchParams();
                if (this.logFilter.task_id) {
                    params.append('task_id', this.logFilter.task_id);
                }
                if (this.logFilter.status) {
                    params.append('status', this.logFilter.status);
                }
                params.append('limit', '50');
                
                const url = `/logs/?${params.toString()}`;
                this.logs = await this.apiRequest(url);
            } catch (error) {
                this.showMessage('加载日志失败: ' + error.message, 'error');
            }
        },
        
        // 检查认证状态
        async checkAuthStatus() {
            try {
                const status = await this.apiRequest('/auth/status');
                this.authStatus = status;
            } catch (error) {
                this.authStatus.authenticated = false;
                console.error('检查认证状态失败:', error);
            }
        },
        
        // 发送验证码
        async sendCode() {
            try {
                const response = await this.apiRequest('/auth/login', {
                    method: 'POST',
                    data: { phone: this.loginForm.phone }
                });
                
                if (response.needs_code) {
                    this.loginStep.needsCode = true;
                    this.showMessage('验证码已发送', 'success');
                } else if (response.success) {
                    this.authStatus.authenticated = true;
                    this.closeLoginModal();
                    this.showMessage('登录成功', 'success');
                } else {
                    this.showMessage(response.message, 'error');
                }
            } catch (error) {
                this.showMessage('发送验证码失败: ' + error.message, 'error');
            }
        },
        
        // 验证验证码
        async verifyCode() {
            try {
                const response = await this.apiRequest('/auth/login', {
                    method: 'POST',
                    data: { 
                        code: this.loginForm.code,
                        phone: this.loginForm.phone
                    }
                });
                
                if (response.needs_password) {
                    this.loginStep.needsPassword = true;
                    this.showMessage('需要两步验证密码', 'info');
                } else if (response.success) {
                    this.authStatus.authenticated = true;
                    this.closeLoginModal();
                    this.showMessage('登录成功', 'success');
                } else {
                    this.showMessage(response.message, 'error');
                }
            } catch (error) {
                this.showMessage('验证失败: ' + error.message, 'error');
            }
        },
        
        // 验证两步验证密码
        async verifyPassword() {
            try {
                const response = await this.apiRequest('/auth/login', {
                    method: 'POST',
                    data: { 
                        code: this.loginForm.code,
                        password: this.loginForm.password,
                        phone: this.loginForm.phone
                    }
                });
                
                if (response.success) {
                    this.authStatus.authenticated = true;
                    this.closeLoginModal();
                    this.showMessage('登录成功', 'success');
                } else {
                    this.showMessage(response.message, 'error');
                }
            } catch (error) {
                this.showMessage('登录失败: ' + error.message, 'error');
            }
        },
        
        // 关闭登录模态框
        closeLoginModal() {
            this.showLogin = false;
            this.loginForm = { phone: '', code: '', password: '' };
            this.loginStep = { needsCode: false, needsPassword: false };
        },
        
        // 刷新系统状态
        async refreshStatus() {
            try {
                this.systemStatus = await this.apiRequest('/status');
            } catch (error) {
                this.showMessage('获取系统状态失败: ' + error.message, 'error');
            }
        },
        
        // 保存任务（创建或更新）
        async saveTask() {
            try {
                if (this.editingTask) {
                    // 更新任务
                    await this.apiRequest(`/tasks/${this.editingTask.id}`, {
                        method: 'PUT',
                        data: this.taskForm
                    });
                    this.showMessage('任务更新成功', 'success');
                } else {
                    // 创建任务
                    await this.apiRequest('/tasks/', {
                        method: 'POST',
                        data: this.taskForm
                    });
                    this.showMessage('任务创建成功', 'success');
                }
                
                this.closeModal();
                await this.loadTasks();
                await this.refreshStatus();
                
            } catch (error) {
                this.showMessage('保存任务失败: ' + error.message, 'error');
            }
        },
        
        // 编辑任务
        editTask(task) {
            this.editingTask = task;
            this.taskForm = {
                name: task.name,
                target_id: task.target_id,
                message_content: task.message_content,
                cron_expression: task.cron_expression,
                is_active: task.is_active
            };
            this.showAddTask = false;
        },
        
        // 删除任务
        async deleteTask(taskId) {
            if (!confirm('确定要删除这个任务吗？')) {
                return;
            }
            
            try {
                await this.apiRequest(`/tasks/${taskId}`, {
                    method: 'DELETE'
                });
                this.showMessage('任务删除成功', 'success');
                await this.loadTasks();
                await this.refreshStatus();
            } catch (error) {
                this.showMessage('删除任务失败: ' + error.message, 'error');
            }
        },
        
        // 切换任务启用状态
        async toggleTask(taskId) {
            try {
                await this.apiRequest(`/tasks/${taskId}/toggle`, {
                    method: 'POST'
                });
                this.showMessage('任务状态更新成功', 'success');
                await this.loadTasks();
                await this.refreshStatus();
            } catch (error) {
                this.showMessage('更新任务状态失败: ' + error.message, 'error');
            }
        },
        
        // 立即执行任务
        async executeTask(taskId) {
            try {
                await this.apiRequest(`/tasks/${taskId}/execute`, {
                    method: 'POST'
                });
                this.showMessage('任务执行成功', 'success');
                
                // 延迟刷新日志，等待执行完成
                setTimeout(() => {
                    this.loadLogs();
                }, 2000);
                
            } catch (error) {
                this.showMessage('执行任务失败: ' + error.message, 'error');
            }
        },
        
        // 清理日志
        async clearLogs() {
            if (!confirm('确定要清理日志吗？')) {
                return;
            }
            
            try {
                const params = new URLSearchParams();
                if (this.logFilter.task_id) {
                    params.append('task_id', this.logFilter.task_id);
                }
                
                const url = `/logs/?${params.toString()}`;
                await this.apiRequest(url, {
                    method: 'DELETE'
                });
                
                this.showMessage('日志清理成功', 'success');
                await this.loadLogs();
            } catch (error) {
                this.showMessage('清理日志失败: ' + error.message, 'error');
            }
        },
        
        // 关闭模态框
        closeModal() {
            this.showAddTask = false;
            this.editingTask = null;
            this.taskForm = {
                name: '',
                target_id: '',
                message_content: '',
                cron_expression: '',
                is_active: true
            };
        },
        
        // 显示消息提示
        showMessage(text, type = 'info') {
            this.message = { text, type };
            setTimeout(() => {
                this.message = { text: '', type: '' };
            }, 5000);
        },
        
        // 格式化日期
        formatDate(dateString) {
            if (!dateString) return '';
            
            // 如果日期字符串没有时区信息，假设它是UTC时间
            let date;
            if (dateString.includes('T') && !dateString.includes('+') && !dateString.includes('Z')) {
                // 格式如 "2026-01-28 10:11:03" 或 "2026-01-28T10:11:03"
                date = new Date(dateString + 'Z'); // 添加Z表示UTC时间
            } else {
                date = new Date(dateString);
            }
            
            // 转换为北京时间显示
            return date.toLocaleString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit',
                timeZone: 'Asia/Shanghai'
            });
        },
        
        // 格式化Telegram消息内容
        formatTelegramMessage(text) {
            if (!text) return '';
            
            // 转义HTML特殊字符
            let formatted = text
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#39;');
            
            // 识别并转换URL链接
            const urlRegex = /(https?:\/\/[^\s\)]+)/g;
            formatted = formatted.replace(urlRegex, (url) => {
                // 移除末尾的标点符号
                let cleanUrl = url.replace(/[.,;:!?]+$/, '');
                let punctuation = url.substring(cleanUrl.length);
                
                // 提取域名用于显示
                let displayText = cleanUrl;
                try {
                    const urlObj = new URL(cleanUrl);
                    displayText = urlObj.hostname + urlObj.pathname;
                    if (displayText.length > 50) {
                        displayText = displayText.substring(0, 47) + '...';
                    }
                } catch (e) {
                    // 如果URL解析失败，使用原始URL
                    if (displayText.length > 50) {
                        displayText = displayText.substring(0, 47) + '...';
                    }
                }
                
                return `<a href="${cleanUrl}" class="telegram-link" target="_blank" rel="noopener noreferrer">${displayText}</a>${punctuation}`;
            });
            
            // 识别并转换Telegram用户名和频道
            const mentionRegex = /@([a-zA-Z0-9_]+)/g;
            formatted = formatted.replace(mentionRegex, (match, username) => {
                return `<a href="https://t.me/${username}" class="telegram-mention" target="_blank" rel="noopener noreferrer">${match}</a>`;
            });
            
            // 处理Markdown格式
            // 加粗文本 **text** 或 __text__
            formatted = formatted.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
            formatted = formatted.replace(/__([^_]+)__/g, '<strong>$1</strong>');
            
            // 斜体文本 *text* 或 _text_ (简化版本，避免与链接冲突)
            formatted = formatted.replace(/\*([^*\s][^*]*?)\*/g, '<em>$1</em>');
            formatted = formatted.replace(/\b_([^_\s][^_]*?)_\b/g, '<em>$1</em>');
            
            // 删除线文本 ~~text~~
            formatted = formatted.replace(/~~([^~]+)~~/g, '<del>$1</del>');
            
            // 识别并转换表情符号（保持原样，浏览器会自动渲染）
            // 这里可以添加更多的表情符号处理逻辑
            
            // 识别代码块 `code`
            const inlineCodeRegex = /`([^`]+)`/g;
            formatted = formatted.replace(inlineCodeRegex, '<span class="telegram-code">$1</span>');
            
            // 识别多行代码块 ```code```
            const codeBlockRegex = /```([\s\S]*?)```/g;
            formatted = formatted.replace(codeBlockRegex, '<div class="telegram-code-block">$1</div>');
            
            // 处理换行
            formatted = formatted.replace(/\n/g, '<br>');
            
            return formatted;
        },
        
        // 生成用户头像字母
        getAvatarLetter(taskName) {
            if (!taskName) return 'T';
            // 获取任务名称的第一个字符
            const firstChar = taskName.charAt(0).toUpperCase();
            // 如果是中文，返回中文字符；如果是英文，返回英文字符
            return firstChar || 'T';
        },
        
        // 获取简短时间格式
        getShortTime(dateString) {
            if (!dateString) return '';
            
            // 如果日期字符串没有时区信息，假设它是UTC时间
            let date;
            if (dateString.includes('T') && !dateString.includes('+') && !dateString.includes('Z')) {
                // 格式如 "2026-01-28 10:11:03" 或 "2026-01-28T10:11:03"
                date = new Date(dateString + 'Z'); // 添加Z表示UTC时间
            } else {
                date = new Date(dateString);
            }
            
            // 转换为北京时间显示
            return date.toLocaleTimeString('zh-CN', {
                hour: '2-digit',
                minute: '2-digit',
                timeZone: 'Asia/Shanghai'
            });
        },
        
        // 自动刷新相关方法
        startAutoRefresh() {
            if (!this.autoRefresh.enabled) return;
            
            this.autoRefresh.timerId = setInterval(async () => {
                // 只在日志页面时自动刷新
                if (this.activeTab === 'logs') {
                    await this.loadLogs();
                    await this.refreshStatus();
                }
            }, this.autoRefresh.interval);
        },
        
        stopAutoRefresh() {
            if (this.autoRefresh.timerId) {
                clearInterval(this.autoRefresh.timerId);
                this.autoRefresh.timerId = null;
            }
        },
        
        toggleAutoRefresh() {
            this.autoRefresh.enabled = !this.autoRefresh.enabled;
            
            if (this.autoRefresh.enabled) {
                this.startAutoRefresh();
                this.showMessage('自动刷新已启用', 'success');
            } else {
                this.stopAutoRefresh();
                this.showMessage('自动刷新已禁用', 'info');
            }
        },
        
        setRefreshInterval(seconds) {
            this.autoRefresh.interval = seconds * 1000;
            
            // 重启定时器以应用新的间隔
            if (this.autoRefresh.enabled) {
                this.stopAutoRefresh();
                this.startAutoRefresh();
            }
            
            this.showMessage(`刷新间隔已设置为 ${seconds} 秒`, 'success');
        }
    }
}).mount('#app');