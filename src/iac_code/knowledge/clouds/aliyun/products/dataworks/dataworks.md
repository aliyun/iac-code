# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，覆盖数据集成、大数据与 AI 一体化开发、数据分析和主动数据资产治理。完整能力见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)，平台选型见[DataWorks 平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)。

## 资源选型与关系

- `ALIYUN::DataWorks::Project`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)）创建并管理本栈工作空间，不是只读查询，也不接管既有空间；常规创建仅 `ProjectIdentifier` 必填，除 `Tags` 外的可写属性不允许栈更新，配置须创建前定稿。工作空间 ID 用 `Fn::GetAtt` 读取创建返回的 `Id`；字段约束、参数类型、引用绑定与输出名差异见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)，创建或更新报错、结果不明或配置漂移按失败阶段分流见[排查 DataWorks 工作空间创建与配置失败](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)。
- `ALIYUN::DataWorks::ResourceGroupRelation`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)）把资源组绑定到工作空间，创建型、非只读查询，不创建空间或资源组；需绑定时选独立关联，仅路由或无关联需求不补建。两项必填输入均不可更新、`Fn::GetAtt` 无返回值，创建前定稿、不作下游 ID 来源；输入类型与同名 `ResourceGroupId` 语义见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。
- `ALIYUN::DataWorks::Route`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)）为 DataWorks 网络资源配置目的路由，不是通用 VPC 路由表；必填 `DestinationCidr`（string）与 `NetworkId`（integer），依赖已确认的网络资源 ID，路由 ID 用 `Fn::GetAtt` 读取创建返回的 `RouteId`。它是创建型资源，复用网络 ID 仍是新建路由，不接管既有路由。新建与条件生效核对见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)，既有路由迁入见[迁移既有 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)，栈内变更失败见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
- Project 与 Route 无直接属性关联：不为 Route 虚构 `ProjectId`，不把 Project 输出当 `NetworkId`；空间与资源组的绑定由独立关联承载，不是二者属性。仅真实顺序需求且引用不足时用显式依赖。

## 查页顺序与重试边界

按存在性与失败阶段选页，不逐页通读，也不先原样重试或删栈重建；入口已直链所需专题，按链接直取，不再检索知识库或枚举目录：

- 目标资源不存在（未上线草稿、从未部署的旧模板改写、栈本次新增），或调用方明确由栈新建/配置且未要求纳管既有资源：只读对应创建或关联专题，不读迁移与排查。空间 ID 由调用方参数或已确认外部整数 ID 提供、栈内不建 Project 时只读关联专题；同栈新建空间才先读创建专题核对 `Id` 与整数约束。产品侧已有同类资源不构成迁移理由，不据此改为仅引用既有标识。
- 创建期字段、参数类型、引用绑定或输出取值报错，且能确认创建尚未提交：读对应创建或关联专题修正字段后重新校验提交。
- 工作空间失败阶段不明、结果不明或明确失败，或创建成功后配置漂移、栈更新报错：先读空间排查专题按失败阶段分流，再按分支取创建或迁移专题；该页只覆盖 Project。关联报错或阶段不明：读关联专题，不走空间排查分流。
- 调用方要求纳管或移动既有资源，或目标存在性与归属无法确认：工作空间与路由读各自迁移专题；关联入栈、改绑与纳管读关联专题的既有绑定迁移决策。本栈路由的栈更新失败读路由变更排查专题。
- 调用方模板已给出结构、参数与条件，仅解析类型、改接输入或复用条件并保留其余字段时，沿用原写法、不必另读共享页；解析与约束校验照做。需新写结构、参数元数据或条件或校验失败时再读[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；共享页不可读时改用专题已链接的官方 ROS 参数与条件语法页，不据样例推断。共享默认与调用方约束冲突时以调用方为准。
- 无报错的纯新建任务不必查产品侧现值；核对现值用于结果不明、明确失败、配置漂移与既有绑定入栈或改绑。

字段与标识的核对边界：

- 本目录三类型的用途、必填属性、类型与返回值已按官方资源定义核实（含空间 ID 输出名取舍与关联无返回值），常规创建与关联直接可用，不必重复 `GetResourceType`、文档搜索或抓取，但仍须模板解析与约束校验。仅字段未覆盖、非默认部署形态或校验失败时查官方定义与当前 schema，不按 API 参数名推断 ROS 层级；摘录取值仅作常见示例，非完整枚举或白名单。
- 元数据查询或文档检索临时不可用不等于类型或属性不受支持，勿反复重试；未覆盖项查官方定义。
- 调用方给定的逻辑 ID、参数名、输出名与引用目标优先于本目录示例，不按类型语义改名；输出的资源名与属性名核对见对应创建专题。

## 既有工作空间一次决策

按“目标空间是否已存在 → 归属是否本栈 → 除 `Tags` 外配置是否一致”一次判定：不存在走新建，旧模板改写或新增空间都无需迁移盘点；已存在但归属不明或外部管理，默认仅引用已确认标识或 ID，即使配置完全一致也不纳管；已属本栈且一致维持现状，仅 `Tags` 差异先核对列表更新语义，其余差异不能靠更新栈对齐，只能保留、仅引用或经业务确认新建。`ProtectedMode` 等只是创建返回的只读输出，不是栈删除保护或资源删除策略。盘点、接管与保护核实见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。

## 既有网络路由一次决策

按“目标路由是否已存在 → 归属是否本栈 → `NetworkId` 与 `DwResourceGroupId` 归属是否一致”一次判定：不存在走新建；已存在但归属不明或外部管理，默认保留栈外、仅引用已确认标识，即使归属一致也不纳管，不承诺导入或改绑；已属本栈且归属一致维持现状，仅 `DestinationCidr` 差异可按更新处理，归属差异不允许更新、不能靠更新栈对齐，只能保留、仅引用，或经业务确认接受新 `RouteId` 与下游改绑后新建。Route 的只读查询、导入与删除保护能力未核实，不虚构。盘点与分支细节见[迁移既有 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)。

## 既有空间与资源组绑定一次决策

先区分配置入栈与改绑两类诉求：改绑不能靠更新既有关联实现，须创建前定稿新绑定对并先评估旧关联处置；关联为创建型资源，是否接管既有绑定、对已绑定组合重复声明的结果及删栈是否解绑均未核实，操作前先查当前官方定义并核对产品侧实际绑定与归属，不据假设删除或重建既有资源；迁移验收以产品侧绑定现状为准，不用栈输出。见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。
