# PolarDB-X 产品形态选择与数据库操作前置判断

本页区分 PolarDB-X 的产品/实例形态需求与既有实例上的数据库对象操作，不是建库或查询的默认前置：仅当需求涉及产品/实例形态，或资源选择未定（建库还是只读查询未写明）时读取；调用方已写明在既有实例上建库或按库名只读查询时跳过本页，触发前提与替代路径见下节。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)；数据库对象字段与返回值边界见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；复用、创建与查询衔接见 [PolarDB-X 数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。依据：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)、[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

## 何时读本页（触发前提）

本页只在需求涉及产品/实例形态（透明分布式、升级、规格、高可用等），或资源选择未定（调用方没写明是建库还是只读查询）时读取。调用方已写明在既有 PolarDB-X 1.0 实例上建库、或按库名只读查询既有库时跳过本页：直接按[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)的对象层路径，在[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)核对创建时条件字段与依赖；只有出现既有库变更诉求时才转[数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。实例已存在、`DrdsInstanceId` 由调用方提供这一前提不依赖本页，入口选型表与能力页均已写明。

## 命中触发后的分层排除（按决策先后）

进入本页时按顺序逐项排除；任一层未完成时先留在该层，不填 DrdsDB 参数：

1. **产品/实例形态需求**：需求提到透明分布式、默认主键拆分、标准版原地升级企业版、集中式/分布式一体化、HTAP、金融级高可用或实例版本/规格时，先在产品/实例层决策。该层决策使用官方产品说明和实例侧资料；本页只划清边界，不代选规格、版本或升级方案。产品文档提到的能力不是追加查询的理由；是否查询由输出或下游引用需求决定。
2. **实例前提**：进入数据库对象操作前，目标 PolarDB-X / DRDS 实例必须已存在，且由调用方提供 `DrdsInstanceId`。`ALIYUN::DRDS::DrdsDB` 不创建实例、账号、网络或底层存储，也不能补救实例不存在或版本不满足的问题。
3. **对象操作需求**：只有需求是在该实例上创建数据库对象，或读取既有数据库属性时，才进入资源选择。若当前目标只是选型、升级或评估产品能力，没有数据库对象创建/读取需求，则不声明这两个 DrdsDB 资源。

全部排除后进入数据库对象层：数据库对象已存在且仅需读取属性时，仅用 `DATASOURCE::DRDS::DrdsDB`；数据库生命周期由本栈管理或调用方明确要求创建/创建时配置时，用 `ALIYUN::DRDS::DrdsDB`。新建库再确定水平/垂直拆分与条件字段，见 [PolarDB-X 数据库拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；创建后才需要属性时，先创建、再按同一库名查询并建立依赖，见 [PolarDB-X 数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。返回值只从数据源的已核实返回属性获取，不要用查询结果反推产品形态，清单见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 产品能力与 DrdsDB 操作的对照

| 官方产品能力 | 归属层级 | 对 DrdsDB 资源的含义 |
| --- | --- | --- |
| 透明分布式、默认主键拆分 | 产品/实例能力 | 不是 `DrdsDB` 属性，不能映射为 `Type` 的 `HORIZONTAL` / `VERTICAL`，也不能通过建库参数开启或关闭 |
| 标准版原地升级（无损）为企业版 | 实例/版本生命周期操作 | `DrdsDB` 不执行升级；先在产品/实例层完成形态与版本前提，再在目标实例上操作数据库 |
| 集中式与分布式一体化、HTAP 能力 | 产品架构能力 | 不进入建库字段；不要为表达这些能力添加未核实字段 |
| 金融级高可用等部署形态 | 产品/实例方案 | 与数据库对象资源分开决策；数据源返回属性也不能证明部署形态达标 |

`DbInstType` 的官方资源枚举为 `RDS`、`POLARDB`，表示数据库使用的存储实例类型，不是标准版/企业版或产品升级状态；不要把产品形态词汇填入该属性，也不要把 `DbInstanceIsCreating` 当作升级开关。官方产品说明还提醒，默认主键拆分可简化迁移，但仍需根据业务特点合理设计主键以避免性能瓶颈；这是应用/表设计判断，不是 `DrdsDB` 建库参数或数据源查询条件。`Type` 仅表示新库的水平/垂直拆分方式，字段组合见 [PolarDB-X 数据库拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。

## 容易踩什么坑

- **把产品能力写成建库参数**：透明分布式和默认主键拆分属于产品层能力；官方 `DrdsDB` 资源正文没有对应属性。不要凭产品术语改造 `Type`、`DbInstType` 或新增字段。
- **把建库当作升级动作**：标准版原地升级企业版应在实例/产品层处理；`DrdsDB` 只是在已有实例上创建数据库对象。
- **把存储类型当作产品版本**：`DbInstType=RDS/POLARDB` 表达底层存储实例类型，不表达标准版/企业版或透明分布式能力。
- **为了“验证能力”追加数据源**：`DATASOURCE::DRDS::DrdsDB` 查询的是既有库属性，不是产品能力验收工具；无输出或下游引用需求时不要添加。
- **跨层推断返回值**：`SplitMode`、`StorageType` 等已核实返回属性属于数据库对象结果，属性语义以官方文档为准，不用于推断实例升级状态或产品形态。
- 标准版升级企业版的操作前提、影响和步骤未包含在上述 ROS 资源正文中；需要时从官方产品文档或实例侧资源进入，不在本页推断。
