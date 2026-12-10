# 查询可用规格与补齐约束证据

## 何时采用

模板需要具体实例规格、日志节点规格、多可用区组合，或官方摘录出现截断、冲突时，按本文选择查询入口。不要把离线摘要中的部分取值当成完整枚举或校验白名单。

## 查询入口

| 需要确认的内容 | 优先入口 | 判断 |
| --- | --- | --- |
| `CoreInstanceType`、`MasterInstanceType` 可用规格 | `DescribeAvailableResource` | 运行时库存查询；离线参考不能证明某地域可用 |
| `LogInstanceType` 可用规格 | `DescribeInstanceType` | 官方 ROS 摘录提到该接口；接口链接截断，使用前在官方 API 文档核实 |
| `MultiZoneCombination` 支持组合 | `DescribeMultiZoneAvailableRegions` 或购买页 | 同时核对三组 `*ZoneId`/`*VSwitchId` 是否满足组合 |
| 属性路径、完整枚举、输出子字段 | ROS `GetResourceType` 目标资源 schema 或官方资源文档 | 不凭 API/SDK 字段名推断 ROS `Properties` 层级 |
| 产品用途与能力边界 | 官方产品文档 | [什么是云数据库HBase](https://help.aliyun.com/zh/hbase/product-overview/what-is-apsaradb-for-hbase) |

字段与枚举的权威入口是 [Cluster schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster) 和 [MultiZoneCluster schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)。运行时库存或组合查询结果具有地域、可用区、计费方式和库存时效性，不能把一次结果推广为全局能力。

## 证据不完整或冲突

- 摘录只给出部分取值时，将其称为常见示例；完整枚举、范围和步长以官方 schema 或对应查询接口为准。
- 文字描述与 schema 约束冲突时，先核对目标资源 schema；仍无法确认时保留未知，不用猜测补全。
- 常见待核实项：`Cluster` 的非单节点 `NodeCount`、`DiskSize` 步长与非单节点范围、`ColdStorageSize` 上限与适用条件、`Period` 在 Month 单位下的范围、`EncryptionKey` 开启后的关闭限制、`SecurityIPList` 特殊地址与网段语义；两类资源的 `AutoRenewPeriod` 完整启用条件；`MultiZoneCluster` 的地域支持组合；`LogInstanceType` 查询接口入口；复合输出内部结构。
- 无法确认的事实不要写入配置结论；库存、权限、部署和运行时健康需要相应查询或执行结果证明。

## 官方依据

- [`ALIYUN::HBase::Cluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)
- [`ALIYUN::HBase::MultiZoneCluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)
- [云数据库HBase版产品文档](https://help.aliyun.com/zh/hbase/)
