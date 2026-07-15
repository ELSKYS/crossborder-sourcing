# Railway 详细部署步骤

本文说明如何把 **跨境帮**（`crossborder-sourcing`）从 GitHub 部署到 [Railway](https://railway.app)，并完成数据库、环境变量与域名配置。

**仓库地址：** https://github.com/ELSKYS/crossborder-sourcing

---

## 部署前准备

| 项目 | 说明 |
|------|------|
| GitHub 账号 | 仓库已在 `ELSKYS/crossborder-sourcing` |
| Railway 账号 | 用 GitHub 登录最方便：https://railway.app |
| 浏览器 | Chrome / Edge 即可 |
| 费用 | Railway 有试用额度；Postgres + Web 服务会产生少量费用，以官网为准 |

本项目特点：

- 使用仓库根目录的 **Dockerfile** 构建
- 生产环境建议使用 **PostgreSQL**（不要用本地 SQLite）
- 启动时会自动建表，并按环境变量创建管理员账号
- 健康检查路径：`/health`

---

## 方式一：网页控制台部署（推荐）

### 第 1 步：登录 Railway 并连接 GitHub

1. 打开 https://railway.app 并登录。
2. 若是首次使用，在 **Account Settings → Connected Accounts / Integrations** 中连接 **GitHub**。
3. 授权 Railway 访问你的仓库（至少勾选 `crossborder-sourcing`，或允许全部仓库）。

> 若部署时看不到仓库：回到 GitHub → Settings → Applications → Authorized OAuth Apps / GitHub Apps 里找到 Railway，检查仓库权限。

---

### 第 2 步：从 GitHub 创建项目

1. 在 Railway 首页点击 **New Project**。
2. 选择 **Deploy from GitHub repo**（从 GitHub 仓库部署）。
3. 在列表中选择 **`ELSKYS/crossborder-sourcing`**。
4. Railway 会自动创建项目并开始第一次构建。

此时可能出现：

- **构建成功但网站异常**：多半是还没配 `DATABASE_URL` 和管理员变量，继续往下做即可。
- **构建失败**：打开该服务的 **Deployments → 失败那次 → View Logs**，把报错保存下来排查（见文末「常见问题」）。

仓库已包含：

```text
Dockerfile          # 用 Python 3.12 镜像运行 uvicorn
railway.toml        # 指定 Dockerfile 构建 + /health 健康检查
requirements.txt
app/
```

Railway 会检测到 Dockerfile，并按 `railway.toml` 使用它构建。

---

### 第 3 步：添加 PostgreSQL 数据库

1. 在当前 Railway **Project** 画布上，点击 **+ New**（或 **Add Service**）。
2. 选择 **Database** → **PostgreSQL**。
3. 等待数据库变为 **Online / Running**。

你会看到两个服务，例如：

```text
┌─────────────────────────┐     ┌─────────────────────────┐
│  crossborder-sourcing   │     │  Postgres               │
│  （Web 应用）            │     │  （数据库）              │
└─────────────────────────┘     └─────────────────────────┘
```

---

### 第 4 步：把数据库连到 Web 服务（最关键）

1. 点击 **Web 应用服务**（名字一般是 `crossborder-sourcing`，不是 Postgres）。
2. 打开顶部 **Variables**（变量）标签。
3. 点击 **+ New Variable** / **Add Variable**。
4. 优先使用 **Variable Reference（变量引用）**，不要手抄整串密码：
   - 变量名填：`DATABASE_URL`
   - 值选择：引用 Postgres 服务里的 **`DATABASE_URL`**（或 `POSTGRES_URL`，以面板显示为准）
5. 保存。保存后 Railway 通常会 **自动重新部署** 一次。

**手写也可以**（不推荐）：

- 打开 Postgres 服务 → **Variables / Connect**
- 复制连接串，例如：`postgresql://user:pass@host:5432/railway`
- 粘贴到 Web 服务的 `DATABASE_URL`

> 说明：若连接串是 `postgres://...` 开头，应用代码会自动改成 `postgresql://...`，无需你手动改。

---

### 第 5 步：配置业务环境变量

仍在 **Web 服务 → Variables** 中，添加以下变量：

#### 必填

| 变量名 | 示例值 | 说明 |
|--------|--------|------|
| `DATABASE_URL` | （引用 Postgres） | 数据库连接，上一步已配 |
| `ADMIN_USERNAME` | `admin` | 后台登录用户名 |
| `ADMIN_PASSWORD` | `你的强密码!` | 后台密码，**务必改掉默认** |
| `SECRET_KEY` | 随机长字符串 | 登录 Cookie 签名密钥 |

**生成 SECRET_KEY 的方法（任选）：**

在本地 PowerShell：

```powershell
# 生成一串随机密钥
-join ((48..57) + (65..90) + (97..122) | Get-Random -Count 48 | ForEach-Object {[char]$_})
```

或在 https://generate-secret.vercel.app/48 一类工具生成后粘贴。

#### 建议填写（站点展示）

| 变量名 | 示例 | 说明 |
|--------|------|------|
| `SITE_NAME` | `跨境帮` | 网站名称 |
| `SITE_TAGLINE` | `提交需求 · 专业找货 · 透明报价` | 副标题 |
| `CONTACT_EMAIL` | `you@example.com` | 页脚邮箱 |
| `CONTACT_WECHAT` | `your_wechat_id` | 页脚微信 |
| `CONTACT_WHATSAPP` | `+86xxxxxxxxxx` | 页脚 WhatsApp |

全部保存后，确认服务重新部署成功（Deployments 里最新一次为 **Success**）。

---

### 第 6 步：生成公网域名

1. 点击 **Web 服务**（不是 Postgres）。
2. 打开 **Settings**。
3. 找到 **Networking**（网络）区域。
4. 点击 **Generate Domain**（生成域名）。
5. 会得到类似地址：

```text
https://crossborder-sourcing-production-xxxx.up.railway.app
```

复制这个 URL，用浏览器打开。

#### 可选：绑定自己的域名

1. 仍在 **Settings → Networking**。
2. 选择 **Custom Domain**，填入例如 `shop.yourdomain.com`。
3. 按提示去域名 DNS 添加 **CNAME**（指向 Railway 给出的目标）。
4. 等 DNS 生效后，HTTPS 证书一般由 Railway 自动签发。

---

### 第 7 步：上线验收清单

按顺序检查：

| # | 检查项 | 期望结果 |
|---|--------|----------|
| 1 | 打开 `/health` | JSON：`{"status":"ok",...}` |
| 2 | 打开首页 `/` | 能看到「跨境帮」或你设的 `SITE_NAME` |
| 3 | 打开 `/submit`，提交一条测试需求 | 跳到成功页，显示订单号如 `CB-20260716-XXXX` |
| 4 | 打开 `/track`，用订单号 + 手机号查询 | 能看到订单与状态 |
| 5 | 打开 `/admin`，用 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 登录 | 进入需求列表，能看到刚才那条 |
| 6 | 在后台打开该订单，改状态并提交报价 | 客户用 `/track` 能看到报价明细 |

若第 5 步登录失败：

- 确认变量名拼写正确（全大写）。
- **管理员账号只在「库里还没有该用户名」时创建一次。**  
  若你第一次用弱密码启动过，后来只改了 `ADMIN_PASSWORD` 环境变量，数据库里密码**不会自动更新**。处理办法见文末「重置管理员密码」。

---

### 第 8 步：日常使用与更新代码

#### 更新网站（推送代码后自动部署）

1. 本地改代码并推送到 GitHub：

```powershell
cd C:\Users\Administrator\.grok\bin\crossborder-sourcing
git add .
git commit -m "描述你的修改"
git push origin master
```

2. Railway 已连接该仓库时，会 **自动重新构建并部署**。
3. 在 **Deployments** 查看进度与日志。

#### 修改环境变量

- Web 服务 → **Variables** → 改值 → 保存 → 自动 redeploy。

#### 查看日志

- Web 服务 → **Deployments** → 选中某次部署 → **View Logs**  
  或打开 **Observability / Logs**（界面名称可能随版本变化）。

---

## 方式二：Railway CLI 部署（可选）

适合习惯命令行、或暂时不想用网页连接仓库的场景。

### 1. 安装 CLI

```powershell
npm install -g @railway/cli
# 若没有 Node，也可从 https://docs.railway.app/guides/cli 安装
```

### 2. 登录并初始化

```powershell
cd C:\Users\Administrator\.grok\bin\crossborder-sourcing
railway login
railway init
# 按提示创建或链接已有项目
```

### 3. 添加 Postgres 并配置变量

```powershell
railway add --database postgres

# 业务变量（请改成自己的强密码）
railway variables set ADMIN_USERNAME=admin
railway variables set ADMIN_PASSWORD=你的强密码
railway variables set SECRET_KEY=请换成随机长串
railway variables set SITE_NAME=跨境帮
railway variables set CONTACT_EMAIL=you@example.com
```

`DATABASE_URL` 在网页里用 **Variable Reference** 引用 Postgres 最稳妥；CLI 版本差异较大时，建议回网页点选引用。

### 4. 部署并生成域名

```powershell
railway up
railway domain
```

浏览器打开打印出的域名即可。

---

## 架构说明（部署后长什么样）

```text
用户浏览器
    │
    ▼
https://xxx.up.railway.app     ← Railway 公网域名 / 自定义域名
    │
    ▼
Web 服务 (Docker)
  - uvicorn app.main:app
  - 端口由 Railway 注入 PORT
    │
    ▼  DATABASE_URL
PostgreSQL 服务
  - demand_orders  需求单
  - quotes         报价
  - status_logs    状态日志
  - admin_users    管理员
```

**首次启动时应用会：**

1. `create_all` 自动创建表（无需手动跑迁移）
2. 若没有 `ADMIN_USERNAME` 对应用户，则用 `ADMIN_PASSWORD` 创建管理员

---

## 安全检查清单（上线必做）

- [ ] `ADMIN_PASSWORD` 使用强密码，不要用 `admin123`
- [ ] `SECRET_KEY` 使用足够长的随机串，不要用示例值
- [ ] 不要把本地 `.env` 提交到 Git（仓库 `.gitignore` 已忽略）
- [ ] 后台地址 `/admin` 不要公开宣传；仅内部使用
- [ ] 定期在 Railway 查看用量与账单
- [ ] 重要数据可在 Postgres 面板导出备份

---

## 常见问题

### 1. 构建失败：找不到模块 / pip 错误

- 确认仓库根目录有 `requirements.txt` 和 `Dockerfile`
- 确认 Root Directory 没有被设成错误子目录（应为空或仓库根）

### 2. 部署成功但打开 502 / Application failed

- 看日志是否连不上数据库
- 确认 Web 服务 Variables 里有有效的 `DATABASE_URL`
- 确认健康检查：浏览器访问 `https://你的域名/health`

### 3. 后台登录不了

可能原因：

1. 用户名/密码与 Variables 不一致  
2. **密码环境变量改过，但库里仍是旧密码**（账号只创建一次）

**重置办法（推荐）：**

1. 打开 Postgres 服务，用 Railway 提供的查询/控制台执行：

```sql
DELETE FROM admin_users;
```

2. 确认 Web 服务 Variables 里 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 正确。  
3. **Redeploy** Web 服务。  
4. 启动时会重新创建管理员。

### 4. 中文乱码

- 变量值用 UTF-8；在 Railway 面板直接粘贴中文一般没问题。  
- 若异常，可先用英文 `SITE_NAME` 验证，再改回中文。

### 5. 推送代码后没有自动部署

- Web 服务 → **Settings → Source** 确认连的是 `ELSKYS/crossborder-sourcing` 且分支为 `master`  
- 检查 GitHub 的 Railway 应用是否仍有仓库权限  
- 可手动点 **Redeploy**

### 6. 想暂停省钱

- 在 Project 里可以移除服务或按 Railway 套餐规则暂停/删除项目  
- **删除 Postgres 会丢掉所有订单数据**，请先备份

---

## 部署完成后你会得到什么

| 地址 | 用途 |
|------|------|
| `https://你的域名/` | 首页 |
| `https://你的域名/submit` | 客户提交需求 |
| `https://你的域名/track` | 客户查进度/报价 |
| `https://你的域名/admin` | 你的管理后台 |
| `https://你的域名/health` | 运维健康检查 |

---

## 快速对照：最少必配 4 项

```text
DATABASE_URL     → 引用 Postgres
ADMIN_USERNAME   → 例如 admin
ADMIN_PASSWORD   → 强密码
SECRET_KEY       → 随机长串
```

然后：**Generate Domain** → 打开网站 → 提交测试单 → 后台登录处理。

如部署过程中某一步截图/报错看不懂，把 **Deployments 日志** 或报错原文发出来即可继续排查。
