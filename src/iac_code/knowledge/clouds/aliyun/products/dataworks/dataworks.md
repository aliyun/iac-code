# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，覆盖数据集成、大数据与 AI 一体化开发、数据分析和主动数据资产治理。完整能力见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)，平台选型见[DataWorks 平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)。

## 核心选型与资源关系

- `ALIYUN::DataWorks::Project`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)）创建并管理本栈工作空间，不是只读查询或接管既有空间；常规创建仅 `ProjectIdentifier` 必填，工作空间 ID 用 `Fn::GetAtt` 读取创建返回的 `Id`（输出名差异见创建专题）。字段约束、参数映射、输出差异与条件创建见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。
- `ALIYUN::DataWorks::Route`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)）为 DataWorks 网络资源配置目的路由，不是通用 VPC 路由表；必填 `DestinationCidr`（string）与 `NetworkId`（integer），依赖已确认网络资源 ID。新建见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)，变更失败见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
- 两者无直接属性关联：不为 Route 虚构 `ProjectId`，不把 Project 输出当 `NetworkId`；仅真实顺序需求且引用不足时用显式依赖。未覆盖类型、摘录未覆盖字段或校验失败时，先查官方资源定义与 `GetResourceType` schema，不按 API 参数名推断 ROS 层级；摘录取值仅作常见示例。

## 既有工作空间一次决策

按“目标空间是否已存在 → 归属是否本栈 → 除 `Tags` 外配置是否一致”一次判定：不存在走新建，旧模板改写或新增空间都无需迁移盘点；已存在但归属不明或外部管理，默认仅引用已确认标识或 ID，即使配置完全一致也不纳管；已属本栈，配置完全一致维持现状；仅 `Tags` 差异先核对列表更新语义，其余差异不能靠更新栈对齐（官方仅 `Tags` 允许更新），只能保留、仅引用或经业务确认新建。

`ProtectedMode` 等只是创建返回的只读输出，不是栈删除保护或资源删除策略。盘点与分支细节见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。
