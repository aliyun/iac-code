# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，覆盖数据集成、大数据与 AI 开发、数据分析、资产治理与权限管控，见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)；选型见[平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)。

## 先判诉求与归属

按序判定，命中即停：

1. 资源不存在、未部署草稿或栈本次新增，且调用方要求新建/配置 → 按类型结论处理，不读迁移与排查；已有同类资源不构成迁移理由。
2. 既有资源入栈、改绑、纳管或归属不明 → 绑定读[既有绑定迁移决策](knowledge://clouds/aliyun/products/dataworks/migrate-resource-group-relation.md)，空间读[既有工作空间一次决策](#既有工作空间一次决策)，路由读[既有网络路由一次决策](#既有网络路由一次决策)，成员授权读[成员授权一次决策](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization.md)。
3. 创建前字段、参数或引用报错 → 读对应专题修正后重校验，通用资源组先读[创建 DataWorks 通用资源组](knowledge://clouds/aliyun/products/dataworks/create-resource-group.md)。空间结果不明、失败、漂移或更新报错读空间排查；关联报错读[绑定提交排查](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation-troubleshooting.md)；路由更新失败读路由变更排查。
4. 纯新建不查现值；现值核对仅用于结果不明、明确失败、漂移与既有绑定入栈或改绑。

## 既有空间与资源组绑定一次决策

产品侧已有绑定、纳管或改绑：读迁移决策，区分配置入栈与改绑；能力未核实不承诺接管，改绑走新建，验收看产品侧现状。

## 资源选型与关键约束

五类型字段约束以各自官方定义为准；摘录取值是常见示例、非白名单，未覆盖或非默认形态先查当前 schema。

- `ALIYUN::DataWorks::Project`（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)）创建并管理本栈工作空间，不接管既有空间；常规仅 `ProjectIdentifier` 必填，除 `Tags` 外不可栈更新；开发/生产隔离或发布管控选 `3`，否则默认 `2`，空间 ID 用 `Fn::GetAtt` 读 `Id`。详见[模式选型](knowledge://clouds/aliyun/products/dataworks/workspace-mode.md)、[创建工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)与[空间排查](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)。
- `ALIYUN::DataWorks::ProjectMember`（[查询资源定义](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）为既有空间的既有租户成员配置空间角色，需基础版及以上；不创建空间、RAM 用户或租户身份。更新时传 `RoleCodes: []` 可撤销本栈授权并保留成员。实际删除该资源会移除成员及全部空间角色。见[成员授权一次决策](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization.md)，验收、归属或冲突读[边界](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization-boundaries.md)。
- `ALIYUN::DataWorks::ResourceGroup`（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegroup)）栈新建通用资源组并返回 `Id`；`Name`、`PaymentType`、`VpcId`、`VSwitchId` 必填，创建前按 `PaymentType` 分支定稿 `Spec`：`PrePaid` 时必填，`PostPaid` 不由此推导必填，`PaymentType`/`Spec` 不可更新，详见[创建通用资源组](knowledge://clouds/aliyun/products/dataworks/create-resource-group.md)。
- `ALIYUN::DataWorks::ResourceGroupRelation`（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)）把已确认资源组绑定到已存在或新建工作空间，不创建双方；`ProjectId`（Integer）与 `ResourceGroupId`（String）必填且不可更新，`Fn::GetAtt` 无返回值。详见[关联专题](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)与[绑定提交排查](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation-troubleshooting.md)。
- `ALIYUN::DataWorks::Route`（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)）为 DataWorks 网络资源配置目的路由，不是通用 VPC 路由表；必填 `DestinationCidr` 与 `NetworkId`，依赖已确认网络资源 ID，返回 `RouteId`，复用网络 ID 仍是新建。新建、迁入与栈内变更排查见[创建网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)、[迁移既有网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)与[路由变更排查](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
- Project 与 Route 无直接属性关联：不为 Route 虚构 `ProjectId`，不把 Project 输出当 `NetworkId`；绑定与成员授权各由独立资源承载，仅真实顺序需求且引用不足时用显式依赖。

## 既有工作空间一次决策

按存在、归属、除 `Tags` 外配置判定：不存在新建；归属不明或外部管理仅引用已确认标识或 ID；本栈一致则维持，仅 `Tags` 差异按[标签变更判定](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)先核现值并审更改集，其余差异不靠栈更新。详见[迁移既有工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。

## 既有网络路由一次决策

按存在、归属、`NetworkId` 与 `DwResourceGroupId` 判定：不存在新建；归属不明或外部管理仅引用已确认标识；本栈一致则维持，仅 `DestinationCidr` 差异可更新，归属差异不可更新，需保留、仅引用或业务确认后新建。详见[迁移既有网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)。
