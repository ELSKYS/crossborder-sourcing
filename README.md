# 实地采 — B2B 中国采购 / 实地考察 / 验厂拍摄

面向**海外企业**的中国采购陪跑平台：提交采购与考察需求 → 寻源匹配 → 实地验厂与视频拍摄 → 方案报价 → 打样/跟单。

核心价值：**帮客户节省飞来中国的机票、签证与差旅时间**，在本地完成验厂、拍摄与采购执行。

可一键部署到 [Railway](https://railway.app)。

## 功能

| 角色 | 能力 |
|------|------|
| 企业客户 | 了解服务、提交采购/考察需求、查询进度、查看报价与交付链接 |
| 管理员 | 后台处理需求、更新状态、上传交付链接、提交服务方案报价 |

状态流：`已提交 → 需求沟通中 → 寻源匹配中 → 实地考察中 → 报告整理中 → 已报价 → 已确认 → 采购跟单中 → 样品/货物已发 → 已完成`

## 本地运行

```bash
cd crossborder-sourcing
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows；Linux/macOS 用 cp
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

打开 http://localhost:8000  

- 前台：`/` 提交需求 `/submit` 查询 `/track`  
- 后台：`/admin` 默认账号见 `.env`（`ADMIN_USERNAME` / `ADMIN_PASSWORD`）

本地默认使用 SQLite（`./data.db`）。

## Railway 部署

### 1. 创建项目

1. 登录 [Railway](https://railway.app) → **New Project**
2. **Deploy from GitHub**（推荐把本目录推到仓库），或 **Empty Project** 后用 Railway CLI 部署

### 2. 添加 PostgreSQL

1. 在项目中 **Add Service → Database → PostgreSQL**
2. 在 Web 服务里 **Variables → Add Variable → Reference**，引入 Postgres 的 `DATABASE_URL`

Railway 提供的 `postgres://...` 地址应用会自动转换为 SQLAlchemy 可用的 `postgresql://...`。

### 3. 配置环境变量

在 Web 服务 Variables 中设置：

| 变量 | 说明 |
|------|------|
| `DATABASE_URL` | 引用 Postgres（或粘贴连接串） |
| `ADMIN_USERNAME` | 后台用户名 |
| `ADMIN_PASSWORD` | 后台密码（务必改强密码） |
| `SECRET_KEY` | 长随机字符串，用于登录会话 |
| `SITE_NAME` | 可选，默认「跨境帮」 |
| `SITE_TAGLINE` | 可选 |
| `CONTACT_EMAIL` | 页脚联系邮箱 |
| `CONTACT_WECHAT` | 可选 |
| `CONTACT_WHATSAPP` | 可选 |

### 4. 部署设置

- 本仓库已含 `Dockerfile` 与 `railway.toml`
- 构建使用 Dockerfile；健康检查路径 `/health`
- 部署后在 **Settings → Networking → Generate Domain** 生成公网域名

### 5. CLI 快速部署（可选）

```bash
npm i -g @railway/cli
railway login
cd crossborder-sourcing
railway init
railway add --database postgres
railway variables set ADMIN_USERNAME=admin ADMIN_PASSWORD=你的强密码 SECRET_KEY=随机长串
railway up
railway domain
```

## 技术栈

- **FastAPI** + Jinja2 服务端渲染
- **SQLAlchemy 2** + PostgreSQL / SQLite
- **JWT Cookie** 管理员登录
- **Docker** 适配 Railway

## 目录结构

```
crossborder-sourcing/
├── app/
│   ├── main.py           # 入口
│   ├── models.py         # 需求单 / 报价 / 状态日志
│   ├── routers/
│   │   ├── public.py     # 前台
│   │   └── admin.py      # 后台
│   ├── templates/        # 页面
│   └── static/css/       # 样式
├── Dockerfile
├── railway.toml
├── requirements.txt
└── .env.example
```

## 后续可扩展

- 支付对接（Stripe / 支付宝）
- 客户短信/邮件通知
- 图片上传（商品截图）
- 多管理员与权限
- 物流单号与承运商跟踪

## 安全提示

- 上线前务必修改 `ADMIN_PASSWORD` 与 `SECRET_KEY`
- 不要把 `.env` 提交到 Git
- 生产环境建议仅用 HTTPS 域名（Railway 默认提供）
