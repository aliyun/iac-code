# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关两个产品：云原生 API 网关把 API 管理、流量网关与微服务网关能力深度整合，是高性能、高扩展性的网关；AI 网关面向 AI 场景，统一代理大模型 API 和 MCP Server，并提供集成与治理能力（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。在 ROS 中，专享网关实例由 `ALIYUN::ApiGateway::Instance` 创建并管理，由 `DATASOURCE::ApiGateway::Instance` 只读查询已有实例。可用区库存、规格可售情况、账号权限与运行时健康须部署前经官方渠道确认。

## 核心选型

- **复用已有实例还是同栈新建**：只读取实例配置、ACL、计费等信息用数据源，必填 `InstanceId` 且必须指向已存在实例，数据源不创建、不修改资源；需要新环境入口、独立规格或计费单元用实例资源，`HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId` 四项必填缺一不可，其余顶层属性可选。同栈先建后查时，数据源 `InstanceId` 用 `Fn::GetAtt` 取实例资源的 `InstanceId` 返回值，形成先创建后查询的隐式依赖。填法与边界见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)与[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **创建输入不等于可更新配置**：按既有配置新建专享实例后，官方属性表顶层仅 `Tags` 允许更新（[资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)），安全策略、名称、规格、可用区四个创建必填项与计费、自动续费、强制删除开关均不允许更新，须在创建前按真实意图定妥。「不允许更新」不说明栈更新会替换、删除还是报错，需变更先核实 ROS 更新行为，不预设云端结果；逐项清单、核实顺序与既有资源保护见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。
- **计费方式**：默认按量付费 `PostPaid`；选包年包月 `PrePaid` 时 `PricingCycle` 条件必填，`Duration` 合法范围随周期不同，创建前定妥。
- **输出从哪里取**：实例资源与数据源的合法输出集不同，`Fn::GetAtt` 取错资源类型的字段会失败；写输出与下游引用前先确认字段归属。
- **可用区与规格是动态数据**：`ZoneId` 必须经 `DescribeZones` 查询受支持列表，规格与可用区示例不是穷尽枚举，不要臆造取值。

## 按操作取页

按当前要做的操作只取一页，不必逐页通读；入口只给选型结论，细节在专题：

- 新建实例或改写实例资源声明：类型与四项必填、调用方指定的输入改绑与既有参数/条件保留、参数键取舍、包年包月周期—时长误配（按年沿用按月范围）、名称与标签字符限制、生命周期，见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- 实例建成后想改配置：按既有配置新建后调整安全策略、名称、规格、可用区或计费安排，或切换下游前确认新实例现状、保护栈外既有实例，见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)；该页只覆盖实例配置的创建与更新边界，不涉及模板写法与参数补齐。
- 查询已有实例：输入绑定、栈更新刷新、输出归属与只读边界，见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- 复用已有实例并把只读输出用于下游访问配置：先按[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)核对 ACL 启用状态，再决定是否调整下游配置。

## 关键约束

- 属性取值以官方枚举与 schema 为准，不写口语化值或自造组合；未列出的字段不代表不存在，追加属性前查官方 schema 或 ROS `GetResourceType`，不凭记忆或 API/SDK 参数推断 ROS 属性层级；官方描述不完整或有歧义的约束先核实，仍无法确认时明确说明。
- **资料查询顺序**：必填集合、`HttpsPolicy` 枚举、计费分支、返回值归属与更新标记已按官方资料核对并写入本目录专题，可离线直接使用；官方链接用于查完整定义、动态数据（规格可售、可用区支持）与专题标注未覆盖的项。官方站点不可达时，以这些已核对事实继续判断，把未覆盖项明确标为未确认，不臆造取值，也不重复抓取同一官方页面。
- 上述约束只适用于 `ALIYUN::ApiGateway::Instance` 与 `DATASOURCE::ApiGateway::Instance`，不用于推断其他网关形态或资源的属性，也不据此删改模板中其他既有资源。

## 相关 ROS 资料

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板整体结构、条件部署与常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数写法与控制台参数元数据（`AssociationProperty`、`Label`、参数分组）；具体关联取值未经官方来源覆盖时先核实再写入，不得凭记忆猜测。
