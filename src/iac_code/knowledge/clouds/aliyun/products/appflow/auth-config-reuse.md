# 查询与复用连接器授权凭证

回到 [AppFlow 入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。本页讲凭证（AuthConfig，即用户授权配置）的业务前提与 `DATASOURCE::AppFlow::UserAuthConfigs` 的操作决策，字段清单见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs)。以下属性均位于资源的 `Properties` 下。

## 授权前提

- AppFlow 连接器默认无需鉴权；一旦选择了鉴权方式，用户使用该连接器前必须先填写授权信息（[创建连接器](https://help.aliyun.com/zh/compute-nest/create-connector)）。
- 控制台创建连接流时，执行动作节点通过「链接凭证」为连接器授权，可以选已有凭证或新建凭证（[创建连接流](https://help.aliyun.com/zh/compute-nest/create-a-connection-flow)）。
- 凭据管理保存访问外部系统所需的认证信息（用户名、密码、API 密钥等），供流程在需要时安全使用（[产品概述](https://help.aliyun.com/zh/compute-nest/appflow/)）。

## 复用已有凭证还是新建凭证

- 复用：凭证已存在于目标连接器下，用数据源查询，把结果交给下游或输出。
- 新建：凭证不存在时走 AppFlow 的授权/凭证创建流程。本页两个 ROS 类型都不创建凭证，`ALIYUN::AppFlow::Flow` 也不会自动产生凭证；是否存在可创建凭证的 ROS 写入型资源尚未核实，需要时查 ROS 资源目录，不要臆造类型名。
- 数据源只读：声明它不会创建或修改授权配置，查询有结果的前提是目标连接器已存在且其下已有凭证。

## 查询怎么声明

- `ConnectorId` 必填，由调用方提供已存在的连接器 ID。它不允许更新，换连接器等于换查询目标，先确认 ROS 的更新行为再设计。
- `AuthConfigNames` 可选，按凭证名称过滤，列表项为名称字符串，使用时 1–20 项（官方约束为最多支持配置 20 组名称，schema 约束 Length Min 1 / Max 20），空列表不满足下限；不填则不按名称过滤。它同样不允许更新。
- `RefreshOptions` 可选，只在资源栈更新时生效：`Always` 表示栈更新时总是刷新数据源，`Never` 表示从不刷新，默认 `Never`（[数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs)）。它是数据源唯一允许更新的属性；需要栈更新时重新读取凭证就显式写 `Always`，凭证稳定、不希望更新时重复查询则用 `Never`。

最短局部片段（占位符只示意结构，交付时换成任务指定的逻辑 ID 与参数名）：

```json
"Properties": { "ConnectorId": { "Ref": "<ConnectorIdParam>" } }
```

```json
{ "Fn::GetAtt": ["<AuthConfigsLogicalId>", "AuthConfigIds"] }
```

## 条件化查询

- 用 `Conditions` + `Fn::Equals` 按参数取值决定是否执行查询；条件不满足时数据源不执行查询。
- 资源声明 `Condition` 后，引用其输出的输出项要使用相同 `Condition`，依赖其输出的其他资源或输出也应置于一致的条件之下，避免条件不满足时引用空结果。
- 用户明确指定表达式写法（如 `Fn::Equals` 的操作数顺序、引用目标）时按用户约束输出，即使存在另一种等价有效写法。通用条件与函数规则见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

```json
"Condition": "<UseQueryCondition>"
```

资源与引用其输出的输出项写同一个条件名。

## 与 Flow 的依赖关系

- 已核实的 Flow 属性中没有引用凭证 ID 的字段，两者在模板中独立声明，不存在属性级强制依赖，不得虚构 Flow 对 `AuthConfigIds` 的绑定。
- 业务依赖是条件性的：流程使用需要鉴权的连接器时，运行依赖已存在的凭证。凭证信息若要进入流程内容，属于 `Template` / `Parameters` 内部结构，官方未给出映射，未核实前不写（见[创建、更新与启用连接流](knowledge://clouds/aliyun/products/appflow/flow-create-update.md)）。
- 顺序：其他资源或输出通过 `Ref` / `Fn::GetAtt` 引用数据源输出时形成隐式依赖，ROS 先完成查询再处理引用方；数据源本身不依赖 Flow。隐式依赖表达不了的顺序用 `DependsOn`。

## 输出与易错边界

- `AuthConfigIds` 是凭证 ID 列表，`AuthConfigs` 是凭证详情列表；列表元素的内部结构与本资源 `Ref` 的返回值官方未展开，逐字段使用前查 schema。
- 不要把数据源当写入型资源，也不要跨资源取属性（`FlowId`、`WebhookAddress` 属 Flow）。
- 不要假设查询一定返回可用结果：把「目标连接器下凭证已存在」作为前提写进交付说明，必要时用条件控制依赖其输出的资源。

字段核实工具、模板校验与未核实项清单见[核对模板与处理查询失败](knowledge://clouds/aliyun/products/appflow/template-check-retry.md)。
