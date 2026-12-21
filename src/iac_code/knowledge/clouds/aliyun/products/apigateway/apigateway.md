# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关：前者整合 API 管理、流量网关与微服务网关，后者统一代理大模型 API 与 MCP Server（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。本入口覆盖 ROS 传统（原）API 网关资源：专享实例由 `ALIYUN::ApiGateway::Instance` 创建并管理生命周期，既有实例由 `DATASOURCE::ApiGateway::Instance` 只读查询；两者不是云原生 API 网关或 AI 网关实例，传统版自 2026年8月23日起停止新购。库存、规格可售、权限与运行时健康部署前经官方渠道确认。

## 核心选型

- **先定产品形态**：统一代理大模型 API 或 MCP Server 选 AI 网关；融合流量与微服务网关、K8s Ingress/服务发现选云原生 API 网关（ROS 类型 `ALIYUN::APIG::Gateway`）。仅传统 API 全生命周期托管且沿用存量体系才用专享实例，新建受停止新购约束；可检查条件与退市时间线见[选择网关产品形态与专享实例](knowledge://clouds/aliyun/products/apigateway/instance-form-selection.md)。
- **条件化新建分组**：`ALIYUN::ApiGateway::Group` 创建分组并返回系统生成的 `GroupId`。条件为假不提交新建；条件为真先在 `api-shared-vpc-001`/`api-shared-classic-001` 中定妥不可更新的实例类型，公网/私网子域名开关可更新但不证明连通。固定项、开关、命名与输出核验见[条件化新建 API 分组](knowledge://clouds/aliyun/products/apigateway/create-group.md)。
- **创建还是复用实例**：`ALIYUN::ApiGateway::Instance` 创建并管理专享实例，确需新建先确认地域仍可售；默认按量付费，包年包月条件必填、时长联动、历史计费别名与 `DescribeZones` 见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。复用或只读查询用 `DATASOURCE::ApiGateway::Instance` 按必填 `InstanceId` 查询单个既有实例，不接管生命周期；切换目标改 `InstanceId`，`RefreshOptions` 只控制是否重新查询，边界见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **VPC 授权**：指定 VPC 内 ECS/SLB 后端要让专有网络 API 对外服务时声明 `ALIYUN::ApiGateway::VpcAccessConfig`；它不创建后端或网关实例，提交成功不等于绑定或生效。字段与输出见[配置 VPC 授权](knowledge://clouds/aliyun/products/apigateway/create-vpc-access.md)；栈外授权迁入先核对四元组与管理方式，勿把同名新建当接管，见[迁移 VPC 授权](knowledge://clouds/aliyun/products/apigateway/migrate-vpc-access.md)。
- **日志配置单独声明**：创建或查询实例都不创建日志配置；`ALIYUN::ApiGateway::LogConfig` 独立交付 SLS 项目与 Logstore，输出仅这两项，见[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)。栈外配置迁入前核对 SLS 名称与归属；接管、更新替换与删除保护未核实，见[迁移网关日志配置](knowledge://clouds/aliyun/products/apigateway/migrate-log-config.md)。
- **后端签名与绑定分开**：新建分支声明 `ALIYUN::ApiGateway::Signature`，三项必填且名称不可更新；复用分支沿用既有 `SignatureId`，不引用本次未创建的新签名，见[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)。绑定必须另声明 `ALIYUN::ApiGateway::SignatureBinding`；复用签名不重建以免更换密钥破坏后端校验，流控/插件绑定不能替代，无 `Fn::GetAtt`，见[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)。
- **流控绑定单独声明**：`ALIYUN::ApiGateway::TrafficControlBinding` 把自定义流控策略绑定到同分组、单环境、最多 100 个 API；迁入既有策略时复用 `TrafficControlId`、不默认重建，策略存在不等于绑定，新增声明不等于接管，见[迁移自定义流控绑定](knowledge://clouds/aliyun/products/apigateway/migrate-traffic-control-binding.md)。字段、枚举与输出边界见[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)。
- **插件绑定单独声明**：`ALIYUN::ApiGateway::PluginAttachment` 把插件绑定到单 API、单插件、单环境；插件或 API 创建成功不等于已绑定。产品总览的云原生/AI 分工不等于本绑定均适用，未核实不承诺可绑定或生效；形态未定先读[核验插件绑定的适用网关形态](knowledge://clouds/aliyun/products/apigateway/plugin-form-selection.md)，字段、发布前置与排查见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)。
- **分组环境变量单独配置**：`ALIYUN::ApiGateway::StageConfig` 一次覆盖一个分组＋一个环境，消费已存在的 `GroupId`，不创建分组；无 `Fn::GetAtt` 返回值，栈成功或输出回显不证明运行时生效。必填、枚举、更新与生效核验见[更新分组环境变量](knowledge://clouds/aliyun/products/apigateway/update-stage-variables.md)。
- **输出归属**：实例资源与数据源合法输出集不同，`AclId` 等配置详情仅数据源可输出，`Fn::GetAtt` 取错资源类型会失败；数据源默认不刷新，需跟踪栈外最新输出时显式设 `RefreshOptions: Always`。
- **查阅顺序**：按模板实际用到的类型读对应专题，未用不读；类型已固定时按入口结论落地，形态未定才读选型专题。调用方指定逻辑 ID、参数命名、取值限制或引用写法，或遇未覆盖、截断、冲突、工具失败时读[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)；本地已覆盖所需字段时不查官方文档或 `GetResourceType`，不把 ROS 类型拼成 OpenAPI 动作。

## 关键约束

- 本入口与专题是已核实摘要，不是完整 schema；未列出字段不代表不存在，追加属性前查官方资源 schema，不得凭记忆或 API/SDK 参数推断 ROS 属性层级。
- **最小改动与字段最小化**：只改目标资源及调用方明确指定的绑定，保留其余资源、参数、输出、条件与字段值；调用方给出的逻辑 ID、输出名、参数命名、引用写法与操作数顺序原样沿用。只写必填、条件必填和调用方明确要求的字段，不补可选默认值、元数据或未要求的取值限制。
- 本页约束仅适用于上述资源类型，不据此删改其他既有资源。模板已有条件沿用已声明条件名；需新增结构、条件函数或开放交付时参考[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)与[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，字段与引用核验见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。
