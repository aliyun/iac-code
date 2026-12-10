# 智能体沙箱（Sandbox）

智能体沙箱为 AI 智能体提供按需创建、有存活时限的隔离代码与工具执行环境，经 E2B 连接配置对接沙箱服务。ROS 侧由 `ALIYUN::Sandbox::Sandbox` 按供应方（provider）模板创建沙箱实例，由 `DATASOURCE::Sandbox::SandboxConnection` 查询已存在沙箱的访问端点与访问令牌。典型场景：为智能体准备受控的执行环境，并把连接入口经栈输出交给应用使用。本页覆盖这两类资源的模板设计与离线校验，不宣称部署、库存、权限或运行时状态已验证。

## 核心选型

- **新建沙箱**：声明 `ALIYUN::Sandbox::Sandbox`，必填 `ConnectionConfig`、`Template`，返回属性 `SandboxId`。连接配置承载、供应方模板、存活时间与注入项的配置决策见[创建与配置智能体沙箱](knowledge://clouds/aliyun/products/sandbox/create-sandbox.md)。
- **复用已有沙箱、只取连接信息**：只声明 `DATASOURCE::Sandbox::SandboxConnection`，必填 `ConnectionConfig`、`SandboxId`，返回 `AccessEndpoint`、`EnvdAccessToken`、`SandboxId`。只查询，不创建实例、不恢复（resume）沙箱、不延长存活时间。刷新策略、`SandboxId` 来源与条件路径的取舍见[查询沙箱连接信息与复用已有沙箱](knowledge://clouds/aliyun/products/sandbox/query-connection.md)。
- **同栈创建后查询 vs 外部已有实例**：同栈时数据源经 `Fn::GetAtt` 引用沙箱资源的 `SandboxId`，形成先创建后查询的隐式依赖；复用外部实例时经参数传入 ID，由调用方保证实例存在且未到期，模板可只声明数据源而不创建沙箱资源。
- **存活时间管理**：沙箱按自身 `Timeout` 到期，独立于栈生命周期；更新该属性会重置剩余存活时间。栈存在不代表沙箱存活；业务依赖具体时长时显式设置 `Timeout`，不依赖未经核对的默认值。
- **条件路径**：按参数取值切换创建或查询路径时，在 `Conditions` 中定义条件，并在相应资源与输出条目上声明 `Condition`；隐式依赖无法表达的顺序用 `DependsOn`。最小片段见查询专题，通用语法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 关键约束

以下事实按官方 ROS 资源目录与 `GetResourceType` 属性摘要核对（[摘录出处](https://help.aliyun.com/zh/ram/product-overview/services-that-work-with-ram)）：

- 两个类型都必填 `ConnectionConfig`（map，E2B 连接配置，含 API 密钥），**修改会替换资源**，变更要按替换实例规划。数据源不会自动继承沙箱资源的连接配置，两处都要显式提供，可引用同一参数。
- 连接配置经无默认值、`NoEcho: true` 的 `Json` 参数由受信任调用方传入；API 密钥不写入模板字面量、栈输出或日志。
- `Template` 是供应方模板的名称或 ID，不是 ROS 模板本身；AllowedPattern `\A[^\r\n]+\Z`，即非空单行字符串，不得含回车或换行。
- 数据源 `SandboxId` 必填且非空（Length Min 1），必须指向已存在的沙箱。
- `EnvdAccessToken` 是访问凭证：不声明为普通栈输出，不写入模板字面量或日志；也不要经 `EnvironmentVariables` 或 `Metadata` 注入凭证。

## 导航与字段核对

- [产品知识索引](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、`DependsOn`、内置函数与 Outputs 规范。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：敏感参数 `NoEcho` 与参数元数据（`AssociationProperty` 等）。
- 必填性、枚举、默认值、map 内部键等字段级争议，以 ROS [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 传入资源类型名查询到的官方 schema 为准。摘要截断或未覆盖的细节（如 `ConnectionConfig` 内部键完整定义、`Timeout` 与 `RefreshOptions` 的默认值及完整更新语义）不要推断，被截断的描述或枚举不能当作完整约束，也不凭 API/SDK 参数名推断 ROS 层级。
- 与 RAM 的权限集成情况查官方[支持 RAM 的云服务列表](https://help.aliyun.com/zh/ram/product-overview/services-that-work-with-ram)。
