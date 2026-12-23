# PolarDB-X 产品形态选择与数据库操作前置判断

本页补充产品/实例层能力细节与跨层对照；形态/升级选型结论见[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)，不代选规格、版本或升级方案，不展开数据库对象字段。依据：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)、[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

## 形态能力细节

以下能力属产品/实例层，影响形态与部署选择，不是建库字段（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）：

- **架构与容量**：存储计算分离的 Shared-Nothing 架构，可按业务需要分层规划容量；分布式线性扩展基于一致性 Hash 分区策略做负载均衡与热点抑制，扩展过程保持计算下推与数据一致性、业务零感知。
- **高可用**：自研 X-Paxos 多数派共识（每次写入需超过半数节点确认），RPO=0、RTO < 10 秒；部署形态含同城单机房 3 副本、同城三机房 3 副本、两地三中心 5 副本，按可用性目标在实例层选择。
- **兼容与迁移成本**：全面兼容 MySQL 生态（SQL 语法、事务行为、生态工具），从单机 MySQL 迁入只需少量代码改造；透明分布式的默认主键拆分让业务摆脱对分区键设计的依赖（主键设计提醒见下文）。
- **HTAP 与数据流转**：冷数据归档（TTL）、列存索引（CCI）、行存列存一体；全局 Binlog 解决各节点数据向下游流转，全局一致性备份解决各节点备份时间差造成的恢复一致性问题。
- **升级后的扩展方式**：标准版原地升级企业版后，分布式组件无缝对接原有数据节点进行扩展；内核一体化，用分布式技术优化集中式。

## 产品能力与数据库对象的层级边界

| 官方产品能力 | 归属层级 | 对数据库对象资源的含义 |
| --- | --- | --- |
| 透明分布式、默认主键拆分 | 产品/实例能力 | 不是 `DrdsDB` 属性，不能映射为 `Type` 的拆分方式，也不能通过建库参数开启或关闭 |
| 标准版原地升级（无损）为企业版 | 实例/版本生命周期操作 | `DrdsDB` 不执行升级；先在产品/实例层完成形态与版本前提，再在目标实例上操作数据库 |
| 集中式与分布式一体化、HTAP 能力 | 产品架构能力 | 不进入建库字段；不要为表达这些能力添加未核实字段 |
| 金融级高可用等部署形态 | 产品/实例方案 | 与数据库对象资源分开决策；数据源返回属性也不能证明部署形态达标 |

`DbInstType` 表示存储实例类型，`Type` 表示新库水平/垂直拆分方式；官方枚举、条件字段与数据源返回清单见[1.0 字段与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。二者不承载标准版/企业版、透明分布式或升级状态，`DbInstanceIsCreating` 也不是升级开关。默认主键拆分可简化迁移，但仍需按业务合理设计主键以避免性能瓶颈；这是应用/表设计判断，不是建库参数。`SplitMode`/`StorageType` 等已核实返回属性属于数据库对象结果，不用于推断实例升级状态或产品形态。标准版升级企业版的操作前提、影响和步骤未包含在上述 ROS 资源正文中，需要时从官方产品文档或实例侧资源进入，不在本页推断。

## 容易踩什么坑

- **把产品能力写成建库参数**：不要凭产品术语改造 `Type`、`DbInstType` 或新增字段。
- **把建库当作升级动作**：标准版原地升级企业版在实例/产品层处理；产品层“无损升级”不是库配置迁移的结论。
- **为了“验证能力”追加数据源**：`DATASOURCE::DRDS::DrdsDB` 查询既有库属性，不是产品能力验收工具；无输出或下游引用需求时不要添加。
