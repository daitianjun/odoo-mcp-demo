# Odoo MCP 权限策略设计

## 1. 背景

Odoo MCP 服务部署到服务器后，会成为多个员工、多个部门、多个自动化任务共同访问 Odoo 的入口。

当前本地测试骨架使用的是单个 MCP 密钥和一个固定 Odoo 账号：

```text
MCP_SECRET_KEY -> 固定 Odoo 账号/密码 -> 所有 MCP 工具
```

这种方式适合验证连通性，但不适合生产环境。主要问题是：

- 所有人共用同一个 Odoo 身份。
- 写入、更新、创建等操作无法追溯到具体员工。
- 一个密钥泄露后，可能暴露过多工具和数据。
- Odoo 的用户组、访问权限、记录规则无法反映真实操作者。

生产环境应把 MCP 入口身份、员工身份、部门角色、Odoo 账号权限拆开设计。

## 2. 核心结论

不建议让一个员工同时配置两个 `odoo-mcp`，例如一个部门 key 加一个员工 key。这样使用体验差，也容易配错。

推荐策略是：

```text
员工个人 MCP 客户端：只配置员工 key，一个员工一个 key
部门公共 Agent / 群机器人 / 自动化任务：使用部门 key，只读
写入和更新操作：必须能追溯到真实员工身份
```

也就是说：

```text
员工 key 可以继承部门只读权限
部门 key 不能执行写入操作
公共场景使用部门 key
个人场景使用员工 key
```

## 3. 推荐模型

推荐采用“员工 key 为主，部门 key 为辅”的混合模型。

### 3.1 员工个人使用

员工自己的 Codex、Claude、ChatGPT 或其他 MCP 客户端里，只配置一个员工 key：

```text
zhangsan_mcp_key -> zhangsan@company.com
```

服务端根据这个 key 判断：

```text
这个人是谁
属于哪个部门
有哪些角色
能调用哪些 MCP 工具
调用 Odoo 时使用哪个 Odoo API Key
```

示例配置：

```json
{
  "subject_type": "employee",
  "subject_id": "zhangsan@company.com",
  "department": "sales",
  "roles": ["sales_read", "sales_write_limited"],
  "odoo_username": "zhangsan@company.com",
  "allowed_tools": [
    "search_customers",
    "get_customer_detail",
    "list_sale_orders",
    "create_lead",
    "update_customer_note"
  ],
  "active": true
}
```

员工 key 可以拥有部门只读权限，也可以拥有个人写入权限。员工不需要再额外配置部门 key。

### 3.2 部门公共场景

部门 key 不面向普通员工个人客户端，而是面向公共查询场景。

适合使用部门 key 的场景：

- 飞书、企微、钉钉里的部门查询机器人。
- 部门公共 BI 查询 Agent。
- 自动日报、周报、月报任务。
- 只读看板。
- 低风险批量查询服务。
- 只读数据同步任务。

示例：

```text
sales_read_key -> 销售群查询机器人 -> sales_readonly Odoo 服务账号
finance_read_key -> 财务报表自动化 -> finance_readonly Odoo 服务账号
```

部门 key 的限制：

- 只能调用只读工具。
- 只能绑定最小权限的 Odoo 服务账号。
- 不能创建、更新、删除、确认、过账任何 Odoo 数据。

## 4. 身份类型

## 4.1 员工 Key

员工 key 代表一个真实员工，是个人 MCP 客户端的默认选择。

适合用于：

- 查询客户。
- 查看客户详情。
- 查看销售订单。
- 创建线索。
- 更新客户备注。
- 创建报价草稿。
- 更新商机阶段。
- 创建售后工单。

员工 key 应绑定员工自己的 Odoo API Key。这样 Odoo 里的 `create_uid` 和 `write_uid` 才能对应到真实员工。

推荐规则：

- 一个员工一个 MCP key。
- 员工离职或转岗时可以吊销或调整 key。
- 员工 key 可以继承部门只读权限。
- 员工 key 的写入权限必须按角色单独授权。

## 4.2 部门 Key

部门 key 代表一个部门级公共身份，不代表某个具体员工。

适合用于：

- 部门群机器人。
- 公共查询 Agent。
- 自动化报表。
- 只读看板。
- 定时数据汇总。

不适合用于：

- 员工个人 MCP 客户端。
- 创建或修改 Odoo 记录。
- 任何需要追溯具体员工的操作。

部门 key 应绑定专门的 Odoo 只读服务账号，例如：

```text
mcp_sales_readonly@company.com
mcp_customer_service_readonly@company.com
mcp_finance_readonly@company.com
```

不要把部门 key 绑定到 Odoo 管理员账号。

## 5. 权限分层

建议同时使用三层权限。

## 5.1 Odoo 数据权限层

Odoo 是业务数据权限的主边界。

使用 Odoo 原生能力：

- 用户。
- 用户组。
- 访问控制列表。
- 记录规则。
- API Key。

示例：

- 销售员工可以查看客户和销售订单。
- 客服员工可以查看客户，但不能查看财务记录。
- 财务员工可以查看发票，但不能修改产品价格。
- 部门只读服务账号只能读取该部门工作所需的数据模型。

重要原则：

```text
生产环境不要把 MCP 访问绑定到 Odoo 管理员账号。
```

## 5.2 MCP 工具权限层

MCP 负责控制某个 key 可以调用哪些工具。

员工 key 示例：

```json
{
  "subject_id": "zhangsan@company.com",
  "subject_type": "employee",
  "department": "sales",
  "roles": ["sales_read", "sales_write_limited"],
  "allowed_tools": [
    "search_customers",
    "get_customer_detail",
    "list_sale_orders",
    "create_lead",
    "update_customer_note",
    "create_quote_draft"
  ]
}
```

部门 key 示例：

```json
{
  "subject_id": "sales_readonly_bot",
  "subject_type": "department_agent",
  "department": "sales",
  "roles": ["sales_read"],
  "allowed_tools": [
    "search_customers",
    "get_customer_detail",
    "list_sale_orders"
  ]
}
```

MCP 工具权限的价值：

- 防止新增工具后被所有 key 默认调用。
- 阻止只读身份调用高风险工具。
- 在请求进入 Odoo 前增加一层工具级安全边界。

## 5.3 应用场景权限层

除了员工和部门，还要区分使用场景。

推荐增加 `client_type` 或 `usage_type` 字段：

```text
personal_client
department_bot
scheduled_job
admin_tool
```

示例：

```json
{
  "subject_id": "sales_readonly_bot",
  "subject_type": "department_agent",
  "client_type": "department_bot",
  "department": "sales",
  "allowed_tools": ["search_customers", "list_sale_orders"]
}
```

这样可以避免把部门公共 key 当成员工个人 key 使用。

## 6. 工具风险分级

## 6.1 低风险：只读工具

示例：

```text
search_customers
get_customer_detail
list_sale_orders
list_products
get_inventory_summary
```

允许使用者：

- 员工 key。
- 部门公共 key。
- 自动化只读任务 key。

规则：

- 不允许调用 Odoo 写方法。
- 不允许执行 create、write、unlink、confirm、validate、post、cancel 等操作。
- 只返回当前业务流程需要的字段，避免一次返回过多敏感数据。

## 6.2 中风险：草稿型写入工具

示例：

```text
create_lead
update_customer_note
create_quote_draft
create_after_sales_ticket
```

允许使用者：

- 员工 key。

规则：

- 必须绑定真实员工的 Odoo 账号。
- 尽量创建草稿或可撤销记录。
- 必须记录 MCP 审计日志。

## 6.3 高风险：业务确认型工具

示例：

```text
confirm_sale_order
create_invoice
post_invoice
update_price
update_payment_term
delete_record
```

允许使用者：

- 指定员工 key。
- 必要时增加主管审批或二次确认。

规则：

- 必须显式加入工具白名单。
- 必须提供操作原因或业务单据引用。
- 尽量采用确认流，不要让模型直接静默执行。
- 必须记录审计日志。
- 尽量避免直接删除，优先使用归档、取消或草稿回退。

## 7. Key 和凭证存储

不要保存明文 MCP key。

员工 key 推荐存储结构：

```json
{
  "id": "key_employee_001",
  "subject_type": "employee",
  "subject_id": "zhangsan@company.com",
  "department": "sales",
  "client_type": "personal_client",
  "mcp_key_hash": "hash-of-mcp-secret",
  "odoo_base_url": "https://otest.maono.com",
  "odoo_db": "maono",
  "odoo_username": "zhangsan@company.com",
  "odoo_api_key_encrypted": "encrypted-api-key",
  "roles": ["sales_read", "sales_write_limited"],
  "allowed_tools": [
    "search_customers",
    "get_customer_detail",
    "list_sale_orders",
    "create_lead"
  ],
  "active": true,
  "created_at": "2026-07-22T00:00:00Z",
  "expires_at": null
}
```

部门 key 推荐存储结构：

```json
{
  "id": "key_department_001",
  "subject_type": "department_agent",
  "subject_id": "sales_readonly_bot",
  "department": "sales",
  "client_type": "department_bot",
  "mcp_key_hash": "hash-of-mcp-secret",
  "odoo_base_url": "https://otest.maono.com",
  "odoo_db": "maono",
  "odoo_username": "mcp_sales_readonly@company.com",
  "odoo_api_key_encrypted": "encrypted-api-key",
  "roles": ["sales_read"],
  "allowed_tools": [
    "search_customers",
    "get_customer_detail",
    "list_sale_orders"
  ],
  "active": true,
  "created_at": "2026-07-22T00:00:00Z",
  "expires_at": null
}
```

推荐规则：

- MCP key 只保存 hash。
- Odoo API Key 加密保存。
- 支持 key 过期时间。
- 支持 key 吊销。
- 支持 key 轮换。
- 明文 MCP key 只在创建时展示一次。
- 员工 key 和部门 key 使用不同命名规则，降低误用概率。

## 8. 请求流程

推荐请求流程：

```text
1. MCP 客户端请求时带上 secret-key header。
2. MCP 服务端对收到的 key 做 hash。
3. MCP 服务端查找匹配的有效身份 Principal。
4. MCP 服务端识别 subject_type、department、roles、client_type。
5. MCP 服务端检查该身份是否允许调用当前工具。
6. MCP 服务端根据映射的 Odoo 账号/API Key 创建 Odoo client。
7. MCP 工具通过 Odoo JSON-RPC 调用 Odoo。
8. Odoo 根据 ACL 和记录规则判断数据权限。
9. MCP 服务端对敏感操作记录审计日志。
10. MCP 服务端返回结果。
```

## 9. 审计日志

写入和高风险操作必须记录审计日志。只读操作可以按需记录摘要日志。

推荐字段：

```json
{
  "request_id": "req_20260722_001",
  "timestamp": "2026-07-22T10:30:00Z",
  "subject_type": "employee",
  "subject_id": "zhangsan@company.com",
  "department": "sales",
  "client_type": "personal_client",
  "odoo_username": "zhangsan@company.com",
  "tool_name": "create_quote_draft",
  "arguments_summary": {
    "partner_id": 10288,
    "amount_total": 5000
  },
  "result_summary": {
    "model": "sale.order",
    "record_id": 12345
  },
  "status": "success",
  "client_ip": "10.0.0.25"
}
```

不要记录敏感值：

- 密码。
- API Key。
- Token。
- 完整客户隐私数据，除非业务必须。
- 大段请求体或响应体。

## 10. 推荐生产策略

第一版生产环境建议采用以下规则：

- 员工个人 MCP 客户端只使用员工 key。
- 员工 key 可以继承部门只读权限。
- 部门 key 只用于公共 Agent、群机器人、自动化任务。
- 部门 key 只能调用只读工具。
- 写入工具必须使用员工 key。
- 高风险工具必须单独加入白名单，并要求操作原因。
- Odoo 服务账号必须最小权限。
- 员工访问 Odoo 时优先使用 API Key，不使用密码。
- MCP key 必须 hash 存储。
- Odoo API Key 必须加密存储。
- 所有写入操作必须可审计。

## 11. 权限矩阵示例

| 工具 | 风险等级 | 员工销售 Key | 销售群机器人 Key | 客服群机器人 Key | 财务员工 Key |
| --- | --- | --- | --- | --- | --- |
| `search_customers` | 低 | 是 | 是 | 是 | 是 |
| `get_customer_detail` | 低 | 是 | 是 | 是 | 受限 |
| `list_sale_orders` | 低 | 是 | 是 | 否 | 是 |
| `create_lead` | 中 | 是 | 否 | 否 | 否 |
| `update_customer_note` | 中 | 是 | 否 | 否 | 否 |
| `create_quote_draft` | 中 | 是 | 否 | 否 | 否 |
| `create_invoice` | 高 | 否 | 否 | 否 | 是 |
| `post_invoice` | 高 | 否 | 否 | 否 | 受限 |
| `delete_record` | 高 | 否 | 否 | 否 | 否 |

## 12. 实现路线图

建议按以下顺序落地：

1. 把单个 `MCP_SECRET_KEY` 改成多 key 的认证存储。
2. 增加 `Principal` 对象，表示当前请求对应的身份。
3. 在 `Principal` 里加入 `subject_type`、`department`、`roles`、`client_type`。
4. 每次请求按身份创建 Odoo client，不再使用全局固定 Odoo client。
5. 增加工具级白名单校验。
6. 让员工 key 支持继承部门只读角色。
7. 建立部门公共只读 Odoo 服务账号。
8. 建立员工 Odoo API Key 映射。
9. 增加写入操作审计日志。
10. 增加 key 轮换、吊销和过期机制。
11. 给高风险工具增加确认或审批策略。

## 13. 具体实现方案

这一节说明如何基于当前 `FastMCP + FastAPI + Odoo JSON-RPC` 骨架落地权限策略。

## 13.1 目标代码结构

建议把权限相关代码拆成以下模块：

```text
src/odoo_mcp/
  auth.py              # 读取 secret-key，认证当前身份
  auth_store.py        # 查询 key 映射、校验 hash、解密 Odoo API Key
  principal.py         # 当前请求身份对象
  permissions.py       # 工具白名单和风险等级校验
  context.py           # 保存当前请求 Principal
  audit.py             # 审计日志
  odoo_client.py       # Odoo JSON-RPC client
  server.py            # MCP tools
  main.py              # FastAPI app 和 MCP mount
```

当前版本可以先用 JSON 文件做 `auth_store`，后续生产环境再换成数据库。

## 13.2 Principal 对象

`Principal` 表示当前 MCP 请求对应的身份。

建议字段：

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    key_id: str
    subject_type: str
    subject_id: str
    department: str | None
    client_type: str
    roles: list[str]
    allowed_tools: list[str]
    odoo_base_url: str
    odoo_db: str
    odoo_username: str
    odoo_api_key: str
```

示例：

```text
subject_type = employee
subject_id = zhangsan@company.com
department = sales
client_type = personal_client
roles = sales_read, sales_write_limited
```

工具函数不应该再直接读 `.env` 里的固定 Odoo 用户名和密码，而应该从 `Principal` 里获取当前身份对应的 Odoo 凭证。

## 13.3 Auth Store

第一阶段可以用一个本地 JSON 文件保存 key 映射。

示例文件：

```text
config/principals.json
```

示例内容：

```json
[
  {
    "key_id": "emp_zhangsan",
    "subject_type": "employee",
    "subject_id": "zhangsan@company.com",
    "department": "sales",
    "client_type": "personal_client",
    "mcp_key_hash": "sha256-or-argon2-hash",
    "odoo_base_url": "https://otest.maono.com",
    "odoo_db": "maono",
    "odoo_username": "zhangsan@company.com",
    "odoo_api_key_encrypted": "encrypted-api-key",
    "roles": ["sales_read", "sales_write_limited"],
    "allowed_tools": [
      "search_customers",
      "get_customer_detail",
      "list_sale_orders",
      "create_lead"
    ],
    "active": true
  },
  {
    "key_id": "bot_sales_readonly",
    "subject_type": "department_agent",
    "subject_id": "sales_readonly_bot",
    "department": "sales",
    "client_type": "department_bot",
    "mcp_key_hash": "sha256-or-argon2-hash",
    "odoo_base_url": "https://otest.maono.com",
    "odoo_db": "maono",
    "odoo_username": "mcp_sales_readonly@company.com",
    "odoo_api_key_encrypted": "encrypted-api-key",
    "roles": ["sales_read"],
    "allowed_tools": [
      "search_customers",
      "get_customer_detail",
      "list_sale_orders"
    ],
    "active": true
  }
]
```

后续生产环境建议替换成数据库表：

```text
mcp_principals
mcp_roles
mcp_audit_logs
```

## 13.4 secret-key 认证流程

当前代码是把请求头里的 `secret-key` 和 `.env` 里的 `MCP_SECRET_KEY` 比较。

生产版应改成：

```text
1. 从 header 读取 secret-key。
2. 对 secret-key 做 hash。
3. 到 auth_store 里查找匹配且 active=true 的 Principal。
4. 解密该 Principal 的 Odoo API Key。
5. 把 Principal 放入当前请求上下文。
6. 找不到则返回 401。
```

伪代码：

```python
async def secret_key_auth_middleware(request, call_next):
    if is_mcp_path(request.url.path):
        raw_key = request.headers.get("secret-key")
        principal = auth_store.authenticate(raw_key)
        if principal is None:
            return JSONResponse({"error": "unauthorized"}, status_code=401)

        principal_context.set(principal)

    return await call_next(request)
```

## 13.5 请求上下文

因为 MCP tool 函数本身通常不会直接拿到 FastAPI 的 `Request`，建议用 `contextvars` 保存当前请求身份。

示例：

```python
from contextvars import ContextVar

current_principal: ContextVar[Principal | None] = ContextVar(
    "current_principal",
    default=None,
)


def get_current_principal() -> Principal:
    principal = current_principal.get()
    if principal is None:
        raise PermissionError("Missing authenticated principal.")
    return principal
```

在中间件里 set，在工具函数里 get。

## 13.6 工具权限校验

每个 MCP tool 执行前都应该校验当前身份是否允许调用该工具。

建议做一个装饰器：

```python
def require_tool(tool_name: str):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            principal = get_current_principal()
            if tool_name not in principal.allowed_tools:
                raise PermissionError(f"Tool not allowed: {tool_name}")
            return await func(*args, **kwargs)
        return wrapper
    return decorator
```

使用方式：

```python
@mcp.tool
@require_tool("search_customers")
async def search_customers(keyword: str, limit: int = 10):
    ...
```

只读工具可以允许员工 key、部门 key、自动化 key 调用。写入工具只能允许员工 key 调用。

## 13.7 按身份创建 OdooClient

当前代码里是全局固定：

```python
odoo = OdooClient()
```

生产版应改成每次工具调用根据当前 Principal 创建：

```python
def get_odoo_client() -> OdooClient:
    principal = get_current_principal()
    return OdooClient(
        base_url=principal.odoo_base_url,
        db=principal.odoo_db,
        username=principal.odoo_username,
        password=principal.odoo_api_key,
    )
```

工具函数改成：

```python
@mcp.tool
@require_tool("search_customers")
async def search_customers(keyword: str, limit: int = 10):
    odoo = get_odoo_client()
    return await odoo.search_read(...)
```

这样 Odoo 的 ACL、记录规则、`create_uid`、`write_uid` 才会按真实身份生效。

## 13.8 写入工具的审计

写入工具必须记录审计日志。

建议做一个装饰器：

```python
def audit_write(tool_name: str):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            principal = get_current_principal()
            try:
                result = await func(*args, **kwargs)
                audit_logger.write(
                    principal=principal,
                    tool_name=tool_name,
                    arguments=kwargs,
                    result=result,
                    status="success",
                )
                return result
            except Exception as exc:
                audit_logger.write(
                    principal=principal,
                    tool_name=tool_name,
                    arguments=kwargs,
                    result=None,
                    status="error",
                    error=str(exc),
                )
                raise
        return wrapper
    return decorator
```

使用方式：

```python
@mcp.tool
@require_tool("create_lead")
@audit_write("create_lead")
async def create_lead(name: str, email: str):
    ...
```

注意：

- 审计日志不要保存 API Key、密码、Token。
- 参数只记录摘要，不要无脑保存完整请求体。
- 高风险工具必须记录操作原因。

## 13.9 工具注册建议

当前工具可以先分成两个文件：

```text
tools_read.py
tools_write.py
```

只读工具：

```text
search_customers
get_customer_detail
list_sale_orders
list_products
```

写入工具：

```text
create_lead
update_customer_note
create_quote_draft
```

高风险工具暂时不要第一阶段开放：

```text
confirm_sale_order
create_invoice
post_invoice
delete_record
```

这样第一版能先把权限、审计、身份映射跑通，避免一开始就暴露太多风险。

## 13.10 第一阶段最小可落地版本

第一阶段建议不要一上来就做复杂后台，先做一个最小可落地版本：

```text
1. 使用 config/principals.json 管理多 key。
2. MCP key 先用 SHA-256 + 服务器端 salt hash。
3. Odoo API Key 第一阶段可以用本机开发环境明文，生产前必须加密。
4. 增加 Principal 和 contextvars。
5. 改造 OdooClient，支持按 Principal 创建。
6. 增加 require_tool 装饰器。
7. 只开放只读工具。
8. 加一个简单 audit.log 文件。
```

第一阶段完成后，系统就能支持：

```text
员工一个 key
部门公共 key
不同 key 对应不同 Odoo 账号
不同 key 看到不同 MCP tools
后续写入操作可以加审计
```

## 13.11 第二阶段生产增强

第二阶段再补生产能力：

```text
1. auth_store 从 JSON 文件迁移到数据库。
2. Odoo API Key 使用 KMS、Vault 或数据库字段加密。
3. MCP key 使用 Argon2id 或 bcrypt 存储 hash。
4. 增加 key 创建、吊销、轮换管理接口。
5. 增加审计日志查询后台。
6. 增加高风险工具二次确认。
7. 增加 IP allowlist 或企业 SSO。
8. 增加限流和异常告警。
```

## 13.12 推荐优先级

实现优先级建议如下：

| 优先级 | 模块 | 原因 |
| --- | --- | --- |
| P0 | 多 key 认证 | 没有它就无法区分用户 |
| P0 | Principal 上下文 | 所有权限和 Odoo 身份都依赖它 |
| P0 | 按身份创建 OdooClient | 决定 Odoo 权限是否真实生效 |
| P0 | 工具白名单 | 防止越权调用工具 |
| P1 | 只读部门 key | 支持公共 Agent 和自动化查询 |
| P1 | 员工 key 继承角色 | 解决员工只配置一个 MCP 的体验问题 |
| P1 | 写入审计 | 开放写入工具前必须具备 |
| P2 | key 管理后台 | 提升运营效率 |
| P2 | 高风险审批 | 开放财务、确认、过账类工具前再做 |

## 14. 最终建议

推荐采用以下模型：

```text
员工个人客户端：一个员工一个 key
员工 key：可继承部门只读权限，也可按角色授予写入权限
部门 key：只用于公共机器人、公共 Agent、自动化任务
部门 key：只读，不写入
Odoo ACL：控制业务数据权限
MCP 白名单：控制工具调用权限
审计日志：负责追责和复盘
```

这个模型能避免员工同时配置多个 MCP，也能保留部门级公共查询能力，并确保写入操作可以追溯到具体员工。
