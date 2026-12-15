# 时间序列数据库 TSDB 产品入口

时序数据库 TSDB 面向按时间组织的数据，官方定位用于物联网设备监控、企业能源管理系统（EMS）、生产安全监控、电力检测等场景，通过高效写入、高压缩比存储、预降采样、插值、多维聚合与可视化降低海量采集点的存储和分析成本（[产品概述](https://help.aliyun.com/zh/document_detail/54825.html)）。其中 TSDB for InfluxDB® 完全兼容开源 InfluxDB 1.8，适合高写入与查询负载，常用于 DevOps 监控、应用指标和 IoT 传感器数据（[InfluxDB® 介绍](https://help.aliyun.com/zh/document_detail/440789.html)）。

本页覆盖两个 ROS 资源：`ALIYUN::TSDB::HiTSDBInstance` 创建 TSDB 实例，`ALIYUN::TSDB::InfluxDBUser` 为 TSDB for InfluxDB 实例创建数据库用户。其他 TSDB 资源和产品能力需另查官方资源目录与文档，不要把本页约束推广为产品全局限制。

## 按需阅读

- [创建 TSDB 实例](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)：规格、容量、网络归属、付费周期、磁盘类型、白名单、输出与更新边界。
- [管理 TSDB for InfluxDB 用户](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)：账号类型、数据库授权、敏感值、返回值与更新边界。
- [组织 TSDB 实例与用户](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)：复用已有资源与同栈创建的选择、依赖顺序和条件化输出。
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、资源依赖与常用函数。
- [ROS 参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数类型、`AssociationProperty`、`NoEcho` 与分组。

## 核心选型

- 需要由 ROS 管理实例生命周期时创建 `HiTSDBInstance`；已有满足需求的实例则复用实例 ID，不要为了创建账号重复建实例。
- 仅在目标实例确认为 TSDB for InfluxDB 时创建 `InfluxDBUser`。系统级管理选择 `admin`；仅访问指定数据库选择 `normal` 并按最小权限授权。
- 网络与实例同栈创建适合环境隔离和统一生命周期；已有企业网络或既有实例适合用参数传入 ID，但必须先核对账号、地域、VPC 归属和实例引擎。
- 未在本页和专题中核实的字段与取值，先查官方资源文档或 ROS `GetResourceType`；无法确认时不要凭字段名或记忆补写。

## 官方资料

- [ALIYUN::TSDB::HiTSDBInstance ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)
- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
