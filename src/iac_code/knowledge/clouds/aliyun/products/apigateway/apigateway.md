# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关两个产品：云原生 API 网关把 API 管理、流量网关与微服务网关能力深度整合，是高性能、高扩展性的网关；AI 网关面向 AI 场景，统一代理大模型 API 和 MCP Server，并提供集成与治理能力（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。在 ROS 中，专享网关实例由 `ALIYUN::ApiGateway::Instance` 创建并管理，由 `DATASOURCE::ApiGateway::Instance` 只读查询已有实例；后端签名由 `ALIYUN::ApiGateway::Signature` 创建；专有网络内 ECS/SLB 后端的 VPC 授权由 `ALIYUN::ApiGateway::VpcAccessConfig` 配置；插件绑定由 `ALIYUN::ApiGateway::PluginAttachment` 建立。可用区库存、规格可售情况、账号权限与运行时健康须部署前经官方渠道确认。

## 核心选型

- **先确认产品形态，再选实例资源**：云原生 API 网关与 AI 网关是两个产品，本目录实例创建与只读查询指引面向专享网关实例，官方摘录未建立该实例形态与两类产品的对应关系。大模型 API、MCP Server 代理或微服务网关整合场景先经官方产品文档确认交付路径再决定用何资源，不得默认新建专享实例即已交付对应能力；能力对照见[区分产品形态与实例适用场景](knowledge://clouds/aliyun/products/apigateway/product-form-instance-scenarios.md)。
- **复用已有实例还是同栈新建**：只读取实例配置、ACL、计费等信息用 `DATASOURCE::ApiGateway::Instance`，必填 `InstanceId` 且必须指向已存在实例，数据源不创建、不修改资源；需要新环境入口、独立规格或计费单元用实例资源，`HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId` 四项必填缺一不可，其余顶层属性可选。同栈先建后查时，数据源 `InstanceId` 用 `Fn::GetAtt` 取实例资源的 `InstanceId` 返回值，形成先创建后查询的隐式依赖。填法与边界见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)与[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **新建后端签名还是只读查询**：要由栈新建后端签名密钥用 `ALIYUN::ApiGateway::Signature`，官方属性表只有 `SignatureName`、`SignatureKey`、`SignatureSecret` 三项且均必填，无条件必填分支；名称不允许更新，Key/Secret 允许更新，名称创建前定妥；下游引用取唯一返回值 `SignatureId`。实例与 ACL 的只读查询不创建、不返回签名，不能替代签名创建。输入合法性、更新边界与引用归属见[新建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)。
- **把插件按环境绑定到 API**：用 `ALIYUN::ApiGateway::PluginAttachment`，`ApiId`、`PluginId`、`StageName` 三项必填且均不允许更新，`StageName` 仅 `RELEASE`、`PRE`、`TEST`；绑定与解绑前 API 必须为发布状态，否则失败；绑定只对指定环境生效（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)），细节见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin-to-api.md)。
- **VPC 授权与实例、签名、ACL 职责不同**：要让专有网络内的 ECS/SLB 后端经网关对外提供服务，用 `ALIYUN::ApiGateway::VpcAccessConfig` 配置 VPC 授权；创建网关实例、新建后端签名、只读查询实例或 ACL 都不等于授权已完成。`InstanceId`、`Name`、`Port`、`VpcId` 四项必填且均允许更新，`InstanceId` 填后端 ECS/SLB 实例 ID 且须属于 `VpcId` 指定的专有网络，不是网关实例 ID；选用条件与排查见[排查 VPC 授权配置](knowledge://clouds/aliyun/products/apigateway/vpc-access-troubleshooting.md)。
- **创建输入不等于可更新配置**：按既有配置新建专享实例后，官方属性表顶层仅 `Tags` 允许更新（[资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)），安全策略、名称、规格、可用区四个创建必填项与计费、自动续费、强制删除开关均不允许更新，须在创建前按真实意图定妥。「不允许更新」不说明栈更新会替换、删除还是报错，需变更先核实 ROS 更新行为，不预设云端结果；逐项清单、核实顺序与既有资源保护见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。
- **计费方式**：默认按量付费 `PostPaid`；选包年包月 `PrePaid` 时 `PricingCycle` 条件必填，`Duration` 合法范围随周期不同，创建前定妥。
- **输出从哪里取**：实例、数据源、签名与插件绑定资源的合法输出集不同，插件绑定仅返回 `PluginId` 与 `ApiId`；VPC 授权资源无 `Fn::GetAtt` 返回、引用它只能指向调用方指定的资源逻辑 ID（类型短名不是逻辑 ID）；`Fn::GetAtt` 取错资源类型的字段会失败；写输出与下游引用前先确认字段归属。
- **可用区与规格是动态数据**：`ZoneId` 必须经 `DescribeZones` 查询受支持列表，规格与可用区示例不是穷尽枚举，不要臆造取值。

## 按操作取页

按当前要做的操作只取一页；入口只给选型结论，细节在专题：

- 为 AI 网关或云原生 API 网关能力选择交付路径：见[区分产品形态与实例适用场景](knowledge://clouds/aliyun/products/apigateway/product-form-instance-scenarios.md)。
- 新建实例或改写实例资源声明（四项必填、参数绑定与命名、周期—时长误配、名称与标签限制、生命周期）：见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- 实例建成后想改配置：见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)；该页不含模板写法。
- 新建后端签名（输入合法性、更新边界、`SignatureId` 引用、接管/绑定/验签证据边界）：见[新建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)。
- 查询已有实例（输入绑定、栈更新刷新、输出归属与只读边界）：见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- 绑定插件到 API、核对生效条件或排查绑定失败与改绑：见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin-to-api.md)。
- 为专有网络内 ECS/SLB 后端配置 VPC 授权，或授权声明报错、授权后后端仍不可达时排查：见[排查 VPC 授权配置](knowledge://clouds/aliyun/products/apigateway/vpc-access-troubleshooting.md)。
- 复用已有实例并把只读输出用于下游访问配置：先按[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)核对 ACL 启用状态，再决定是否调整下游配置。

## 关键约束

- 属性取值以官方枚举与 schema 为准，不写口语化值或自造组合；未列出的字段不代表不存在，追加属性前查官方 schema 或 ROS `GetResourceType`，不以 API/SDK 参数推断 ROS 属性层级；官方描述不完整或有歧义的约束先核实，仍无法确认时明确说明。
- 实例与数据源约束只适用于 `ALIYUN::ApiGateway::Instance` 与 `DATASOURCE::ApiGateway::Instance`；后端签名约束只适用于 `ALIYUN::ApiGateway::Signature`；插件绑定约束只适用于 `ALIYUN::ApiGateway::PluginAttachment`；VPC 授权约束只适用于 `ALIYUN::ApiGateway::VpcAccessConfig`。不用于推断其他网关形态或资源的属性。

## 相关 ROS 资料

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板整体结构、条件部署与常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数写法与控制台参数元数据；具体关联取值未经官方来源覆盖时先核实。
