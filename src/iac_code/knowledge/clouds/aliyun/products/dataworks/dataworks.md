# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，覆盖数据集成、大数据与 AI 一体化开发、数据分析和主动数据资产治理。完整能力见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)，平台选型见[平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)。

## 先判诉求与归属，再取页

按序判定，命中即停、按直链取页；不逐页通读，不检索或枚举目录，不原样重试或删栈重建：

1. **先判存在性与归属**：目标资源不存在（未上线草稿、从未部署的旧模板改写、栈本次新增），或调用方明确由栈新建/配置且未要求纳管既有资源 → 新建路径，直读下方类型结论直接成稿，不读迁移与排查，也不为确认类型名再 grep、检索或列目录；产品侧已有同类资源不构成迁移理由，勿据此改为仅引用既有标识。
2. **既有资源入栈、改绑、要求纳管或归属不明** → 先读对应决策，不先读通用创建说明：绑定直达[既有绑定迁移决策](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md#既有绑定迁移决策)，空间见[既有工作空间一次决策](#既有工作空间一次决策)，路由见[既有网络路由一次决策](#既有网络路由一次决策)。
3. **有报错才按阶段分流**：创建未提交的字段、参数类型、引用或输出报错 → 读对应创建或关联专题修正后重校验提交。空间阶段或结果不明、明确失败、创建后漂移或栈更新报错 → 先读空间排查专题分流（只覆盖 Project）；关联报错或结果不明读[绑定提交排查](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation-troubleshooting.md)；本栈路由栈更新失败读路由变更排查专题。
4. **最后才查现值**：无报错的纯新建不查现值；现值核对用于结果不明、明确失败、配置漂移与既有绑定入栈或改绑。

## 既有空间与资源组绑定一次决策

产品侧已有绑定、纳管或改绑：按上方直链读迁移决策；先分配置入栈与改绑，再核对整数型空间 ID、字符串型资源组唯一标识、产品侧绑定与归属证据、接管能力。能力未核实不承诺接管，改绑走新建、不原地更新，验收看产品侧绑定现状、不只凭栈输出。

## 资源选型与关键约束

三类型用途、必填属性、类型与返回值已按官方定义核实；检索不可用不等于不受支持，勿反复重试。字段未覆盖、非默认形态或校验失败时查官方定义与当前 schema；摘录取值是常见示例，非白名单。

- `ALIYUN::DataWorks::Project`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)）创建并管理本栈工作空间，不是只读查询、不接管既有空间；常规创建仅 `ProjectIdentifier` 必填，除 `Tags` 外属性不可栈更新；未定模式先定稿：需开发/生产隔离或发布管控选 `3`，否则默认 `2`，见[模式选型](knowledge://clouds/aliyun/products/dataworks/workspace-mode.md)。空间 ID 用 `Fn::GetAtt` 读取 `Id`；字段与输出见[创建工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)，排查见[空间排查](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)。
- `ALIYUN::DataWorks::ResourceGroupRelation`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)）把资源组绑定到工作空间，创建型、非只读查询，不创建空间或资源组，双方须已存在或同栈先建；仅路由或无绑定需求不补建。官方属性表只有 `ProjectId`（Integer，参数 `Number`）与 `ResourceGroupId`（String）两项，均必填、不可更新，无其他可选属性；参数必填即不设 `Default`，调用方写明“必填”也不写 `Required` 字段。`Fn::GetAtt` 无返回值，不作下游 ID 来源。**纯新建且调用方已给定输入、类型、命名与引用规则时，本条即全部事实，直接成稿**；输出按调用方指定，要求直接引用资源逻辑 ID 时写 `Ref`，不必查证语义或另读专题。字段细节与同栈引用读[关联专题](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)；提交后报错或结果不明读[绑定提交排查](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation-troubleshooting.md)，先按栈事件判阶段，勿凭无 `Fn::GetAtt` 或 `Ref` 回显定绑定。
- `ALIYUN::DataWorks::Route`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)）为 DataWorks 网络资源配置目的路由，不是通用 VPC 路由表；必填 `DestinationCidr`（string）与 `NetworkId`（integer），依赖已确认的网络资源 ID，路由 ID 用 `Fn::GetAtt` 读取创建返回的 `RouteId`。创建型资源，复用网络 ID 仍是新建路由，不接管既有路由。新建与条件生效核对见[创建网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)，既有路由迁入见[迁移既有网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)，栈内变更失败见[路由变更排查](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
- Project 与 Route 无直接属性关联：不为 Route 虚构 `ProjectId`，不把 Project 输出当 `NetworkId`；空间与资源组的绑定由独立关联承载。仅真实顺序需求且引用不足时用显式依赖。

## 取页深度

- 调用方已给定逻辑 ID、参数名、类型、取值、引用目标或命名/必填/取值/引用规则（含仅改接输入、复用已声明条件并保留其余字段；复用既有条件名不算自拟）时，按上方新建分支直接成稿；解析、约束校验与写后回读照做。空间 ID 来自调用方参数或已确认外部整数 ID、栈内不建 Project 时同样适用。给定的逻辑 ID、参数名、输出名与引用目标优先于本目录示例与共享默认，不按类型语义改名，不补未要求字段；命名规则已给定时逐字沿用。
- 未给定约束、字段未覆盖或同栈新建空间时，只读对应创建专题或关联定稿节。
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)按技能流程读取，不替代本页产品结论，也不用于复核本类型字段；仅自拟元数据/条件、未覆盖语法或校验失败时再读[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，不可读时改用专题已链接的官方 ROS 参数与条件语法页，不据样例推断。

## 既有工作空间一次决策

按“空间是否已存在 → 归属是否本栈 → 除 `Tags` 外配置是否一致”一次判定：不存在走新建；归属不明或外部管理仅引用已确认标识或 ID，一致也不纳管；已属本栈且一致维持现状，仅 `Tags` 差异按[标签变更判定](knowledge://clouds/aliyun/products/dataworks/create-workspace.md#标签变更判定)先核现值并审更改集，其余差异不能靠更新栈对齐。分支与接管、保护核实见[迁移既有工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。

## 既有网络路由一次决策

按“路由是否已存在 → 归属是否本栈 → `NetworkId` 与 `DwResourceGroupId` 是否一致”一次判定：不存在走新建；归属不明或外部管理保留栈外、仅引用已确认标识，一致也不纳管；已属本栈且一致维持现状，仅 `DestinationCidr` 差异可按更新处理，归属差异不可更新，只能保留、仅引用或经业务确认接受新 `RouteId` 与下游改绑后新建。只读查询、导入与删除保护能力未核实。分支见[迁移既有网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)。
