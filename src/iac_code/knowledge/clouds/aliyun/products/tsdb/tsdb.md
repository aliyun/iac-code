# 时间序列数据库 TSDB 产品入口

时序数据库 TSDB 面向按时间组织的数据，官方定位用于物联网设备监控、企业能源管理系统（EMS）、生产安全监控、电力检测等场景，通过高效写入、高压缩比存储、预降采样、插值、多维聚合与可视化降低海量采集点的存储和分析成本（[产品概述](https://help.aliyun.com/zh/document_detail/54825.html)）。TSDB for InfluxDB® 完全兼容开源 InfluxDB 1.8，适合高写入与查询负载，常用于 DevOps 监控、应用指标和 IoT 传感器数据（[InfluxDB® 介绍](https://help.aliyun.com/zh/document_detail/440789.html)）。

本页覆盖 `ALIYUN::TSDB::HiTSDBInstance`（实例）、`ALIYUN::TSDB::InfluxDBDatabase`（InfluxDB 数据库）与 `ALIYUN::TSDB::InfluxDBUser`（InfluxDB 用户）。三者分别创建并管理实例、数据库和账号，不能相互替代，也不能用只读查询代替创建；其他 TSDB 资源与能力另查官方资源目录。

## 按需阅读

- [TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)：停售分流、规格容量、网络与可选配置、输入绑定与参数类型、付费与时长故障排查、输出引用与变更分流。
- [存量 TSDB 实例配置变更与迁移核对](knowledge://clouds/aliyun/products/tsdb/instance-config-migration.md)：按允许更新标记逐项判定原地调整或迁移，更新原栈前的替换语义、数据迁移回退与停售复核。
- [更新原栈前预览变更并保护存量实例](knowledge://clouds/aliyun/products/tsdb/stack-update-preview-and-protection.md)：更改集预览本次更新、替换更新与物理 ID 变化、资源栈策略与临时覆盖保护存量实例。
- [创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)：建库依赖、命名、授权分工、退市核对与常见故障。
- [管理 TSDB for InfluxDB 用户](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)：账号类型、场景化权限判定、多库最小授权、模板输入边界、密码轮换、敏感值、返回值、原地更新与身份/归属迁移。
- [组织 TSDB 实例、数据库与用户](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)：复用与同栈创建、输入归属与引用方向、依赖顺序和条件化输出。

## 核心选型

- `ALIYUN::TSDB::HiTSDBInstance` 是 ROS 创建型资源，由栈管理实例生命周期；但[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)明确 TSDB 实例停止售卖，有需求时建议购买 Lindorm。“ROS 能管理生命周期”不等于“当前仍可购买”，新建实例不再是默认可行路径。
- 停售条件下先分流需求：新增容量先核对最新停售通知与目标账号、地域的实际可创建安排，未确认前按官方提示评估 Lindorm；已有满足需求的实例复用实例 ID，不为建库或建账号重复建实例；维护存量按最新通知与实例实际状态决定；仅当确认当前仍允许新建且业务确需 TSDB 时才新建。停售不推断存量已停服。详见[实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)。
- 付费方式与购买时长在创建时确定：时长单位与购买时长仅在预付费（`PayType: PREPAY`）下生效，`PayType`、`PricingCycle`、`Duration` 均不可更新，改付费不能按原地更新设计，变更前仍核对停售与目标账号、地域的可创建安排。后付费误填时长、预付费时长越界的判定与处置见[实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)。
- 既有实例改配置按官方“允许更新”标记分流：改别名（`InstanceAlias`）、改白名单（`SecurityIpList`）可原地更新原栈，不必重建；改可用区（`ZoneId`）、专有网络（`VPCId`）、交换机（`VSwitchId`）、规格（`InstanceClass`）、扩存储（`InstanceStorage`）均不可更新，不能按原地迁移或原地扩容设计；付费与时长沿用上述结论。原地调整与迁移变更分开提交，避免别名、白名单调整顺带提交不可更新字段的差异。不可更新变更在更新原栈前，先按[存量 TSDB 实例配置变更与迁移核对](knowledge://clouds/aliyun/products/tsdb/instance-config-migration.md)核对替换与旧实例、数据处置语义，复核停售与目标账号、地域的可创建约束，确认数据迁移与回退、栈内外下游引用与消费方、目标网络与位置合法性，再用[变更预览与存量保护](knowledge://clouds/aliyun/products/tsdb/stack-update-preview-and-protection.md)以更改集预览本次动作并按需保护存量实例；不臆断替换必然发生、保留数据或当前仍可重建。
- 在已确认引擎的 TSDB for InfluxDB 实例上为新应用创建独立数据库时选择 `ALIYUN::TSDB::InfluxDBDatabase`；已有满足需求的数据库则复用库名。`InstanceId` 与 `DBName` 均必填且不可更新，既有库改名或迁往另一实例不能按原地更新设计。官方资源页提示 InfluxDB® 版退市，新部署前核对最新通知；见[建库专题](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。
- 仅在目标实例确认为 TSDB for InfluxDB 时创建 `ALIYUN::TSDB::InfluxDBUser`。仅访问指定库的只写采集、只读看板或读写应用选 `normal`，逐库按实际操作选 `read`、`write` 或 `all`，只有同一账号在同一库确需读写时才选 `all`，多库混合访问按库分别配置；确需系统级管理才选 `admin`，且不叠加库级授权。`DatabasePermissions` 仅在普通账号生效，授权不能代替建库。[官方资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)中 `Password`、`DatabasePermissions` 允许更新，`UserName`、`InstanceId`、`UserType` 不可更新：密码轮换与普通账号授权调整可按栈更新规划；改名、换实例或改账号类型先核对官方替换语义、旧账号消费方、目标实例引擎与回退安排，再按迁移处理，不假定只改模板后原栈原地生效。见[用户专题](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)。
- 模板输入边界：必填输入用无 `Default` 的参数承载，未传值时 ROS 才报错；`Required` 仅影响前端展示、不影响校验。绑定细节与 `DatabasePermissions` 的 `Json` 承载见[用户专题](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)，参数字段语义见[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 网络与实例同栈创建适合环境隔离和统一生命周期；已有企业网络或既有实例适合传入 ID，但必须先核对账号、地域、VPC 归属和实例引擎。跨资源依赖与条件化输出见[资源关系专题](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)。
- 属性细节与完整约束以官方 ROS 资源页或 `GetResourceType` 为准；售卖、可创建安排、规格库存与存量处置以最新官方通知和实际售卖信息为准，未确认项不默认新建可行。

## 官方资料

- [ALIYUN::TSDB::HiTSDBInstance ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)
- [ALIYUN::TSDB::InfluxDBDatabase ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbdatabase#concept-c89a11a)
- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
- [ROS GetResourceType API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)：核对当前资源类型定义、属性与返回属性的查询入口。
