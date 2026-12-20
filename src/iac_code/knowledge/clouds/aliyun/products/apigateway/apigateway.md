# API 网关（API Gateway）

阿里云 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关：前者深度整合 API 管理、流量网关与微服务网关能力，后者面向 AI 场景统一代理大模型 API 与 MCP Server（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。ROS 原生模板中，传统 API 网关（原 API 网关）的专享实例由 `ALIYUN::ApiGateway::Instance` 创建并管理生命周期，既有实例由 `DATASOURCE::ApiGateway::Instance` 只读查询；专享实例不是云原生 API 网关或 AI 网关的实例，且传统版已公告退市（2026年8月23日起停止新购）。库存、规格可售情况、权限与运行时健康须部署前经官方渠道确认。

## 核心选型

- **先定产品形态**：目标是统一代理大模型 API 或 MCP Server 时选 AI 网关，需要融合流量与微服务网关、K8s Ingress/服务发现时选云原生 API 网关（ROS 类型 `ALIYUN::APIG::Gateway`）；创建专享实例不覆盖这两类场景。仅传统 API 全生命周期托管且沿用存量传统实例体系才属专享实例，新建受停止新购约束。可检查条件、退市时间线与替代选型见[选择网关产品形态与专享实例](knowledge://clouds/aliyun/products/apigateway/instance-form-selection.md)。
- **创建还是复用**：`ALIYUN::ApiGateway::Instance` 创建并管理专享实例生命周期，但传统版已停止实例新购，新建场景先按形态专题评估云原生 API 网关；沿用存量传统体系确需新建时，先经官方渠道确认地域可售。默认按量付费；包年包月条件必填、时长联动、历史计费别名与 `DescribeZones` 可用区查询、必填属性与生命周期决策见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **保护既有实例**：迁移复用栈外既有实例或只读取其配置时，改用 `DATASOURCE::ApiGateway::Instance` 按必填且允许更新的 `InstanceId` 只读查询单个已存在实例，不接管生命周期，既有实例不受栈变更影响；切换复用目标时修改 `InstanceId`，`RefreshOptions` 只控制资源栈更新时是否重新查询、不承载实例 ID。实例 ID 来源、复用决策与更新边界见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **VPC 授权**：指定 VPC 内 ECS/SLB 后端要让专有网络 API 对外服务时声明 `ALIYUN::ApiGateway::VpcAccessConfig`；它不创建后端或网关实例，提交成功不等于绑定或生效。字段与输出边界见[配置 VPC 授权](knowledge://clouds/aliyun/products/apigateway/create-vpc-access.md)；栈外授权迁入先核对四元组与管理方式，勿把同名新建当接管，见[迁移 VPC 授权](knowledge://clouds/aliyun/products/apigateway/migrate-vpc-access.md)。
- **日志配置单独声明，迁移先核对**：创建或查询实例都不创建日志配置；ROS 交付另声明 `ALIYUN::ApiGateway::LogConfig`，字段与输出见[创建网关日志配置](knowledge://clouds/aliyun/products/apigateway/create-log-config.md)；栈外配置迁入前核对 SLS 项目与 Logstore 名称及归属，接管/导入、更新替换与删除保护未核实，见[迁移网关日志配置](knowledge://clouds/aliyun/products/apigateway/migrate-log-config.md)。
- **后端签名新建或复用**：同一模板按条件在“新建后端签名”与“复用既有签名”间选择并交付绑定时，新建、绑定与输出须用同一为真条件；新建分支声明 `ALIYUN::ApiGateway::Signature`，三项必填且名称不可更新，复用分支沿用既有 `SignatureId`，不引用本次未创建的新签名。创建侧约束与分支核验见[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)。取得签名 ID 或栈成功不是绑定生效证据，其他资源不承担签名创建或绑定。
- **签名绑定单独声明**：`ALIYUN::ApiGateway::SignatureBinding` 才承担绑定；复用既有签名时不重建以免更换密钥破坏后端校验，流控/插件绑定不能替代。无 `Fn::GetAtt` 返回值；必填输入、数量与环境、更新和输出边界见[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)。
- **流控绑定迁移与保护**：`ALIYUN::ApiGateway::TrafficControlBinding` 设置 API 用户自定义流控，一次声明覆盖同分组、单环境、最多 100 个 API；迁入栈外既有策略与绑定时复用既有 `TrafficControlId`、不默认重建策略，绑定须独立声明，策略存在不等于绑定、新增声明不等于接管既有关系。迁移保护清单、改指输入与启停条件切换、接管/重复提交/改绑/解绑的核实路径见[迁移自定义流控绑定](knowledge://clouds/aliyun/products/apigateway/migrate-traffic-control-binding.md)；字段与输出边界见[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)。
- **插件绑定单独声明**：要把插件作用到 API 的测试、预发或线上环境时，选 `ALIYUN::ApiGateway::PluginAttachment`；插件或 API 创建成功不等于已绑定。绑定条件与排查见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)，排查按该页短路径进入。
- **分组环境变量单独配置**：新建或更新 API 分组测试/预发/线上环境变量时声明 `ALIYUN::ApiGateway::StageConfig`；`GroupId`、`StageName`（仅 `TEST`/`PRE`/`RELEASE`）、`Variables`（Map，最多 50 项）均必填且允许更新，无 `Fn::GetAtt` 返回值。允许更新不等于合并/覆盖，发布前置与运行时生效官方未证实，栈成功或输出回显不证明生效；更新与核验见[更新分组环境变量](knowledge://clouds/aliyun/products/apigateway/update-stage-variables.md)。
- **输出归属与栈外变更**：实例资源与数据源的合法输出集不同，`AclId` 等配置详情仅数据源可输出，`Fn::GetAtt` 取错资源类型会失败；数据源栈更新默认不刷新，需跟踪栈外修改后的出口地址、ACL 等最新输出时显式设 `RefreshOptions` 为 `Always`。输出归属与取值语义见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **查阅顺序**：先读本入口，按模板用到的 ROS 类型只读对应专题，未用专题不读，不做全库 `grep` 或逐页浏览；专题有短路径时按其定位，只读命中小节。调用方指定逻辑 ID、参数命名、取值限制或引用写法，或遇未列出类型、未覆盖/截断、版本冲突、工具失败时，加读[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)并按小节标题只读命中部分；常规改写不先调用官方文档或 `GetResourceType`，也不要把 ROS 类型拼成 OpenAPI 动作。

## 关键约束

- 本入口与专题是已核实字段摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方资源 schema，不得凭记忆或 API/SDK 参数推断 ROS 属性层级。
- **最小改动与字段最小化**：迁移改写只改目标资源及调用方明确指定的绑定，保留模板其余资源、参数、输出与字段值；调用方给出的逻辑 ID、输出名、参数命名与引用写法原样沿用。只写必填、条件必填和调用方明确要求的字段，不补可选默认值、元数据或未要求的取值限制；必填项不因最小字段或输出取舍而删减。逐项核对按「查阅顺序」命中的核验小节执行。
- 本页约束仅适用于上述资源类型，不据此删改模板中其他既有资源。模板已有条件直接沿用已声明条件名；仅在需要新增模板结构、新写条件函数或开放交付时参考[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)与[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
