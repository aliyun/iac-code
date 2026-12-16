# 云原生分布式数据库 PolarDB-X（DRDS）产品入口

云原生数据库 PolarDB 分布式版（简称 PolarDB-X）是阿里云面向高吞吐、大存储、低延时、易扩展和超高可用需求研发的云原生分布式数据库（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。本入口覆盖 PolarDB-X 1.0（DRDS）的数据库对象资源：`ALIYUN::DRDS::DrdsDB` 在已有实例上创建数据库，`DATASOURCE::DRDS::DrdsDB` 按库名只读查询既有数据库。DRDS 是 PolarDB-X 1.0 在 ROS 类型名中的历史标识。

## 核心选型

| 需求 | 结论 | 关键前提 |
| --- | --- | --- |
| 仅评估、选择或升级产品/实例形态 | 暂不声明 DrdsDB 资源 | 先在产品/实例层决策，见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md) |
| 在已有实例上创建数据库 | `ALIYUN::DRDS::DrdsDB` | 目标实例已存在并传入 `DrdsInstanceId`；资源不创建实例、账号、网络或底层存储；条件字段见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |
| 只读查询既有数据库属性 | `DATASOURCE::DRDS::DrdsDB` | 库已存在并传入 `DrdsDatabaseName`；无实例 ID 属性，不接管生命周期；字段见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |
| 迁移既有库配置前先只读核对现状 | 先只读查询并按官方释义记录基线 | 官方释义 `StorageType`＝拆分模式、`SplitMode`＝数据库类型；语义冲突未消解不推进迁移，查询不证明可原地更新或无损迁移，见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md) |
| 改既有库拆分、挂载实例、存储类型、库名、编码、账号或密码 | 不能靠原地更新建库资源属性完成 | 官方属性表 10 个属性允许更新均为“否”，见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) |
| 既有库由控制台/其他栈管理，栈更新后下游仍要最新库属性 | `RefreshOptions` 取值选 `Always` | 默认 `Never` 栈更新不重查；取值决策不改参数绑定，见[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) |
| 本栈创建后确需读取库属性 | 先创建，再按同一库名查询并建立依赖 | 创建资源没有 `Fn::GetAtt` 返回属性；字段与依赖核对见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |

**读取路径**：只读查询既有库并输出库属性时，[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)已含字段、参数绑定与返回属性语义，据此即可完成绑定与输出判断；专题已核实内容足以离线使用，不必为已收录的类型名、必填输入或返回属性释义联网“再确认一遍”。刷新取值或更新后旧值需判定时再读[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)；复用、同栈创建、依赖或排错时读[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)；迁移前记录只读基线读[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。域名解析失败即按当前环境无外网处理，不换工具或 URL 重试同一结论，未核实点按[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)记录。

## 关键边界

- `DrdsInstanceId`、`DrdsDatabaseName` 与底层 RDS 实例 ID 指向不同对象，不能互相替代；`DrdsDatabaseName`、`RefreshOptions` 只是数据源输入，创建资源没有这两个属性。字段、枚举、上限与返回属性见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- 输出库属性用 `Fn::GetAtt` 读数据源返回属性，不用输入参数替代；调用方指定输出引用资源自身时用 `Ref` 逻辑 ID。仅当调用方要求输出库属性或下游确需属性时才追加查询。
- 透明分布式、默认主键拆分、标准版原地升级企业版、集中式/分布式一体化、HTAP 和高可用属于产品/实例层能力，不是建库参数，也不是追加查询的理由。
- 调用方把业务名称映射到 DrdsDB 且要求只读、不接管生命周期时，该名称是资源逻辑 ID，不是 ROS 导入/接管功能；用数据源，不改用创建资源。
- 两个 DrdsDB 资源都不管理实例、账号、网络或底层存储的完整生命周期；相关前提由既有资源或调用方满足。本入口支撑产品选型、模板设计与离线结构判断，不表示实例库存、账号权限、部署可行性或运行时健康已验证。

## 按需专题

- [产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)：产品/实例形态、版本、规格、升级，或建库/只读资源选择未定。
- [能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)：字段类型、枚举、数量上限、返回属性与绑定前核对。
- [拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)：新库水平/垂直拆分、专属字段互斥与账号前提。
- [变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)：既有库配置变更能否原地更新。
- [迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)：迁移前返回属性语义、基线核对项与冲突处理。
- [刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)：`RefreshOptions` 默认/显式刷新与更新后输出。
- [创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)：复用、同栈创建、创建后查询、依赖与参数表达。
- [官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)：本地结论缺失、冲突或需核对目标环境 schema 时的官方资料入口。

资料入口：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/) · [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。通用 ROS 结构与参数语法见 [ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
