# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关两个产品：云原生 API 网关把 API 管理、流量网关与微服务网关能力深度整合，是高性能、高扩展性的网关；AI 网关面向 AI 场景，统一代理大模型 API 和 MCP Server，并提供集成与治理能力（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。在 ROS 中，实例形态的网关由 `ALIYUN::ApiGateway::Instance` 创建与管理，由 `DATASOURCE::ApiGateway::Instance` 查询已有实例。本入口给出这两类资源的选型、关键约束与操作判断，支撑原生模板编写与离线校验；可用区库存、规格可售情况、权限与运行时健康不在离线校验范围内，须部署前经官方渠道确认。

## 核心选型

- **复用已有实例还是同栈新建**：只读取实例配置、ACL、计费等信息时用数据源，必填 `InstanceId` 且必须指向已存在实例，数据源不创建或修改资源；需要新的环境入口、独立规格或计费单元时用实例资源，`HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId` 四项必填缺一不可。同栈先建后查时，数据源 `InstanceId` 用 `Fn::GetAtt` 指向实例资源的 `InstanceId`，形成先创建后查询的隐式依赖。填法与边界见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)与[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **计费方式**：默认按量付费 `PostPaid`；选包年包月 `PrePaid` 时 `PricingCycle` 条件必填、`Duration` 随周期联动，决策细节见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **输出从哪里取**：两类资源的合法输出集不同。`Arn` 仅实例资源返回；`AclId`、`InstanceName`、`HttpsPolicy`、`ZoneId`、`PaymentType` 等仅数据源返回；`InstanceId`、`InstanceType` 与出口地址类字段两者共有。`Fn::GetAtt` 取错资源类型的字段会失败，按用途对照[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)的输出分组。
- **可用区与规格是动态数据**：`ZoneId` 必须经 `DescribeZones` 查询受支持列表；`api.s1.small`、`cn-beijing-MAZ2(f,g)` 只是官方示例，不是穷尽枚举，不要臆造取值。

## 关键约束

- `HttpsPolicy` 只接受官方三个 HTTPS 安全策略枚举，不能写口语化 TLS 版本或自造组合，具体取值见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- 本入口与专题是已核实字段摘要，不是完整 schema；未列出的字段不代表不存在。追加属性前查官方 schema，不得凭记忆或 API/SDK 参数推断 ROS 属性层级。
- 本页约束只适用于上述两类 API 网关资源，不据此删改模板中其他既有资源。

## 操作判断：核对顺序与重试

1. 知识页用 `read_file` 按 `knowledge://` 绝对路径读取：先读本页定选型与约束，再按需读对应专题，不必一次读完全部专题。
2. 字段核对顺序：本页与专题的离线官方摘要 → 官方资源文档 → ROS `GetResourceType`。未覆盖或被截断的约束（如 `Duration` 的 `Year` 分支、`RefreshOptions` 默认值）不得凭记忆补值；仍无法确认时在交付说明中明确指出，不得臆造取值。
3. `GetResourceType` 提示 `temporarily unavailable`：短暂等待后对同一调用重试一次；仍失败则报告临时性失败并改用本地知识页继续，不要据此判定 API 不受支持或改用猜测值。
4. 文档搜索出现 DNS/网络错误（如 `Temporary failure in name resolution`）属环境网络限制而非关键词错误：不要循环换关键词重试，改用本地知识页与离线官方资料继续，并标注未核实字段。
5. 模板写入后先用 Python `json` 模块解析校验，再按专题核对产品必填属性、枚举与条件必填、输出归属；通用结构与参数写法见下方 ROS 页面。

## 通用模板规范

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板整体结构、条件部署与常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数写法与控制台参数元数据（`AssociationProperty`、`Label`、参数分组）；具体关联取值未经官方来源覆盖时先核实再写入，不得凭记忆猜测。
