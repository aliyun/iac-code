# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关：前者深度整合 API 管理、流量网关与微服务网关能力，后者面向 AI 场景统一代理大模型 API 与 MCP Server（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。ROS 原生模板中，传统 API 网关（原 API 网关）的专享实例由 `ALIYUN::ApiGateway::Instance` 创建并管理生命周期，既有实例由 `DATASOURCE::ApiGateway::Instance` 只读查询；专享实例不是云原生 API 网关或 AI 网关的实例，且传统版已公告退市（2026年8月23日起停止新购）。库存、规格可售情况、权限与运行时健康须部署前经官方渠道确认。

## 核心选型

- **先定产品形态**：目标是统一代理大模型 API 或 MCP Server 时选 AI 网关，需要融合流量与微服务网关、K8s Ingress/服务发现时选云原生 API 网关（ROS 类型 `ALIYUN::APIG::Gateway`）；创建专享实例不覆盖这两类场景。仅传统 API 全生命周期托管且沿用存量传统实例体系才属专享实例，新建受停止新购约束。可检查条件、退市时间线与替代选型见[选择网关产品形态与专享实例](knowledge://clouds/aliyun/products/apigateway/instance-form-selection.md)。
- **创建还是复用**：`ALIYUN::ApiGateway::Instance` 创建并管理专享实例生命周期，但传统版自 2026年8月23日起已停止实例新购，新建场景先按形态专题评估云原生 API 网关；沿用存量传统体系确需新建时，先经官方渠道确认地域可售。必填属性、计费与生命周期决策见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **保护既有实例**：迁移复用栈外既有实例或只读取其配置时，改用 `DATASOURCE::ApiGateway::Instance` 按必填且允许更新的 `InstanceId` 只读查询单个已存在实例，不接管生命周期，既有实例不受栈变更影响；切换复用目标时修改 `InstanceId`，`RefreshOptions` 只控制资源栈更新时是否重新查询、不承载实例 ID。实例 ID 来源、复用决策与更新边界见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **VPC 授权只配置授权**：已有指定专有网络内的 ECS/SLB 后端并要让专有网络 API 对外服务时，声明 `ALIYUN::ApiGateway::VpcAccessConfig`；它不创建后端或网关实例，提交成功也不等于 API 已绑定或服务已生效。四项必填、后端归属、名称唯一、端口对应、更新与无输出边界见[配置 VPC 授权让专有网络 API 对外服务](knowledge://clouds/aliyun/products/apigateway/create-vpc-access.md)。
- **日志配置须单独声明**：创建实例与只读查询都不创建日志配置；用 ROS 交付日志配置时另声明 `ALIYUN::ApiGateway::LogConfig`，`SlsProject` 与 `SlsLogStore` 均为必填 String、允许更新，`Fn::GetAtt` 仅返回这两项、不能取实例等其他输出；适用形态与绑定对象官方正文未说明，不据此推断。职责区分、必填与输出边界见[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)。
- **后端签名单独创建，绑定另行核实**：需要随 ROS 栈新建后端签名时声明 `ALIYUN::ApiGateway::Signature`；`SignatureKey`、`SignatureName`、`SignatureSecret` 三项均必填，长度、起始字符与字符集约束不同；名称不允许更新，Key 与 Secret 允许更新但官方未说明是否触发替换，`Fn::GetAtt` 仅返回 `SignatureId`。签名创建成功不等于已绑定 API，实例、数据源、日志与流控资源都不承担签名创建或绑定职责。创建前自检、更新轮换与输出排查见[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)。
- **流控策略与绑定分开交付**：已有自定义流控策略要作用到分组内 API 的指定环境时，另声明 `ALIYUN::ApiGateway::TrafficControlBinding` 设置 API 用户自定义流控；策略已创建或已存在不等于绑定完成，实例、数据源与日志资源都不承担绑定职责。`ApiIds`、`GroupId`、`StageName`、`TrafficControlId` 四项均必填；数量上限、环境枚举、无 `Fn::GetAtt` 输出、待核实依赖与排查顺序见[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)。
- **插件绑定单独声明、API 须已发布**：把插件绑定到 API 的测试/预发/线上环境时声明 `ALIYUN::ApiGateway::PluginAttachment`；插件或 API 创建成功不等于已绑定，绑定或解绑前 API 须处于发布状态。`ApiId`、`PluginId`、`StageName` 三项必填 String 且均不允许更新，改绑不能原地更新。环境枚举、发布前置、改绑边界与配置排查见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)。
- **输出归属与栈外变更**：实例资源与数据源的合法输出集不同，`AclId` 等配置详情仅数据源可输出，`Fn::GetAtt` 取错资源类型会失败；数据源栈更新默认不刷新，需跟踪栈外修改后的出口地址、ACL 等最新输出时显式设 `RefreshOptions` 为 `Always`。归属对比、取值语义与取舍只在[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)展开。
- **计费与可用区**：默认按量付费；包年包月的条件必填、时长联动、历史计费别名与 `DescribeZones` 可用区查询见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **查阅顺序**：按场景只读对应专题：只读复用→[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)，日志配置→[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)，流控绑定→[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)，插件绑定→[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)，后端签名或密钥轮换→[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)，VPC 授权→[配置 VPC 授权让专有网络 API 对外服务](knowledge://clouds/aliyun/products/apigateway/create-vpc-access.md)。调用方指定逻辑 ID、参数命名或引用写法时加读[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)；常规改写先读入口与对应专题，不先调用官方文档或 `GetResourceType`，也不要把 ROS 类型拼成 OpenAPI 动作；未覆盖、被截断、版本冲突或工具失败时按该页处置。

## 关键约束

- 本入口与专题是已核实字段摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方资源 schema，不得凭记忆或 API/SDK 参数推断 ROS 属性层级。
- **最小改动与字段最小化**：迁移改写只改目标资源及调用方明确指定的绑定，保留模板其余资源、参数、输出与字段值；调用方给出的逻辑 ID、输出名、参数命名与引用写法原样沿用。只写必填、条件必填和调用方明确要求的字段，不补可选默认值或说明类元数据；必填项不因最小字段或输出取舍而删减。逻辑 ID 与类型名段区分、入参命名与类型映射、`AllowedValues`/`Default` 取舍等逐项核对见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。
- 本页约束仅适用于上述资源类型，不据此删改模板中其他既有资源。模板已有条件直接沿用已声明条件名；仅在需要新增模板结构、新写条件函数或开放交付时参考[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)与[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
