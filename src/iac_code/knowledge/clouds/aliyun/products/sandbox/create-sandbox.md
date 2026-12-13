# 创建与配置智能体沙箱

本页组织用 `ALIYUN::Sandbox::Sandbox` 新建沙箱时的配置决策；只使用已有沙箱时走[查询沙箱连接信息与复用已有沙箱](knowledge://clouds/aliyun/products/sandbox/query-connection.md)的数据源路径。

## 何时采用

- 业务需要由栈新建并管理一个全新的隔离执行环境时声明本资源；沙箱已存在则不要重复创建，改用数据源查询。
- 前提依赖：调用方能提供可用的 E2B 连接配置（控制面地址与 API 密钥），且供应方模板已经存在——本资源按名称或 ID 引用供应方模板，不负责创建它。
- 创建与查询可同栈：数据源经 `Fn::GetAtt` 引用本资源的 `SandboxId`，形成先创建后查询的隐式依赖；隐式依赖无法表达的顺序用 `DependsOn`。

## 连接配置怎么给

`ConnectionConfig` 的必填性、凭证承载与替换行为见入口「关键约束」（[资源目录摘录](https://help.aliyun.com/zh/ram/product-overview/services-that-work-with-ram)），这里只写承载与取值决策：

- 用 `Json` 类型参数经 `Ref` 整体传入 map，不逐键在 `Properties` 层展开；参数不设 `Default`，由受信任调用方提供。同栈的数据源可引用同一参数，避免两份配置漂移。
- 常见内部键示例（非完整定义，完整键列表、必填性与取值约束以 [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 的资源定义为准）：`api_key`（E2B API 密钥）、`api_url`（E2B 控制面地址）、`domain`（沙箱运行时地址使用的基础 DNS 域名）、`request_timeout`（请求超时秒数）、`verify`（TLS 证书与主机名校验开关）。这些键位于 map 取值内部，不在 `Properties` 层级展开。
- 操作判断：控制面地址使用 HTTPS；保持 TLS 校验启用，不要为绕过证书报错而关闭校验，应先修正地址或证书链。
- 变更连接配置会替换资源（重建沙箱）：把这类修改纳入替换实例的变更计划，评估对在用负载的影响，不要当作原地热更新。

## 供应方模板怎么选

`Template` 决定沙箱的运行环境，取供应方模板的名称或 ID，经 `String` 参数由调用方提供。它不是 ROS 模板内容或文件路径；非空单行的取值约束见入口「关键约束」。

最小局部片段（仅示意属性引用，逻辑 ID 与参数名为占位符）：

```json
"Properties": {
  "ConnectionConfig": {"Ref": "<Json参数名>"},
  "Template": {"Ref": "<String参数名>"}
}
```

## 存活时间与注入项

- `Timeout`（integer，可选）：沙箱存活秒数，Range Min 1、Max 86400。到期独立于栈生命周期；更新该属性会重置剩余存活时间，而不是在原到期时间上顺延。需要长时间运行时显式调大；需要固定到期时间时，注意涉及该属性的栈更新会重新计时。默认值与完整更新语义在官方摘录中被截断，以 [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 的资源定义为准，不依赖未经核对的默认值。
- `EnvironmentVariables`（map，可选）：创建时注入的环境变量，非字符串值会被 JSON 序列化，无需手工转成字符串；传数字、布尔或结构值时，按序列化后的字符串形态核对沙箱内实际收到的值。摘要仅确认创建时注入，更新行为先经官方定义核对再变更。敏感值同样经参数传入，不写入模板字面量。
- `Metadata`（map，可选）：沙箱元数据，有标识或检索需求时才写入。

## 资源依赖与输出

- 返回属性 `SandboxId`：供同栈数据源查询（`Fn::GetAtt`）或栈 `Outputs` 使用。
- 同栈查询连接信息时，数据源的 `ConnectionConfig` 需显式提供，不会自动继承本资源的连接配置，见[查询沙箱连接信息与复用已有沙箱](knowledge://clouds/aliyun/products/sandbox/query-connection.md)。

## 易错边界

- 把 `api_key` 等内部键当作 `Properties` 层级属性展开：它们是 `ConnectionConfig` map 的内部键，不得凭 API/SDK 参数名推断 ROS 层级。
- 把 `Template` 填成 ROS 模板正文、多行文本或文件路径：只能是供应方模板名称/ID 的单行字符串。
- 期望修改连接配置原地生效：实际会替换资源。
- 用栈的更新/删除语义推断沙箱存活：到期独立于栈，`Timeout` 更新是重置剩余时间；`Timeout` 到期后沙箱不能靠数据源查询恢复。
