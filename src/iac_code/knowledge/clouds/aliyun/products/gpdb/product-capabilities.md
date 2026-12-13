# GPDB 产品能力与选型

## 何时选择 AnalyticDB PostgreSQL 版

依据[官方产品指南](https://help.aliyun.com/zh/analyticdb/)，以下场景适合评估 AnalyticDB：

- 需要从 OLTP 数据库或日志文件实时写入数据，并快速获得分析结果。
- 数据规模达到 PB 级，希望用云原生数据仓库承载在线分析。
- 希望存储与计算分离：存储按量付费，计算资源可弹性伸缩。
- 需要在离线处理与在线分析之间做资源隔离，以兼顾处理效率、成本控制与稳定性。
- 业务生态依赖 MySQL、PostgreSQL 或 Spark，可结合对应兼容能力评估接入方式。

## 选型边界

- 本页只判断“是否适合用 AnalyticDB PostgreSQL 版承载分析型工作负载”，不决定实例规格、版本、网络、白名单或计费方案；这些内容查询产品指南与对应资源 schema。
- `ALIYUN::GPDB::Account` 与 `ALIYUN::GPDB::Database` 用于已有实例上的账号与数据库初始化，不创建实例；若部署目标还包含实例，应补充或复用实例资源并确认其生命周期归属。
- 实时写入能力不等于任意数据源都可以直接写入；具体源端、网络、权限和同步方案以产品操作文档为准，不在本页推断。
- AnalyticDB 产品线官方说明其兼容 MySQL、PostgreSQL 和 Spark 生态；本目录针对 PostgreSQL 版的 ROS 资源，模板和 SQL 生态判断应以 PostgreSQL 版官方资料为准。

## 成本与扩展判断

- 存算分离与存储按量付费适合数据增长较快、查询负载波动的场景；实际成本仍取决于实例模式、存储量、计算资源和地域价格。
- 计算弹性伸缩可用于应对分析峰值，但不应据此省略容量评估；规格与弹性策略需结合官方产品指南确认。
- 离线处理与在线分析资源隔离有助于避免混合负载互相影响；是否启用及具体资源配置以产品操作文档为准。

## 官方来源

- AnalyticDB 产品指南：<https://help.aliyun.com/zh/analyticdb/>
- `ALIYUN::GPDB::Account` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e>
- `ALIYUN::GPDB::Database` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database>
