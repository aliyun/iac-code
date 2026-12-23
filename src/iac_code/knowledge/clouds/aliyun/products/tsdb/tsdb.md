# 时间序列数据库 TSDB 产品入口

时序数据库 TSDB 面向按时间组织的数据，官方定位用于物联网设备监控、企业能源管理系统（EMS）、生产安全监控、电力检测等场景，通过高效写入、高压缩比存储、预降采样、插值、多维聚合与可视化降低海量采集点的存储和分析成本（[产品概述](https://help.aliyun.com/zh/document_detail/54825.html)）。TSDB for InfluxDB® 完全兼容开源 InfluxDB 1.8，适合高写入与查询负载，常用于 DevOps 监控、应用指标和 IoT 传感器数据（[InfluxDB® 介绍](https://help.aliyun.com/zh/document_detail/440789.html)）。

本页覆盖 `ALIYUN::TSDB::HiTSDBInstance`（实例）、`ALIYUN::TSDB::InfluxDBDatabase`（InfluxDB 数据库）与 `ALIYUN::TSDB::InfluxDBUser`（InfluxDB 用户）。三者分别创建并管理实例、数据库和账号，不能相互替代，也不能用只读查询代替创建；其他 TSDB 资源与能力另查官方资源目录。

## 按需阅读

- [TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)：停售分流、规格与容量档位、网络与必填绑定、磁盘类型适用形态、付费与时长排查、输出引用。
- [存量 TSDB 实例配置变更与迁移核对](knowledge://clouds/aliyun/products/tsdb/instance-config-migration.md)：按“允许更新”标记分流原地调整与迁移，替换语义、数据迁移回退与停售复核。
- [更新原栈前预览变更并保护存量实例](knowledge://clouds/aliyun/products/tsdb/stack-update-preview-and-protection.md)：更改集预览本次更新、替换与物理 ID 变化、资源栈策略与临时覆盖。
- [创建与变更 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)：建库依赖、命名、改名或换实例的条件化分流、数据迁移与下游切换、授权分工、退市核对与常见故障。
- [管理 TSDB for InfluxDB 用户](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)：账号类型与最小授权、用户名格式排查、密码轮换、身份与归属迁移、输出引用。
- [组织 TSDB 实例、数据库与用户](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)：复用与同栈创建、引用方向、依赖顺序、条件化输出，以及输出名、资源逻辑 ID 与 `Type` 的区分。

## 核心选型

- `ALIYUN::TSDB::HiTSDBInstance` 是 ROS 创建型资源，由栈管理实例生命周期；但[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)明确 TSDB 实例停止售卖，有需求时建议购买 Lindorm。“ROS 能管理生命周期”不等于“当前仍可购买”，新建实例不再是默认可行路径。
- 停售条件下先分流需求：新增容量先核对最新停售通知与目标账号、地域的实际可创建安排，未确认前按官方提示评估 Lindorm；已有满足需求的实例复用实例 ID，不为建库或建账号重复建实例；维护存量按最新通知与实例实际状态决定；仅当确认当前仍允许新建且业务确需 TSDB 时才新建。停售不推断存量已停服。详见[实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)。
- 付费方式与购买时长在创建时确定：`PricingCycle`、`Duration` 仅在 `PayType: PREPAY` 下生效，`PayType`、`PricingCycle`、`Duration` 均不可更新，改付费不能按原地更新设计。后付费误填时长、预付费时长越界的判定与处置见[实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)。
- `DiskCategory` 是可选属性，官方属性表仅将其描述为 TSDB for InfluxDB® 的磁盘类型：先按官方规格与引擎说明判定实例形态，确为 InfluxDB 才按官方取值选型；非 InfluxDB 形态官方未说明其效力，填写不代表磁盘已按模板变更。已核实取值及含义、完整取值与形态核对路径见[实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)。
- 既有实例改配置按官方“允许更新”标记分流：别名与白名单可原地更新；可用区、VPC、交换机、规格、存储、磁盘类型、付费与时长均不可更新，不能按原地迁移或扩容设计。原地调整与迁移变更分开提交；不可更新变更先核对替换与数据处置，再预览并保护存量。详见[存量 TSDB 实例配置变更与迁移核对](knowledge://clouds/aliyun/products/tsdb/instance-config-migration.md)和[变更预览与存量保护](knowledge://clouds/aliyun/products/tsdb/stack-update-preview-and-protection.md)。
- 在已确认引擎的 TSDB for InfluxDB 实例上为新应用创建独立数据库时选择 `ALIYUN::TSDB::InfluxDBDatabase`；已有满足需求的数据库则复用库名。官方属性表中 `InstanceId` 与 `DBName` 均必填且“允许更新”为否，建库资源没有可原地更新的配置项：改名或换实例不能按原地变更设计，需按新建库、数据迁移、账号授权、下游引用切换与更改集预览规划，且不假定替换或数据自动保留；仅调整访问权限应更新 `ALIYUN::TSDB::InfluxDBUser` 的 `DatabasePermissions`。官方资源页提示 InfluxDB® 版退市，新部署前核对最新通知；见[建库与变更专题](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。
- 仅在目标实例确认为 TSDB for InfluxDB 时创建 `ALIYUN::TSDB::InfluxDBUser`：仅访问指定库的普通账号选 `normal` 并逐库最小授权，确需系统级管理才选 `admin` 且不叠加库级授权；`DatabasePermissions` 仅普通账号生效，授权不代替建库。`UserName` 的长度、首尾字符与字符集约束不同于库名，创建前按[用户专题](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)逐项核对。[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)中 `Password`、`DatabasePermissions` 允许更新，密码轮换与授权调整可原地规划；`UserName`、`InstanceId`、`UserType` 不可更新，改名、换实例或改类型走迁移。
- 模板输入边界：外部必填用无 `Default` 参数承载，未传值时 ROS 才报错；`Required` 仅控前端必填展示、不参与校验，需求写“必填参数”不等于要写 `Required: true`，未点名不添加；契约限定枚举用 `AllowedValues`。绑定细节见[用户专题](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)，参数语义见[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 网络与实例同栈创建适合环境隔离和统一生命周期；已有企业网络或既有实例适合传入 ID，但先核对账号、地域、VPC 归属和实例引擎。跨资源依赖与条件化输出见[资源关系专题](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)。
- 属性细节与完整约束以官方 ROS 资源页或 `GetResourceType` 为准；售卖、可创建安排、规格库存与存量处置以最新官方通知和实际售卖信息为准，未确认不默认新建可行。

## 官方资料

- [ALIYUN::TSDB::HiTSDBInstance ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)
- [ALIYUN::TSDB::InfluxDBDatabase ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbdatabase#concept-c89a11a)
- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
- [ROS GetResourceType API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)：核对当前资源类型定义、属性与返回属性的查询入口。
