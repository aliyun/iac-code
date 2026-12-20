# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，覆盖数据集成、大数据与 AI 一体化开发、数据分析、主动数据资产治理与权限管控，见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)；选型见[平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)。

## 先判诉求与归属，再取页

按序判定，命中即停、按直链取页；指定类型时先在下方选型命中，不先读索引。已有结论时不再 grep/列目录，也不原样重试或删栈重建：

1. **先判存在性与归属**：资源不存在（未上线草稿、未部署旧模板、栈本次新增），或调用方明确由栈新建/配置且未要求纳管既有 → 按下方类型结论成稿，不读迁移与排查，不为确认类型名再检索或列目录；产品侧已有同类资源不构成迁移理由。
2. **既有资源入栈、改绑、纳管或归属不明** → 先读对应决策，不先读通用创建说明：绑定直达[既有绑定迁移决策](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md#既有绑定迁移决策)，空间见[既有工作空间一次决策](#既有工作空间一次决策)，路由见[既有网络路由一次决策](#既有网络路由一次决策)，成员授权、既有成员入栈或成员验收见[成员授权一次决策](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization.md#成员授权一次决策)。
3. **有报错才按阶段分流**：创建未提交的字段、参数或引用报错 → 读对应专题修正后重校验。空间结果不明、明确失败、漂移或栈更新报错 → 先读空间排查专题（只覆盖 Project）；关联报错或结果不明读[绑定提交排查](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation-troubleshooting.md)；路由栈更新失败读路由变更排查专题。
4. **最后才查现值**：无报错的纯新建不查现值；现值核对用于结果不明、明确失败、漂移与既有绑定入栈或改绑。

## 既有空间与资源组绑定一次决策

产品侧已有绑定、纳管或改绑：按上方直链读迁移决策；先分配置入栈与改绑，再核对整数空间 ID、字符串资源组标识、绑定与归属证据、接管能力。能力未核实不承诺接管，改绑走新建不原地更新，验收看产品侧绑定现状、不只凭栈输出。

## 资源选型与关键约束

四类型选型与关键边界已按官方资料核实；检索不可用不等于不受支持，勿反复重试。字段未覆盖、非默认形态或校验失败时查当前 schema；摘录取值是常见示例，非白名单。

- `ALIYUN::DataWorks::Project`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)）创建并管理本栈工作空间，不是只读查询、不接管既有空间；常规创建仅 `ProjectIdentifier` 必填，除 `Tags` 外属性不可栈更新；需开发/生产隔离或发布管控选 `3`，否则默认 `2`，见[模式选型](knowledge://clouds/aliyun/products/dataworks/workspace-mode.md)。空间 ID 用 `Fn::GetAtt` 读 `Id`，详见[创建工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)与[空间排查](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)。
- `ALIYUN::DataWorks::ProjectMember`（[官方资源属性摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)）仅当为既有空间的既有租户成员配置空间角色且 DataWorks 基础版及以上时选用；不创建空间、RAM 用户或租户身份。见[成员授权](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization.md#成员授权一次决策)，边界仅验收、归属或冲突时读[边界](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization-boundaries.md)。
- `ALIYUN::DataWorks::ResourceGroupRelation`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)）把已确认资源组绑定到已存在或同栈新建的工作空间，创建型、非只读，不创建双方；仅路由或无绑定需求不补建。属性仅 `ProjectId`（Integer，参数 `Number`）与 `ResourceGroupId`（String），均必填、不可更新；`Fn::GetAtt` 无返回值，不作下游 ID 来源。纯新建且调用方已给定输入、类型、命名与引用规则时，本条即全部事实；输出按调用方指定。字段细节与同栈引用见[关联专题](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)；报错或结果不明读[绑定提交排查](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation-troubleshooting.md)。
- `ALIYUN::DataWorks::Route`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)）为 DataWorks 网络资源配置目的路由，不是通用 VPC 路由表；必填 `DestinationCidr`（string）与 `NetworkId`（integer），依赖已确认的网络资源 ID，路由 ID 用 `Fn::GetAtt` 读创建返回的 `RouteId`。复用网络 ID 仍是新建路由，不接管既有路由。新建见[创建网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)，既有路由迁入见[迁移既有网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)，栈内变更失败见[路由变更排查](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
- Project 与 Route 无直接属性关联：不为 Route 虚构 `ProjectId`，不把 Project 输出当 `NetworkId`；绑定与成员授权各由独立资源承载。仅真实顺序需求且引用不足时用显式依赖。

## 取页深度

- 调用方已给定逻辑 ID、参数名、类型、取值、引用目标或命名/必填/引用规则，或完整模板结构/条件/输出约束时，按直链专题定稿后直接成稿；解析、校验与回读照做。给定名称与引用优先于示例与共享默认，不按语义改名、不补未要求字段；命名规则给定时逐字沿用。
- 入口或专题已给出选型、必填字段与返回属性时，不再 grep/列目录、边界页或通用模板页；未给定约束、字段未覆盖或同栈新建空间时，只读对应创建专题或关联定稿节。
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)仅在自拟模板结构、通用语法未覆盖或校验失败时读取，不替代本页结论、不用于复核字段；需要参数细节再读[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，不可读时改用专题已链接官方语法页，不据样例推断。

## 既有工作空间一次决策

按“空间是否已存在 → 归属是否本栈 → 除 `Tags` 外配置是否一致”一次判定：不存在走新建；归属不明或外部管理仅引用已确认标识或 ID，一致也不纳管；已属本栈且一致维持现状，仅 `Tags` 差异按[标签变更判定](knowledge://clouds/aliyun/products/dataworks/create-workspace.md#标签变更判定)先核现值并审更改集，其余差异不能靠更新栈对齐。分支与接管核实见[迁移既有工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。

## 既有网络路由一次决策

按“路由是否已存在 → 归属是否本栈 → `NetworkId` 与 `DwResourceGroupId` 是否一致”一次判定：不存在走新建；归属不明或外部管理保留栈外、仅引用已确认标识，一致也不纳管；已属本栈且一致维持现状，仅 `DestinationCidr` 差异可按更新处理，归属差异不可更新，只能保留、仅引用或经业务确认接受新 `RouteId` 与下游改绑后新建。只读查询、导入与删除保护能力未核实。分支见[迁移既有网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)。
