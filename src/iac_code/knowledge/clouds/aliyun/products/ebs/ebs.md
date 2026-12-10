# 块存储 EBS

块存储 EBS 通过异步复制技术在云盘之间提供跨可用区或跨地域容灾能力。生产主站点故障时，可将业务切换到灾备站点，降低地域性灾害对业务可用性和连续性的影响（[云盘容灾概述](https://help.aliyun.com/zh/ecs/user-guide/overview-8/)）。

本入口覆盖 ROS 中云盘异步复制对的创建与查询：`ALIYUN::EBS::DiskReplicaPair` 创建并管理生产主盘到灾备备盘的复制关系，`DATASOURCE::EBS::DiskReplicaPair` 查询已有复制对。普通云盘、快照等其他 EBS 能力不在本页范围，使用前先查官方产品文档与 ROS 资源目录。

## 核心选型

- **同栈管理复制关系**：需要在 ROS 栈内创建、更新或释放复制对时，声明 `ALIYUN::EBS::DiskReplicaPair`。采用时机、输入依赖、带宽/RPO/付费等配置取舍见[创建云盘异步复制对](knowledge://clouds/aliyun/products/ebs/create-disk-replica-pair.md)。
- **复用已有复制对**：复制对已由其他栈或控制台管理，本模板只需读取属性供输出或传给其他资源时，声明 `DATASOURCE::EBS::DiskReplicaPair`。同栈衔接、栈外复用、刷新策略与输出引用见[查询已有云盘异步复制对](knowledge://clouds/aliyun/products/ebs/query-disk-replica-pair.md)。
- 复用与同栈管理的边界由“复制对归谁管理”决定：归本栈管理用托管资源，只在栈外对象上读取属性用数据源；不要为了查询而重复创建复制对。

## 关键约束与操作判断

- `ALIYUN::EBS::DiskReplicaPair` 只管理复制关系，不创建云盘；生产主盘与灾备备盘必须已存在，或在同模板中由其他资源提供 ID。输入依赖与字段细节见创建专题。
- `DATASOURCE::EBS::DiskReplicaPair` 只读，以 `ReplicaPairId` 定位一个已存在的复制对；刷新策略与可读取属性见查询专题。
- 两类资源的输出引用均经 `Fn::GetAtt` 读取；资源标识、输出清单与清单外字段的引用边界见查询专题。
- 官方资料未覆盖或截断的字段，先查对应官方资源 schema，不要凭字段名或 API/SDK 参数推断 ROS 层级。

## 官方来源

- [云盘容灾概述](https://help.aliyun.com/zh/ecs/user-guide/overview-8/)
- [`ALIYUN::EBS::DiskReplicaPair`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310)
- [`DATASOURCE::EBS::DiskReplicaPair`](https://help.aliyun.com/zh/ros/developer-reference/datasource-ebs-diskreplicapair)
