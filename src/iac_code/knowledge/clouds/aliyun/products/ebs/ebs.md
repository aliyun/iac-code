# 块存储 EBS

块存储 EBS 基于异步复制技术，为云盘提供跨可用区、跨地域容灾能力；生产主站点故障时，可将业务系统切换到灾备站点，降低地域性灾害对业务可用性与连续性的影响（[云盘容灾概述](https://help.aliyun.com/zh/ecs/user-guide/overview-8/)）。本页是云盘异步复制对的 ROS 产品入口，覆盖复制对的创建、只读查询与加入一致性复制组；云盘与一致性复制组的创建等其他 EBS 能力不在本页范围，需要时查官方资源目录。

## 资源选型

- `ALIYUN::EBS::DiskReplicaPair`：同栈创建并管理一个生产主盘到灾备备盘的异步复制对；复制关系尚不存在、需要由本栈托管生命周期时选择。两端云盘必须已存在，本资源不创建云盘。详见[创建云盘异步复制对](knowledge://clouds/aliyun/products/ebs/create-disk-replica-pair.md)。
- `ALIYUN::EBS::DiskReplicaPairAddition`：把一个已存在的复制对加入一个已存在的一致性复制组，只建立成员关系；复制对与一致性组均已就绪、只需要补充成员关系时选择。它不创建云盘、复制对或一致性组。详见[把复制对加入一致性复制组](knowledge://clouds/aliyun/products/ebs/add-replica-pair-to-consistent-group.md)。
- `DATASOURCE::EBS::DiskReplicaPair`：按复制对 ID 只读查询一个已存在的复制对，不创建云资源；复制对由其他流程管理、模板只需读取属性时选择。详见[查询已有云盘复制对](knowledge://clouds/aliyun/products/ebs/query-disk-replica-pair.md)。

## 核心判断

- 新建还是复用：复制关系尚不存在时声明托管资源；复制对已存在且只需读取属性时声明数据源；已存在复制对要纳入既有一致性组时声明加入组资源。
- 同栈衔接还是外部复用：同栈创建复制对后，可用其 `ReplicaPairId` 输出作为数据源或加入组资源的输入，形成依赖；完全复用外部资源时，相关 ID 由调用方参数提供，不必先声明托管资源。
- 位置字段成对使用：生产端为 `DiskId` 与 `SourceZoneId`，灾备端为 `DestinationDiskId`、`DestinationRegionId`、`DestinationZoneId`；地域与可用区字段语义相近，不得互换绑定。
- 输出按类型区分：复制对资源与数据源提供相同的 14 个输出属性；加入组资源仅有 `ReplicaGroupId` 与 `ReplicaPairId`。输出 `DiskId` 返回生产主盘 ID，复制对标识用 `ReplicaPairId`。
- 证据不足时：`PaymentType` 枚举、`Tags` 列表项结构、`Ref` 返回值等未确认项，先按[核对字段约束与查询入口](knowledge://clouds/aliyun/products/ebs/field-constraint-lookup.md)核对官方 schema，不在正文推断缺失细节。

条件部署等通用 ROS 写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 官方来源

- 云盘容灾概述：https://help.aliyun.com/zh/ecs/user-guide/overview-8/
- `ALIYUN::EBS::DiskReplicaPair`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310
- `ALIYUN::EBS::DiskReplicaPairAddition`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapairaddition#concept-08d537b
- `DATASOURCE::EBS::DiskReplicaPair`：https://help.aliyun.com/zh/ros/developer-reference/datasource-ebs-diskreplicapair
