# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，覆盖数据集成、大数据与 AI 一体化开发、数据分析和主动数据资产治理。完整能力见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)，平台选型见[DataWorks 平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)。

## 资源选型与关系

- `ALIYUN::DataWorks::Project`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)）创建并管理本栈工作空间，不是只读查询，也不接管既有空间；常规创建仅 `ProjectIdentifier` 必填，除 `Tags` 外的可写属性不允许栈更新，配置须创建前定稿。工作空间 ID 用 `Fn::GetAtt` 读取创建返回的 `Id`；字段约束、参数类型、引用绑定与输出名差异见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)，创建或更新报错、结果不明或配置漂移按失败阶段分流见[排查 DataWorks 工作空间创建与配置失败](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)。
- `ALIYUN::DataWorks::ResourceGroupRelation`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)）由栈声明工作空间与资源组的绑定关系，不是只读查询，也不创建空间或资源组，依赖已确认的工作空间 ID 与资源组唯一标识。需要建立关联时选用独立关联，仅配置路由或无关联需求时不补建。两项必填输入均不允许更新、`Fn::GetAtt` 无返回值：绑定双方创建前定稿，关联不作下游 ID 来源。适用场景、输入类型与创建前确认、同名 `ResourceGroupId` 的语义差异见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。
- `ALIYUN::DataWorks::Route`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)）为 DataWorks 网络资源配置目的路由，不是通用 VPC 路由表；必填 `DestinationCidr`（string）与 `NetworkId`（integer），依赖已确认的网络资源 ID，路由 ID 用 `Fn::GetAtt` 读取创建返回的 `RouteId`。它是创建型资源，复用网络 ID 仍是新建路由，不接管既有路由。新建见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)，既有路由迁入见[迁移既有 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)，栈内变更失败见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
- Project 与 Route 无直接属性关联：不为 Route 虚构 `ProjectId`，不把 Project 输出当 `NetworkId`；空间与资源组的绑定由独立关联承载，不是二者属性。仅真实顺序需求且引用不足时用显式依赖。

## 查页顺序与重试边界

按存在性与失败阶段选页，不逐页通读，也不先原样重试或删栈重建：

- 目标资源确实不存在（未上线草稿、从未部署的旧模板改写、栈本次新增），或调用方明确由栈新建/配置且未要求纳管既有资源：只读对应创建或关联专题，不读迁移与排查；同栈新建空间首次关联先读创建专题核对 `Id` 与整数约束，再读关联专题。产品侧已有同类资源不构成迁移理由，不据此改为仅引用既有标识。
- 创建期字段、参数类型、引用绑定或输出取值报错，且能确认创建尚未提交：读对应创建或关联专题修正字段后重新校验提交。
- 工作空间失败阶段不明、结果不明或明确失败，或创建成功后配置漂移、栈更新报错：先读[排查 DataWorks 工作空间创建与配置失败](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)按失败阶段分流，再按分支取创建或迁移专题；该页只覆盖 Project。关联报错或阶段不明、栈更新改绑或取关联输出：直接读关联专题（不可更新、无返回），不走空间排查分流。
- 调用方要求纳管或移动既有资源，或目标存在性与归属无法确认：工作空间与路由读各自迁移专题；关联纳管路径未核实，先读关联专题。本栈路由的栈更新失败读[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
- 单资源任务不必打开无关资源专题；本目录专题均已在入口列出，按链接直接读取，不必枚举目录或检索同类页面。
- 通用 ROS 模板结构、引用函数与参数元数据不在本产品页展开：读[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，共享页不可读时改用专题已链接的官方 ROS 参数与条件语法页，不必枚举知识库或读样例模板推断本产品字段；共享规范的通用默认做法与调用方明确约束冲突时，以调用方约束为准。
- 无报错的新建任务不必查询产品侧现值；核对现值只用于结果不明、明确失败或配置漂移。

字段与标识的核对边界：

- 本目录三类型的用途、必填属性、属性类型与返回值清单已按官方资源定义核实（含工作空间 ID 输出名取舍与关联无返回值），常规创建与关联可直接用，不必为确认重复调用 `GetResourceType`、文档搜索（`aliyun_doc_search`）或网页抓取；字段已核实不免除模板自身的解析与约束校验。仅类型或字段未覆盖、采用非默认部署形态或校验失败时查官方资源定义与当前 schema，不按 API 参数名推断 ROS 层级；摘录取值仅作常见示例，不是完整枚举或校验白名单。
- 元数据查询或文档检索临时不可用（如域名解析失败）不等于类型或属性不受支持，不必反复重试：已核实字段以本目录结论为准，未覆盖项查官方资源定义页。
- 调用方明确给定的资源逻辑 ID、参数名、输出名与引用目标优先于本目录示例，不得按类型语义改名；输出读取创建返回属性时资源名与属性名的核对见对应创建专题。

## 既有工作空间一次决策

按“目标空间是否已存在 → 归属是否本栈 → 除 `Tags` 外配置是否一致”一次判定：不存在走新建，旧模板改写或新增空间都无需迁移盘点；已存在但归属不明或外部管理，默认仅引用已确认标识或 ID，即使配置完全一致也不纳管；已属本栈且一致维持现状，仅 `Tags` 差异先核对列表更新语义，其余差异不能靠更新栈对齐，只能保留、仅引用或经业务确认新建。`ProtectedMode` 等只是创建返回的只读输出，不是栈删除保护或资源删除策略。盘点、接管与保护核实见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。

## 既有网络路由一次决策

按“目标路由是否已存在 → 归属是否本栈 → `NetworkId` 与 `DwResourceGroupId` 归属是否一致”一次判定：不存在走新建，复用已有网络 ID 也只是新建路由；已存在但归属不明或外部管理，默认保留栈外、仅引用已确认标识，即使归属一致也不纳管，不承诺导入或改绑；已属本栈且归属一致维持现状，仅 `DestinationCidr` 差异可按更新处理，归属差异不允许更新、不能靠更新栈对齐，只能保留、仅引用，或经业务确认接受新 `RouteId` 与下游改绑后新建。`RouteId` 等只读输出不是删除保护；Route 的只读查询、导入与删除保护能力未核实，不虚构。盘点与分支细节见[迁移既有 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)。
