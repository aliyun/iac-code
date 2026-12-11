# 实时计算（FOAS）产品入口

实时计算（Alibaba Cloud Realtime Compute，FOAS）用于实时流数据处理。在阿里云 ROS 模板中，`ALIYUN::FOAS::Cluster` 声明计算集群，`ALIYUN::FOAS::Project` 声明项目并选择独享或共享部署方式。本入口适用于这两种资源类型的模板设计与字段核对，不表示云端库存、权限或部署状态已经验证。

## 核心选型

| 业务目标 | 采用 | 入口判断 | 详细指导 |
| --- | --- | --- | --- |
| 本栈创建并管理计算集群 | `ALIYUN::FOAS::Cluster` | 需要准备可用的 OSS Bucket 与 VSwitch；集群订单在 `OrderId` 与 `Order` 之间最多选择其一，官方建议优先 `OrderId` | [创建实时计算集群](knowledge://clouds/aliyun/products/foas/cluster.md) |
| 创建实时计算项目 | `ALIYUN::FOAS::Project` | 先确定 `DeployType` 为 `cell`（独享集群）或 `public`（共享集群），再决定绑定 `ClusterId` 还是处理共享集群订单 `OrderId` | [创建实时计算项目](knowledge://clouds/aliyun/products/foas/project.md) |

## 关键约束

- Cluster 与 Project 的字段名、必填性和 `Fn::GetAtt` 输出集合不同，不能跨资源复制字段或引用。
- Cluster 的 `Order` 与 `OrderId` 最多指定其一；Project 的 `OrderId` 语义是共享集群订单 ID。Project 的 `ClusterId`、`OrderId` 与 `DeployType` 的条件配套关系未在本文资料中完整给出，配置前查询官方资源定义，不得臆断必填或互斥。
- `Fn::GetAtt` 只能使用资源官方输出列表中的属性；Cluster 与 Project 的输出列表不同，未列出的属性名不可引用。

## 实际操作判断

- 同一模板创建集群并供项目立即使用时，项目应引用集群的 `ClusterId` 输出建立隐式依赖；复用已有集群时，由调用方传入集群 ID，不要为了取得 ID 重复创建集群。
- Cluster 的 `OssBucket` 与 `VSwitchId` 是外部依赖。需要新建 OSS Bucket 或交换机时，应使用对应云产品资源或预先准备；FOAS 资源本身不创建它们。
- Cluster 的 `OrderId` 可作为输出被引用；Project 的输出中没有 `OrderId`。两个资源中的 `OrderId` 字段语义不同，不能互相套用。

## 来源

- [`ALIYUN::FOAS::Cluster` 官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-cluster#concept-2363380)
- [`ALIYUN::FOAS::Project` 官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-project#concept-2363542)
