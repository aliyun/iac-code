# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关：云原生 API 网关把 API 管理、流量网关与微服务网关能力深度整合，是高性能、高扩展性的网关；AI 网关面向 AI 场景，统一代理大模型 API 与 MCP Server，并提供集成与治理能力（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。在 ROS 原生模板中，专享网关实例由 `ALIYUN::ApiGateway::Instance` 创建与管理（官方定义：该类型用于创建专享实例），由 `DATASOURCE::ApiGateway::Instance` 查询已有实例。本入口只保留选型、关键约束与导航；可用区库存、规格可售情况、权限与运行时健康须部署前经官方渠道确认。

## 核心选型

- **创建还是复用**：需要新的环境入口、独立规格或独立计费单元时，用 `ALIYUN::ApiGateway::Instance` 创建专享实例；只读取已有实例的配置、ACL、计费或网络归属时，用 `DATASOURCE::ApiGateway::Instance`，其必填 `InstanceId` 必须指向已存在实例，数据源不创建或修改资源。创建决策、必填字段、计费与生命周期见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)；迁移复用已有实例且下游依赖出口地址、ACL 等输出时，先确定是否需要跟踪栈外配置变更，刷新默认值与 `Always` 决策见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **计费方式**：默认按量付费 `PostPaid`；选择包年包月 `PrePaid` 时 `PricingCycle` 条件必填，`Duration` 随计费周期联动。周期分支取值、历史别名与命名/标签约束见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **输出归属**：同类资源的合法输出集不同。`Arn` 仅实例资源返回；`AclId`、`InstanceName`、`HttpsPolicy`、`ZoneId`、`PaymentType` 等仅数据源返回；`InstanceId`、`InstanceType`、`InternetEgressAddress`、`VpcEgressAddress` 等两者共有，`ClassicEgressAddress` 仅数据源返回。`Fn::GetAtt` 取错资源类型会失败，对照见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **可用区与规格是动态数据**：`ZoneId` 必须来自官方支持的可用区，创建前经 `DescribeZones` 查询；`api.s1.small` 与 `cn-beijing-MAZ2(f,g)` 只是官方示例，不是完整枚举。规格与可用区决策见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **模板字段核验**：先读本入口确定资源选型，再按需读取对应专题；生成或修改模板时按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)核对字段最小化（含参数说明类字段）、输出归属与失败处置；字段未覆盖、被截断或版本冲突时再查官方 schema。

## 关键约束

- `ALIYUN::ApiGateway::Instance` 的 `HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId` 均为必填（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)）；安全策略枚举、命名长度与字符、包周期时长联动、标签键值约束以及到期续费与强制删除开关见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- `DATASOURCE::ApiGateway::Instance` 只按 `InstanceId` 查询，查询不改变实例（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)）；实例 ID 来源、刷新决策与输出分组见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- 本入口与专题是已核实字段摘要，不是完整 schema；未列出的字段不代表不存在。追加属性前先查官方资源 schema，不得凭记忆或 API/SDK 参数推断 ROS 属性层级。
- 本页约束仅适用于上述两类 API 网关资源，不据此删改模板中其他既有资源。模板整体结构、条件部署与常用函数见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数与控制台元数据规范见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 官方来源

- 产品指南：https://help.aliyun.com/zh/api-gateway/
- `ALIYUN::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991
- `DATASOURCE::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance
