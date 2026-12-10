# 配置 HBase 计费与生命周期

适用于 `ALIYUN::HBase::Cluster` 与 `ALIYUN::HBase::MultiZoneCluster` 的通用计费、续费、命名、释放保护与资源组决策（schema：[Cluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)、[MultiZoneCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)）。

## 何时关注

创建或调整 HBase 集群的付费方式、购买时长、自动续费、实例命名、释放保护或资源组归属时，先按本文决策。资源专属的引擎、节点、磁盘与网络字段见[创建单可用区 HBase 集群](knowledge://clouds/aliyun/products/hbase/create-single-zone-cluster.md)和[创建多可用区 HBase 增强版集群](knowledge://clouds/aliyun/products/hbase/create-multi-zone-cluster.md)。

## 计费与续费

- `PayType` 必填。语义取值为 `Prepaid`（包年包月）与 `Postpaid`（按量付费）；schema 还接受多种同义与大小写写法，常见示例 `PayAsYouGo`、`PostPaid`、`Subscription`、`PrePaid`。完整列表见目标资源 schema；用户给定写法应逐字保留，不改写计费语义。
- 包年包月场景先核对 `PeriodUnit` 与 `Period` 的条件必填关系。`PeriodUnit` 常见取值为 `Month`、`Year`，schema 同时接受大小写变体；官方摘录确认 `PeriodUnit=year` 时 `Period` 为 1–3，Month 单位范围不完整，涉及时查 schema。
- `AutoRenewPeriod` 可选，单位为月，默认 0 表示关闭自动续费；其余取值与启用条件摘录不完整，开启前核实。
- 选择按量付费时，不要凭空添加购买时长或续费字段；如需长期稳定成本，再评估包年包月，具体可用组合以官方 schema 和购买页为准。

## 命名、保护与资源组

- `ClusterName` 可选。官方文字描述为 2–128 字符且以字母开头，但 schema `AllowedPattern` 为 `^[a-zA-Z0-9_-]{2,30}$`。离线校验按更严格正则执行；稳妥命名取交集：2–30 位、以字母开头、仅用字母/数字/下划线/连字符。
- `DeletionProtection` 可选，默认 `false`，用于降低集群误释放风险；彻底清理环境前先确认保护开关与依赖关系。释放保护不等于备份或快照策略。
- `ResourceGroupId` 可选，用于将集群归入指定资源组；资源组 ID 可在资源组控制台查询。留空时的归属行为摘录不完整，需要隔离或分账时显式填写并核对。

## 容易踩的坑

- 包年包月场景未核对 `PeriodUnit` 或 `Period` 的条件必填关系，导致购买配置不完整。
- 把 `PayType` 的部分别名当作完整校验白名单；完整允许值以目标资源 schema 为准。
- 命名只按文字描述校验最长 128 位，忽略 schema 正则最长 30 位。
- 开启释放保护后误以为数据已有备份；数据恢复策略需单独规划。
- 需要资源组隔离时留空 `ResourceGroupId`，未显式指定且未核对实际归属。

## 官方依据

- [`ALIYUN::HBase::Cluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)
- [`ALIYUN::HBase::MultiZoneCluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)
