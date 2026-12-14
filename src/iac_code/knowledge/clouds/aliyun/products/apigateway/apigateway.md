# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关：前者深度整合 API 管理、流量网关与微服务网关能力，后者面向 AI 场景统一代理大模型 API 与 MCP Server（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。ROS 原生模板中，专享实例由 `ALIYUN::ApiGateway::Instance` 创建并管理生命周期，既有实例由 `DATASOURCE::ApiGateway::Instance` 只读查询。库存、规格可售情况、权限与运行时健康须部署前经官方渠道确认。

## 核心选型

- **创建还是复用**：需要新的环境入口、独立规格或独立计费单元时，用 `ALIYUN::ApiGateway::Instance` 创建专享实例；必填属性、计费与生命周期决策见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **保护既有实例**：迁移复用栈外既有实例或只读取其配置时，改用 `DATASOURCE::ApiGateway::Instance` 按必填 `InstanceId` 只读查询单个已存在实例，不接管生命周期，既有实例不受栈变更影响；实例 ID 来源与复用决策见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **输出归属与栈外变更**：两类型合法输出集不同，`AclId` 等配置详情仅数据源可输出，`Fn::GetAtt` 取错资源类型会失败；数据源栈更新默认不刷新，需跟踪栈外修改后的出口地址、ACL 等最新输出时显式设 `RefreshOptions` 为 `Always`。归属对比、取值语义与取舍只在[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)展开。
- **计费与可用区**：默认按量付费；包年包月的条件必填、时长联动、历史计费别名与 `DescribeZones` 可用区查询见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **查阅顺序**：产品问题先按上述链接定位，不必跨目录检索；只读复用场景通常只需本入口与查询专题。专题已标注按官方正文核实的字段可直接采用、无需联网复核；字段未覆盖、被截断、版本冲突或工具失败时再按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)处置。

## 关键约束

- 本入口与专题是已核实字段摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方资源 schema，不得凭记忆或 API/SDK 参数推断 ROS 属性层级。
- **最小改动与字段最小化**：迁移改写只改目标资源及调用方明确指定的绑定，保留模板其余资源、参数、输出与字段值；属性与参数只写必填、条件必填和调用方明确要求的字段，不自行补可选默认值，也不给 `Parameters`/`Outputs` 自行添加 `Label`、`Description` 等说明类元数据。通用页的控制台体验建议（含输出 Label）仅适用开放交付，与调用方保留或最小字段约束冲突时以调用方要求为准。
- 本页约束仅适用于上述两种类型，不据此删改模板中其他既有资源。模板已有条件直接沿用已声明条件名；仅在需要新增模板结构、新写条件函数或开放交付时参考[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
