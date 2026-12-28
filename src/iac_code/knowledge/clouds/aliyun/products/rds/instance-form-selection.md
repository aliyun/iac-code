# 波动负载的实例形态与计费选择

引擎、系列与可售组合查询见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)；读取既有实例的形态与计费字段见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)；迁移后处置源实例见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 实例选型

先固定引擎、版本、合规地域和可用性要求，再按引擎文档与购买页核对系列和地域支持范围。

- 负载波动大或间歇运行，且业务接受弹性容量与唤醒延迟时，评估 Serverless。MySQL 仅部分地域的 5.7/8.0 基础系列和高可用系列支持。[RDS MySQL Serverless实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/serverless-instances/)
- 负载稳定、需固定容量或目标组合不支持 Serverless 时，优先常规实例。短期按量付费，长期评估包年包月折扣。
- 既有实例结合 `PayType`、`ServerlessConfig`、`Category` 判断形态。转换前核实支持条件和业务影响。[DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

**SQL Server Serverless 已下线**：官方公告 2025-11-03 起停止售卖、2026-06-01 起停止技术支持，官方建议尽快转为按量付费。新购 SQL Server 直接选包年包月或按量付费；技术支持截止后存量实例应按公告转换付费类型，不再按 Serverless 报价。 [下线公告](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/apsaradb-rds-for-sql-server-will-no-longer-support-purchasing-serverless-instances)

PostgreSQL 与其他引擎的支持范围、创建参数和启停设置以对应引擎文档与购买页核实，勿把 MySQL 的限制当作全引擎矩阵。PostgreSQL Serverless 创建见 [创建RDS PostgreSQL Serverless实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/create-a-serverless-apsaradb-rds-for-postgresql-instance)，自动启停见 [设置实例自动启停](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/configure-the-automatic-start-and-stop-feature-for-a-serverless-apsaradb-rds-for-postgresql-instance)。

创建时按 [ALIYUN::RDS::DBInstance 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)核对付费方式、Serverless 属性和条件必选项。数据源返回值仅用于判断既有实例形态。

## 弹性与启停行为

- 扩缩容：Serverless 自动、秒级、无闪断；常规实例手动变配通常约 30 秒闪断或无闪断，不要承诺零中断。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)
- RCU（RDS Capacity Unit）是衡量 Serverless 实例计算资源的单位，MySQL 文档说明 1 RCU 约等于 1 核 2GB；在自定义上下限内随负载自动调整，按秒计量、按小时出账。[RDS MySQL Serverless实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/serverless-instances/) · [计费项](https://help.aliyun.com/zh/rds/product-overview/billable-items-billing-methods-and-pricing)
- MySQL 自动启停：**默认关闭**；开启后 10 分钟无连接自动暂停，任何连接请求自动启动实例，启动约 6~40 秒（随库表状态浮动），启动过程中实例不可用；停止期间仅收存储资源费用，不收计算资源费用。[RDS MySQL Serverless实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/serverless-instances/)
- PostgreSQL Serverless 自动启停：仅适用于付费类型为 Serverless 的实例；10 分钟无连接暂停（RCU 为 0，不收计算费用），首次连接触发自动启动并产生分钟级访问延迟；费用由计算与存储组成，启停仅影响计算费用。开启状态与适用条件以设置文档核实。[设置实例自动启停](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/configure-the-automatic-start-and-stop-feature-for-a-serverless-apsaradb-rds-for-postgresql-instance)
- 扩容受 RCU 上限限制。按业务峰值设置上下限，核对目标组合的可选范围和粒度。

## 空闲窗口与唤醒延迟

开启自动启停后须连续无连接达到阈值才会暂停。连接池保活、监控探测或定时任务可能阻止暂停或立即唤醒实例。首次请求对延迟敏感时，评估关闭自动启停、提高 RCU 下限或采用常规实例。

## 实例暂停 ≠ Serverless 自动启停

- **人工暂停有前提（MySQL，须全部满足）**：按量付费；高可用或基础系列；ESSD 云盘；通用型规格族；内核小版本不低于 20201031；主实例且未挂载只读实例；未开通数据库代理；状态运行中。**Serverless 实例不支持人工暂停**，只能用自动启停。[暂停实例（MySQL）](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/suspend-an-rds-instance)
- RDS PostgreSQL 人工暂停同样要求按量付费、未挂载只读实例的主实例、未开通数据库代理、运行中，且不支持集群系列；2022-10-10 前创建的实例须为新型通用型规格，之后创建的须为云盘存储。[暂停实例（PostgreSQL）](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/suspend-an-rds-instance-2)
- **暂停时长有上限**：MySQL 上限 30 天、PostgreSQL 上限 15 天，到期实例自动启动以进行维护；长期暂停须评估 Serverless 自动启停。不要把人工暂停当永久停机。
- **人工暂停期间存储空间、备份等资源仍正常收费**，仅计算/规格费用停止；简介「暂停期间只需付存储费用」是简化说法，空闲成本须按目标形态核实计费项。暂停期间实例所有功能不可用（连接、备份、变配），仅保留数据；仅保证最新一份全量备份不失效，其余备份按保留天数到期，暂停前确认备份有效性与长期保留安排。
- **运维连带**：暂停状态的按量付费实例无法直接释放，须先启动或走 API 释放，见[配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 空闲成本与折扣

在相同引擎、版本、地域和可用性要求下，按预期负载与空闲窗口比较常规实例和 Serverless 的费用。默认按持续运行估算，仅在确认支持、已启用且实际暂停的时段扣除计算费用。存储、备份等按具体计费项与账单核实。[计费项](https://help.aliyun.com/zh/rds/product-overview/billable-items-billing-methods-and-pricing)

- 节省计划抵扣适用的按量付费项。官方示例中 MySQL 降低 20%–70%，PostgreSQL 与 SQL Server 降低 15%–60%。弹性型（特惠版）和通用型节省计划可抵扣 RDS Serverless RCU，按实际权益与购买页核实。
- 「最高节省 70%」取决于实际负载与空闲占比。Serverless 5 折和倚天版 1 核 1GB / 1 核 2GB 包月 18 元 / 24 元为促销示例，长期估算排除限时优惠。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)
