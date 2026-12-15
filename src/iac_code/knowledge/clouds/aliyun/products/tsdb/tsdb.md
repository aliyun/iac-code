# 时间序列数据库 TSDB 产品入口

时序数据库 TSDB 面向按时间组织的数据，官方定位用于物联网设备监控、企业能源管理系统（EMS）、生产安全监控、电力检测等场景，通过高效写入、高压缩比存储、预降采样、插值、多维聚合与可视化降低海量采集点的存储和分析成本（[产品概述](https://help.aliyun.com/zh/document_detail/54825.html)）。其中 TSDB for InfluxDB® 完全兼容开源 InfluxDB 1.8，适合高写入与查询负载，常用于 DevOps 监控、应用指标和 IoT 传感器数据（[InfluxDB® 介绍](https://help.aliyun.com/zh/document_detail/440789.html)）。

本页覆盖三个 ROS 资源：`ALIYUN::TSDB::HiTSDBInstance` 创建 TSDB 实例，`ALIYUN::TSDB::InfluxDBDatabase` 在 TSDB for InfluxDB 实例上创建时间序列数据库，`ALIYUN::TSDB::InfluxDBUser` 创建数据库用户并可为普通账号配置库级授权。三者分别管理实例、数据库和账号，不能相互替代；其他 TSDB 资源和产品能力需另查官方资源目录与文档，不要把本页约束推广为产品全局限制。

## 按需阅读

- [创建 TSDB 实例](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)：规格、容量、网络归属、付费周期、磁盘类型、白名单、输出与更新边界。
- [创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)：建库与授权分工、实例依赖、常见配置故障排查、命名与不可更新边界、返回属性及退市核对。
- [管理 TSDB for InfluxDB 用户](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)：账号类型选择与变更路径、数据库授权生效条件、敏感值、返回值与更新边界。
- [组织 TSDB 实例、数据库与用户](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)：复用已有资源与同栈创建的选择、依赖顺序和条件化输出。

## 核心选型

- 需要由 ROS 管理实例生命周期时创建 `HiTSDBInstance`；已有满足需求的实例则复用实例 ID，不要为了创建数据库或账号重复建实例。
- 在已确认引擎的 TSDB for InfluxDB 实例上为新应用创建独立数据库时选择 `InfluxDBDatabase`；已有满足需求的数据库则复用库名。`InstanceId` 与 `DBName` 均必填且不可更新，既有库改名或迁往另一实例不能按原地更新设计。官方资源页提示云数据库 InfluxDB® 版计划退市，新部署前先核对最新退市通知；命名、输入绑定、输出与变更等常见故障排查见[建库专题](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。
- 仅在目标实例确认为 TSDB for InfluxDB 时创建 `InfluxDBUser`。系统级管理选择 `admin`；仅访问指定数据库选择 `normal`，库级授权 `DatabasePermissions` 仅在普通账号生效，且授权不能代替建库或证明数据库已经存在。账号类型创建后不可原地变更，确需调整时新建所需类型账号并调整应用引用；新账号为普通账号时再按最小权限配置库级授权（[管理 TSDB for InfluxDB 用户](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)）。
- 网络与实例同栈创建适合环境隔离和统一生命周期；已有企业网络或既有实例适合用参数传入 ID，但必须先核对账号、地域、VPC 归属和实例引擎。
- 未在本页和专题中核实的字段与取值，先查对应官方 ROS 资源文档或 ROS `GetResourceType`；无法确认时不要凭字段名或记忆补写。

## 官方资料

- [ALIYUN::TSDB::HiTSDBInstance ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)
- [ALIYUN::TSDB::InfluxDBDatabase ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbdatabase#concept-c89a11a)
- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
