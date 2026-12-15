# 波动负载的实例形态与计费选择

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。引擎、系列与可售组合查询见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)；读取既有实例的形态与计费字段见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)；迁移后处置源实例见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 何时采用

- 负载波动大或间歇运行（潮汐业务、开发测试、定时任务、昼夜峰谷明显、不确定负载），希望容量随负载自动调整、空闲时少付费：评估 Serverless。
- 负载稳定、容量可预估，或目标组合不支持 Serverless：优先常规实例，短期用按量付费、长期评估包年包月折扣，再按可售组合定规格与存储。

## 判定顺序与分支

1. **先固定不可妥协条件**：引擎、版本、地域（合规）、可用性要求（主备/跨可用区等）。不为使用 Serverless 放弃这些条件。
2. **核实目标组合是否支持 Serverless**：支持范围按引擎、版本、系列、地域变化，以对应引擎 Serverless 文档与购买页为准，勿从产品简介推断全支持。已核实的 MySQL 限制：大版本仅 5.7/8.0，系列仅基础系列与高可用系列，且仅部分地域支持。[RDS MySQL Serverless实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/serverless-instances/)
3. **核实弹性与启停行为**：Serverless 扩缩容自动、秒级、无闪断，计费粒度精确到 1 秒；计算资源在设定的 RCU 上下限内随负载自动调整，上下限与粒度以目标引擎文档和购买页为准。自动启停须核实是否开启及实际状态，未开启时不会因空闲自动暂停。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)
4. **分支结论**：

| 条件 | 结论 |
|------|------|
| 组合支持 Serverless，业务接受弹性容量与唤醒延迟 | 可选 Serverless，按负载设 RCU 上下限并按需开启自动启停 |
| 稳定负载、需固定容量保障，或组合不支持 Serverless | 优先常规实例，按可售组合评估规格与存储（[可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)） |
| SQL Server 新购 | 不选 Serverless：官方已停售（见下），直接评估包年包月或按量付费 |
| 判定既有实例形态 | 读 `PayType`、`ServerlessConfig`、`Category` 等返回值，见[既有实例查询](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)与[DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance) |

**SQL Server Serverless 已下线**：官方公告 2025-11-03 起停止售卖、2026-06-01 起停止技术支持，官方建议尽快转为按量付费。新购 SQL Server 直接选包年包月或按量付费；技术支持截止后存量实例应按公告转换付费类型，不再按 Serverless 报价。 [下线公告](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/apsaradb-rds-for-sql-server-will-no-longer-support-purchasing-serverless-instances)

PostgreSQL 与其他引擎的支持范围、创建参数和启停设置以对应引擎文档与购买页核实，勿把 MySQL 的限制当作全引擎矩阵。PostgreSQL Serverless 创建见 [创建RDS PostgreSQL Serverless实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/create-a-serverless-apsaradb-rds-for-postgresql-instance)，自动启停见 [设置实例自动启停](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/configure-the-automatic-start-and-stop-feature-for-a-serverless-apsaradb-rds-for-postgresql-instance)。

选型结论落到创建资源时，付费方式与 Serverless 相关配置的属性名、取值和条件必选项按 [ALIYUN::RDS::DBInstance 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance) 核对；数据源返回的 `PayType`、`ServerlessConfig` 只用于判定既有实例形态，不反推创建型输入。既有常规实例改形态前，先核实是否支持转换及其限制，不假设可原地无损切换。

## 弹性与启停行为

- 扩缩容：Serverless 自动、秒级、无闪断；常规实例手动变配通常约 30 秒闪断或无闪断，不要承诺零中断。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)
- RCU（RDS Capacity Unit）是衡量 Serverless 实例计算资源的单位，MySQL 文档说明 1 RCU 约等于 1 核 2GB；在自定义上下限内随负载自动调整，按秒计量、按小时出账。[RDS MySQL Serverless实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/serverless-instances/) · [计费项](https://help.aliyun.com/zh/rds/product-overview/billable-items-billing-methods-and-pricing)
- MySQL 自动启停：**默认关闭**；开启后 10 分钟无连接自动暂停，任何连接请求自动启动实例，启动约 6~40 秒（随库表状态浮动），启动过程中实例不可用；停止期间仅收存储资源费用，不收计算资源费用。[RDS MySQL Serverless实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/serverless-instances/)
- PostgreSQL Serverless 自动启停：仅适用于付费类型为 Serverless 的实例；10 分钟无连接暂停（RCU 为 0，不收计算费用），首次连接触发自动启动并产生分钟级访问延迟；费用由计算与存储组成，启停仅影响计算费用。开启状态与适用条件以设置文档核实。[设置实例自动启停](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/configure-the-automatic-start-and-stop-feature-for-a-serverless-apsaradb-rds-for-postgresql-instance)
- 弹性只发生在设定的 RCU 上下限内：峰值超过上限不会继续扩容，须按业务峰值设上限并核实该组合的可选范围；要求固定容量保障的负载优先常规实例。

## 空闲窗口与唤醒延迟

- **先判断是否真的会暂停**：自动暂停须连续无连接达到「弹性与启停行为」中的阈值才触发。空闲窗口短于阈值，或存在连接池保活、监控探测、间隔小于阈值的定时任务连接时，实例不会进入暂停或会被立即唤醒，「间歇业务自动省钱」不成立。
- **唤醒有代价**：按「弹性与启停行为」的启动时延口径，启动期间实例不可用或首次请求延迟升高。对首次请求延迟敏感的在线业务，评估关闭自动启停、抬高 RCU 下限或改用常规实例，不要默认「随用随醒」无影响。

## 实例暂停 ≠ Serverless 自动启停

- **人工暂停有前提（MySQL，须全部满足）**：按量付费；高可用或基础系列；ESSD 云盘；通用型规格族；内核小版本不低于 20201031；主实例且未挂载只读实例；未开通数据库代理；状态运行中。**Serverless 实例不支持人工暂停**，只能用自动启停。[暂停实例（MySQL）](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/suspend-an-rds-instance)
- RDS PostgreSQL 人工暂停同样要求按量付费、未挂载只读实例的主实例、未开通数据库代理、运行中，且不支持集群系列；2022-10-10 前创建的实例须为新型通用型规格，之后创建的须为云盘存储。[暂停实例（PostgreSQL）](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/suspend-an-rds-instance-2)
- **暂停时长有上限**：MySQL 上限 30 天、PostgreSQL 上限 15 天，到期实例自动启动以进行维护；长期暂停须评估 Serverless 自动启停。不要把人工暂停当永久停机。
- **人工暂停期间存储空间、备份等资源仍正常收费**，仅计算/规格费用停止；简介「暂停期间只需付存储费用」是简化说法，空闲成本须按目标形态核实计费项。暂停期间实例所有功能不可用（连接、备份、变配），仅保留数据；仅保证最新一份全量备份不失效，其余备份按保留天数到期，暂停前确认备份有效性与长期保留安排。
- **运维连带**：暂停状态的按量付费实例无法直接释放，须先启动或走 API 释放，见[配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 空闲成本假设

- 默认按「实例持续运行、正常计费」估算空闲成本，不要把「暂停只付存储费」写进默认成本模型；先按「空闲窗口与唤醒延迟」的阈值与连接模式判断是否真的会暂停，未暂停的时间段仍按运行计费。
- Serverless 未开启自动启停：实例不会因空闲自动暂停，计算费用仍会发生；具体用量按 RCU 计费规则核实，另计存储费。
- Serverless 已开启自动启停且实际暂停：MySQL 文档称停止期间仅收存储资源费用、不收计算资源费用；PostgreSQL 文档称暂停时 RCU 为 0、不收计算费用，费用仍含存储。不同引擎/形态口径不同，其他计费项以计费项文档与账单为准。
- 常规实例核实支持人工暂停且实际暂停：计算/规格费用停止，但存储与备份费用仍计。
- 做成本假设前按官方计费文档核实暂停/自动启停的支持条件、开启状态、实际状态与计费项，不从简介口号推断。[计费项](https://help.aliyun.com/zh/rds/product-overview/billable-items-billing-methods-and-pricing)

## 折扣与省钱的边界

- 「最高节省成本 70%」是上限宣传，节省幅度取决于实际负载与空闲占比，不能对任意负载承诺；以实际计费规则与购买页价格比较。
- 节省计划是针对 RDS 按量付费项的折扣权益计划：简介给出对比按量付费，MySQL 可降低 20%–70%，PostgreSQL 与 SQL Server 可降低 15%–60%；这是区间而非固定折扣，且以持有相应权益为前提。计费项页列明弹性型（特惠版）和通用型节省计划可抵扣 RDS Serverless RCU，具体适用与折扣以购买页和权益条款为准。
- 「当前新老用户开通 RDS Serverless 实例均享受 5 折优惠」是限时活动，购买时以购买页核实，不写入长期成本假设。
- 倚天版「1 核 1GB / 1 核 2GB 包月 18 元 / 24 元」是特定规格促销示例，不是通用价格或可售白名单。
- 成本比较方法：在同一引擎、版本、地域与可用性前提下，用预期负载（含空闲窗口）分别套常规实例（按量或包年包月）与 Serverless 的实际计费规则比较；宣传百分比只作参考，不作承诺。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)

## 易错边界

- 把「支持 Serverless」当成所有引擎、版本、地域都支持，跳过组合核实。
- 以为选 Serverless 空闲就自动省钱，未核实自动启停是否开启（MySQL 默认关闭）。
- 把「部分实例可暂停」当默认能力，或把「暂停只付存储费」写进默认成本模型，忽略存储、备份等仍可能发生的费用。
- 混淆人工暂停与 Serverless 自动启停，或试图人工暂停 Serverless 实例。
- 把人工暂停当永久停机，忽略 MySQL 30 天、PostgreSQL 15 天的自动启动上限。
- 把「最高节省 70%」「5 折」当可承诺折扣或长期价格。
- 为获得 Serverless 放弃引擎、版本、地域或可用性硬约束，或未核实支持范围就按 Serverless 报价。
- 稳定负载盲目选 Serverless，或波动负载盲目固定大规格。
- 以为「间歇业务」必然触发自动暂停：空闲窗口短于暂停阈值，或有保活、探测连接时不会暂停。
- 忽略唤醒延迟对在线请求的影响，或把 RCU 上限设得低于业务峰值。
