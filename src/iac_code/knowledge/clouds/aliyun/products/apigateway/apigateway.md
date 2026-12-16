# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关两个产品：云原生 API 网关把 API 管理、流量网关与微服务网关能力深度整合，是高性能、高扩展性的网关；AI 网关面向 AI 场景，统一代理大模型 API 和 MCP Server，并提供集成与治理能力（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。在 ROS 中，专享网关实例由 `ALIYUN::ApiGateway::Instance` 创建与管理，由 `DATASOURCE::ApiGateway::Instance` 查询已有实例。可用区库存、规格可售情况、账号权限与运行时健康须部署前经官方渠道确认。

## 核心选型

- **复用已有实例还是同栈新建**：只读取实例配置、ACL、计费等信息时用数据源，必填 `InstanceId` 且必须指向已存在实例，数据源不创建或修改资源；需要新的环境入口、独立规格或计费单元时用实例资源，`HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId` 四项必填缺一不可。同栈先建后查时，数据源 `InstanceId` 用 `Fn::GetAtt` 指向实例资源的 `InstanceId`，形成先创建后查询的隐式依赖。填法与边界见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)与[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **计费方式**：默认按量付费 `PostPaid`；选包年包月 `PrePaid` 时 `PricingCycle` 条件必填（默认 `Month`，按年须显式写 `Year`），`Duration` 合法范围随周期不同，按年不能沿用按月范围；条件分支与创建前核对顺序见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **输出从哪里取**：两类资源的合法输出集不同。`Arn` 仅实例资源返回；`AclId`、`InstanceName`、`HttpsPolicy`、`ZoneId`、`PaymentType`、`ClassicEgressAddress` 等仅数据源返回；共有输出与取法见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。`Fn::GetAtt` 取错资源类型的字段会失败。
- **可用区与规格是动态数据**：`ZoneId` 必须经 `DescribeZones` 查询受支持列表；`api.s1.small`、`cn-beijing-MAZ2(f,g)` 只是官方示例，不是穷尽枚举，不要臆造取值。

## 关键约束

- `HttpsPolicy` 只接受官方三个 HTTPS 安全策略枚举，不能写口语化 TLS 版本或自造组合，具体取值见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- 未列出的字段不代表不存在。追加属性前查官方 schema 或 ROS `GetResourceType`，不得凭记忆或 API/SDK 参数推断 ROS 属性层级；官方描述不完整或有歧义的约束先核实，仍无法确认时明确说明。
- 上述约束只适用于 `ALIYUN::ApiGateway::Instance` 与 `DATASOURCE::ApiGateway::Instance`，不用于推断其他网关形态或资源的属性，也不据此删改模板中其他既有资源。

## 配置排查

- 创建输入绑定与参数键取舍、包年包月周期—时长误配（按年沿用按月范围）、实例名称与标签字符限制、生命周期问题：见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- 查询输入绑定、栈更新刷新、输出归属与只读边界：见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- 复用已有实例并把只读输出用于下游访问配置时，先按[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)核对 ACL 启用状态，再决定是否调整下游配置。

## 相关 ROS 资料

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板整体结构、条件部署与常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数写法与控制台参数元数据（`AssociationProperty`、`Label`、参数分组）；具体关联取值未经官方来源覆盖时先核实再写入，不得凭记忆猜测。
