# 创建 EDAS 集群

本专题适用于在 ROS 资源栈内声明 `ALIYUN::EDAS::Cluster`，并决定集群形态、网络、命名空间、资源组和 CPU 超卖。字段约束以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-cluster#concept-2454976) 为准。

## 何时采用

- 需要由当前资源栈创建 EDAS 集群，并由 ROS 管理该集群生命周期时，使用 `ALIYUN::EDAS::Cluster`。
- 目标集群已经存在，只需要其 ID 或详情时，不要重复创建；改用[查询已有 EDAS 集群](knowledge://clouds/aliyun/products/edas/cluster-query.md)，或使用调用方明确提供的集群 ID。
- 业务尚未确定应用运行形态或网络前提时，先完成本页依赖与配置决策，再写模板；不要把可选属性当作安全默认值补齐。

## 集群形态与网络

- `ClusterType` 为必填 integer。当前官方摘录列出 `1`（Swarm 集群）、`2`（ECS 集群）、`3`（Kubernetes 集群）；按应用运行形态、已有基础设施和运维边界选择，不要把某个场景取值当作全局默认。
- `ClusterName` 为必填 string。名称长度、字符集与唯一性规则未在当前摘录中给出，使用前查官方 schema，不从旧模板或样例推断。
- `NetworkMode` 为必填 integer。当前官方摘录列出 `1`（经典网络）、`2`（VPC）。
- `VpcId` 在资源定义中总体可选，但 `NetworkMode=2` 时必须提供 VPC 网络 ID；选择经典网络时不要为了“补全”而主动写入该属性。
- VPC 由同栈资源创建时，通过资源引用或显式依赖确保先创建 VPC；复用已有 VPC 时由调用方提供 ID，并核对目标地域、账号与网络隔离要求。两种来源都不改变 `NetworkMode=2` 的必填判断。

## 命名空间、资源组与 CPU 超卖

- `LogicalRegionId` 可选，用于指定自定义命名空间，格式为 `物理Region:自定义命名空间标识符`。需要归属既有命名空间时，先确认目标命名空间标识，不要把它写成普通地域 ID。
- `ResourceGroupId` 可选，用于指定资源组；需要纳入资源组管理时传入资源组 ID，不要凭名称或地域推断。
- `OversoldFactor` 可选，仅用于 Docker CPU 集群超卖，AllowedValues 为 `2`、`4`、`8`，分别对应 1:2、1:4、1:8。其他集群类型是否适用需查询官方 schema，不要跨集群形态迁移。
- 只有会改变部署归属、网络隔离、资源分组或 CPU 分配时才写入上述可选属性；没有业务依据时不主动补齐。

## 输出与后续引用

- 创建后可通过 `Fn::GetAtt` 获取 `ClusterId`、`ClusterName`、`ClusterType`、`IaasProvider`；这些是该资源列出的可用输出，不要请求未列出的属性。
- 引用本栈新建集群时，直接对该资源使用 `Fn::GetAtt` 获取 `ClusterId`，不要额外查询集群清单并反推新资源。
- `ClusterType`、`NetworkMode`、`OversoldFactor` 是 integer；通过 ROS 参数传入时，对应参数 `Type` 使用 `Number`。`ClusterName`、`VpcId`、`LogicalRegionId`、`ResourceGroupId` 是 string，对应参数 `Type` 使用 `String`。
- 通用 `Ref`、`Fn::GetAtt` 与依赖语义见[ROS 原生模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 只看 `VpcId` 的整体可选标记而漏写：`NetworkMode=2` 时该属性条件必填。
- 把 `ClusterType`、`NetworkMode`、`OversoldFactor` 写成带引号的字符串，或用 `String` 参数传入 integer 属性。
- `LogicalRegionId` 格式错误，导致集群归属到错误的自定义命名空间。
- `OversoldFactor` 超出 `[2, 4, 8]`，或把 Docker CPU 集群超卖配置套用到其他集群类型。
- 混淆 `ALIYUN::EDAS::Cluster` 输出的 `ClusterId` 与 `DATASOURCE::EDAS::Clusters` 输出的 `ClusterIds` 列表。
- 为了取得新建集群 ID 而额外声明数据源，并把清单中的某一项误当作该新建资源。
