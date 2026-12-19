# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关：前者深度整合 API 管理、流量网关与微服务网关能力，后者面向 AI 场景统一代理大模型 API 与 MCP Server（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。ROS 原生模板中，传统 API 网关（原 API 网关）的专享实例由 `ALIYUN::ApiGateway::Instance` 创建并管理生命周期，既有实例由 `DATASOURCE::ApiGateway::Instance` 只读查询；专享实例不是云原生 API 网关或 AI 网关的实例，且传统版已公告退市（2026年8月23日起停止新购）。库存、规格可售情况、权限与运行时健康须部署前经官方渠道确认。

## 核心选型

- **先定产品形态**：目标是统一代理大模型 API 或 MCP Server 时选 AI 网关，需要融合流量与微服务网关、K8s Ingress/服务发现时选云原生 API 网关（ROS 类型 `ALIYUN::APIG::Gateway`）；创建专享实例不覆盖这两类场景。仅传统 API 全生命周期托管且沿用存量传统实例体系才属专享实例，新建受停止新购约束。可检查条件、退市时间线与替代选型见[选择网关产品形态与专享实例](knowledge://clouds/aliyun/products/apigateway/instance-form-selection.md)。
- **创建还是复用**：`ALIYUN::ApiGateway::Instance` 创建并管理专享实例生命周期，但传统版自 2026年8月23日起已停止实例新购，新建场景先按形态专题评估云原生 API 网关；沿用存量传统体系确需新建时，先经官方渠道确认地域可售。必填属性、计费与生命周期决策见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **保护既有实例**：迁移复用栈外既有实例或只读取其配置时，改用 `DATASOURCE::ApiGateway::Instance` 按必填且允许更新的 `InstanceId` 只读查询单个已存在实例，不接管生命周期，既有实例不受栈变更影响；切换复用目标时修改 `InstanceId`，`RefreshOptions` 只控制资源栈更新时是否重新查询、不承载实例 ID。实例 ID 来源、复用决策与更新边界见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **日志配置须单独声明**：创建实例与只读查询都不创建日志配置；用 ROS 交付日志配置时另声明 `ALIYUN::ApiGateway::LogConfig`，`SlsProject` 与 `SlsLogStore` 均为必填 String、允许更新，`Fn::GetAtt` 仅返回这两项、不能取实例等其他输出；适用形态与绑定对象官方正文未说明，不据此推断。职责区分、必填与输出边界见[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)。
- **流控策略与绑定分开交付**：已有自定义流控策略要作用到分组内 API 的指定环境时，另声明 `ALIYUN::ApiGateway::TrafficControlBinding` 设置 API 用户自定义流控；策略已创建或已存在不等于绑定完成，实例、数据源与日志资源都不承担绑定职责。`ApiIds`、`GroupId`、`StageName`、`TrafficControlId` 四项均必填；数量上限、环境枚举、无 `Fn::GetAtt` 输出、待核实依赖与排查顺序见[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)。
- **输出归属与栈外变更**：实例资源与数据源的合法输出集不同，`AclId` 等配置详情仅数据源可输出，`Fn::GetAtt` 取错资源类型会失败；数据源栈更新默认不刷新，需跟踪栈外修改后的出口地址、ACL 等最新输出时显式设 `RefreshOptions` 为 `Always`。归属对比、取值语义与取舍只在[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)展开。
- **计费与可用区**：默认按量付费；包年包月的条件必填、时长联动、历史计费别名与 `DescribeZones` 可用区查询见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **查阅顺序**：产品问题先按上述链接定位，不必跨目录检索；只读复用场景通常只需本入口与查询专题，日志配置场景通常只需本入口与[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)，流控绑定场景通常只需本入口与[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)；生成或改写模板且调用方给出逻辑 ID、参数命名或引用写法约束时，加读[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。专题已标注按官方正文核实的字段可直接采用、无需联网复核；字段未覆盖、被截断、版本冲突或工具失败时同样按该页处置。

## 关键约束

- 本入口与专题是已核实字段摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方资源 schema，不得凭记忆或 API/SDK 参数推断 ROS 属性层级。
- **最小改动与字段最小化**：迁移改写只改目标资源及调用方明确指定的绑定，保留模板其余资源、参数、输出与字段值；调用方明确给出的资源逻辑 ID 与输出名原样沿用，不改用资源类型名或示例名——「A 对应某产品的 T」句式中，「对应」前的 A 才是资源逻辑 ID，句尾 T（`Instance`、`LogConfig` 等）只是类型名段，且只指定 Instance 类型不指定产品形态；把 T 当逻辑 ID 会生成一组可解析且互相自洽的键名、参数名与引用，离线校验查不出。未单独命名的入参按调用方命名规则生成，「按逻辑 ID 拼接属性原名命名」指 A 与属性原名相连，不是裸属性名，也不用类型名当前缀（逐项核对见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)）。属性与参数只写必填、条件必填和调用方明确要求的字段，不自行补可选默认值，不给 `Parameters`/`Outputs` 自行添加 `Label`、`Description` 等说明类元数据，也不因产品属性存在枚举就为参数添加 `AllowedValues`——仅当调用方对该参数明确列出取值限制时才写入；「无默认值的必填参数」靠省略 `Default` 表达，`Required` 仅影响控制台前端显示、不参与校验，最小字段约束下不自行添加（枚举与 `Required` 的核对见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)）。通用页的控制台体验建议（含输出 Label）仅适用开放交付，与调用方保留或最小字段约束冲突时以调用方要求为准。
- 本页约束仅适用于上述资源类型，不据此删改模板中其他既有资源。模板已有条件直接沿用已声明条件名；仅在需要新增模板结构、新写条件函数或开放交付时参考[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)与[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
