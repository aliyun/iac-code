# 云监控（CloudMonitor）

云监控（CloudMonitor，产品代号 CMS）用于监控阿里云资源和互联网应用（[什么是云监控](https://help.aliyun.com/zh/cms/cloudmonitor-1-0/product-overview/what-is-cloudmonitor)）。在 ROS 中，本产品相关资源覆盖自定义监控指标命名空间、报警联系人与规则通知目标、服务可观测性。本页只给出选型与跨资源判断；字段约束、依赖写法和易错边界在同目录专题中按需阅读。通用模板结构、函数与 Outputs 写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 按业务目标选择资源

- **存储自定义监控数据**：用 `ALIYUN::CMS::Namespace` 创建指标命名空间（指标仓库）。创建前确认云上是否已有可复用仓库，并规划名称与数据保留时长；命名模式、规格时长和更新限制见[创建与查询指标命名空间](knowledge://clouds/aliyun/products/cms/namespace.md)。
- **读取已有指标仓库**：用 `DATASOURCE::CMS::Namespace` 按名称查询。它是只读数据源，不创建、不修改、不管理命名空间；查询目标必须实际存在。复用已有仓库与同栈先创建后查询的依赖写法见[创建与查询指标命名空间](knowledge://clouds/aliyun/products/cms/namespace.md)。
- **接收报警通知**：用 `ALIYUN::CMS::Contact` 创建报警联系人。名称、描述与通知渠道均必填，部分渠道须先激活；渠道子键、命名规则和参数承载见[配置报警联系人与规则通知目标](knowledge://clouds/aliyun/products/cms/alert-notification.md)。
- **转发已有报警规则的通知**：用 `ALIYUN::CMS::MetricRuleTargets` 为指定规则绑定通知目标。它依赖实际存在的报警规则 ID，不创建报警规则本身；目标项结构、项数限制与输出见[配置报警联系人与规则通知目标](knowledge://clouds/aliyun/products/cms/alert-notification.md)。
- **开通服务可观测性**：用 `ALIYUN::CMS2::ServiceObservability` 创建服务可观测性实例。类型与工作空间均必填且不允许原地更新；类型前缀是 `CMS2`，不得写成 `ALIYUN::CMS::ServiceObservability`。前提与易错边界见[开通服务可观测性（CMS2）](knowledge://clouds/aliyun/products/cms/service-observability.md)。
- **仅在特定环境创建或导出**：上述资源与数据源都可用 ROS `Conditions` 与资源/输出上的 `Condition` 控制是否创建与导出；条件不豁免必填属性。见[按环境条件选择资源与输出](knowledge://clouds/aliyun/products/cms/conditional-deployment.md)。

## 关键操作判断

- **复用还是同栈创建**：数据源只查询，不会补齐缺失目标。同栈先创建后查询时，用内在引用建立依赖；无内在引用时用 `DependsOn` 显式声明，否则查询可能先于创建执行。具体写法见命名空间专题。
- **约束按资源各自适用**：`CMS` 与 `CMS2` 是不同资源类型前缀；命名模式、枚举、必填性和字段名不得跨资源类推。联系人的描述字段是 `Describe`，命名空间的描述字段是 `Description`，二者必填性也不同。
- **不可更新属性先评估替换**：官方标注「允许更新：否」的属性不能原地调整；变更名称、类型或绑定目标前评估资源替换影响。可更新属性与变更边界见各专题。
- **修改既有模板时保留非目标资源**：本页约束只适用于对应资源类型，不据此删除或改写其他资源；具体场景的选择不得推广为产品全局限制。

## 未核实细节的查询入口

专题未覆盖的属性、取值语义或嵌套结构，用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")` 查询目标资源 schema，或用 `aliyun_doc_search` 检索官方文档（ROS 传 `category_id=28850`），也可查各专题所附官方资源文档。不得凭字段名或 API/SDK 参数推断 ROS 属性层级；无法确认时如实说明，不臆造取值。
