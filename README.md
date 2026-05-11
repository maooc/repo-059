# BE-001 多租户轻量 CRM API

一个基于 FastAPI + SQLAlchemy 2.x + SQLite 的多租户轻量级 CRM 后端服务。

## 技术栈

- **Python 3.11**
- **FastAPI** - Web 框架
- **SQLAlchemy 2.x** - ORM
- **SQLite** - 数据库
- **Pydantic** - 请求/响应模型
- **Alembic** - 数据库迁移
- **pytest** - 测试框架

## 快速开始（Docker）

### 构建镜像

```bash
docker build -t crm-api .
```

### 启动容器

```bash
docker run -d -p 18059:8000 --name docker-question-059 crm-api
```

### 访问服务

- API 文档: http://127.0.0.1:18059/docs
- 健康检查: http://127.0.0.1:18059/health
- 根路径: http://127.0.0.1:18059/

### 验证

```bash
# 健康检查
curl http://127.0.0.1:18059/health

# Git baseline 验证
docker exec docker-question-059 git status --short

# 运行测试
docker exec docker-question-059 pytest -q
```

## 核心功能

### 数据模型

1. **Tenant (租户)** - 多租户隔离的基础
2. **User (用户)** - 系统用户，归属于租户
3. **Customer (客户)** - 客户信息，支持状态管理
4. **Contact (联系人)** - 客户下的联系人
5. **Activity (跟进记录)** - 跟进记录，支持电话、邮件、会议、备注四种类型

### 租户隔离

- 使用 `X-Tenant-Id` 请求头进行租户识别
- 所有业务数据都带有 `tenant_id` 字段
- 查询时自动过滤当前租户数据

### API 接口

#### 客户管理

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/customers/ | 创建客户 |
| GET | /api/customers/ | 客户列表（支持搜索、筛选、分页） |
| GET | /api/customers/{id} | 客户详情 |
| PUT | /api/customers/{id} | 更新客户 |
| POST | /api/customers/{id}/archive | 归档客户 |

#### 联系人管理

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/customers/{customer_id}/contacts/ | 创建联系人 |
| GET | /api/customers/{customer_id}/contacts/ | 联系人列表 |
| GET | /api/customers/{customer_id}/contacts/{id} | 联系人详情 |

#### 跟进记录管理

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/activities/ | 创建跟进记录 |
| GET | /api/activities/?customer_id={id} | 跟进记录列表 |
| GET | /api/activities/{id} | 跟进记录详情 |

#### 租户统计

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/stats/ | 获取租户概览统计数据 |

### 统一错误响应

```json
{
  "error": {
    "code": 404,
    "message": "Customer not found"
  }
}
```

## API 使用示例

### 创建客户

```bash
curl -X POST http://127.0.0.1:18059/api/customers/ \
  -H "X-Tenant-Id: 1" \
  -H "X-User-Id: 1" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme Corporation",
    "email": "info@acme.com",
    "phone": "123-456-7890",
    "industry": "Technology"
  }'
```

### 搜索客户

```bash
curl "http://127.0.0.1:18059/api/customers/?keyword=Acme" \
  -H "X-Tenant-Id: 1"
```

### 创建跟进记录

```bash
curl -X POST http://127.0.0.1:18059/api/activities/ \
  -H "X-Tenant-Id: 1" \
  -H "X-User-Id: 1" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "type": "phone",
    "content": "Follow-up phone call"
  }'
```

### 获取租户统计

```bash
curl -H "X-Tenant-Id: 1" http://127.0.0.1:18059/api/stats/
```

## License

MIT