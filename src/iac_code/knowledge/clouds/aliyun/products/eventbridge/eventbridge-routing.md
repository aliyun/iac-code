# 配置 EventBridge 事件路由

[返回事件总线 EventBridge 主入口](knowledge://clouds/aliyun/products/eventbridge/eventbridge.md)

本专题展开 `ALIYUN::EventBridge::Rule` 的配置、更新、投递重试与链路排查；外部 HTTP API 的连接和端点配置见[配置外部 API 投递](knowledge://clouds/aliyun/products/eventbridge/eventbridge-api-target.md)。

## 何时采用与依赖什么

需要在指定事件总线上按事件内容筛选、转换并投递到一个或多个目标时创建 Rule。Rule 不替代事件总线，也不保存 Connection 的网络或认证配置。

- **复用已有总线**：将已核实的总线名称传给 `EventBusName`，并确认当前场景可访问。名称引用本身不证明资源、权限或运行时状态可用。
- **同栈创建总线**：按该总线资源的官方定义获取名称并传入 `EventBusName`，通过引用建立创建顺序；不要猜测总线资源类型或其 `Ref` 返回值。引用无法表达的额外顺序使用 `DependsOn`，通用写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- **只需传输或存储**：没有按内容路由的需求时，先按[产品概述](https://help.aliyun.com/zh/eventbridge/product-overview/what-is-eventbridge)判断事件流或事件仓是否更合适，而不是创建没有实际目标的规则。
- **普通云服务目标**：直接配置 `Targets`，不机械增加 Connection 或 ApiDestination。第三方 SaaS 或自建 HTTP 接口再评估外部 API 投递专题。

## 配置匹配、目标与状态

依据 [Rule 官方 ROS 定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule)，`EventBusName`、`RuleName`、`FilterPattern`、`Targets` 为必填，`Description` 和 `Status` 为可选。

- **匹配范围**：`FilterPattern` 是 JSON 格式 map。官方资料中的常见模式示例包括 `stringEqual` 和 `stringExpression`；完整模式语法及每字段匹配值上限以官方定义为准，不将局部示例当作完整语法或校验白名单。
- **目标列表**：`Targets` 必须包含 1–5 项，目标项的 `Type`、`Endpoint`、`Id`、`ParamList` 均为必填，`PushRetryStrategy` 可选。这些字段位于列表项内，不是 Rule 的顶层属性。先确定目标服务类型，再核对其端点和事件参数转换要求；不要把某个目标的字段组合或 Connection 的配置 map 套用到所有目标。
- **启停状态**：`Status` 省略时默认为 `ENABLE`，需要明确停用规则时设置为 `DISABLE`。停用是有意的运行状态选择，不是模板校验或投递失败后的自动修复手段。
- **结构化参数**：`FilterPattern` 为 map、`Targets` 为 list，由调用方整体提供时可绑定 `Type: Json` 参数并通过 `Ref` 引用；名称使用 String 参数。参数元数据的通用写法见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

外部 HTTP API 必须先准备好 Connection 与 ApiDestination，再按 Rule 的 `Targets` 嵌套结构关联目标。不要把 ApiDestination 的字段直接复制到目标项，也不要假定存在未经官方定义确认的 Connection 名称路径。

## 更新与运行期重试

官方将 `EventBusName`、`RuleName` 标为不允许更新，`FilterPattern`、`Targets`、`Description`、`Status` 允许更新。调整总线或规则名称前不要按可原地修改处理，应先核对替换影响；字段的可更新性以 [Rule 当前定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule)为准。

只有需要控制目标**运行期投递失败**的重试方式时，才在目标项配置 `PushRetryStrategy`。官方定义列出 `BACKOFF_RETRY`（退避重试）和 `EXPONENTIAL_DECAY_RETRY`（指数衰减重试）；具体次数、间隔和更新约束以官方页面为准，不由策略名称推断。

先定位失败层级，再决定是否调整策略：

- 事件未匹配或规则为 `DISABLE` 时，先检查总线、`FilterPattern` 和状态；投递重试不会让事件变为匹配。
- 目标网络、端点或认证配置错误时，先检查 Connection、ApiDestination 与目标系统；重试不能替代正确配置。
- 事件投递重试与元数据查询、文档读取或模板校验失败是不同机制，不共用重试结论。

## 输出与易错边界

Rule 支持通过 `Fn::GetAtt` 读取 `EventBusName`、`RuleARN`、`RuleName`，其中 `RuleARN` 可用于授权或输出规则标识。首元素必须是该 Rule 资源的逻辑 ID，不能使用 Connection 或 ApiDestination 的逻辑 ID。未核实的 `Ref` 返回值不能假定为 `RuleName` 或 `RuleARN`。

`Targets` 为必填且不能为空，不能靠省略它绕过 1–5 项限制。规则状态、目标数量和重试策略仅适用于 Rule，不应推广为其他 EventBridge 资源或产品的全局限制。

## 独立校验与分层排查

运行环境提供 `aliyun_api` 时，可对独立模板执行 `ValidateTemplate`，通过 `TemplateURL` 传入模板文件路径。校验报错后，按错误涉及的准确 ROS 类型查询 schema，修复已定位的问题再校验，不盲目重复同一失败调用。

运行时问题沿链路逐层缩小范围：

1. **模板结构**：核对资源类型、必填属性、map/list 结构及输出属性是否属于对应资源。
2. **规则匹配**：核对总线名称、`FilterPattern`、`Status`，再检查事件是否符合模式。
3. **目标配置**：核对 `Targets` 的必填结构、目标服务权限、要求及参数转换，不用 Connection 字段替代目标字段。
4. **外部 API 链路**：仅在该场景中依次检查 Connection 的网络与认证、ApiDestination 的 HTTP API 配置，最后再评估 `PushRetryStrategy`。

任一层通过都不能替代下一层验证；模板校验完成也不等于云端部署、目标权限、网络连通或运行时投递成功。

## 字段查询入口

字段缺失、摘要截断或版本可能变化时，用 `aliyun_api` 调用 `GetResourceType`，将 `ResourceType` 设为准确的 ROS 类型，再结合 [Rule 官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule)确认用法。ROS 资源类型元数据无需遍历地域查询；临时元数据或网络失败不能被解释为资源不受支持，未核实的字段和限制应明确标注。
