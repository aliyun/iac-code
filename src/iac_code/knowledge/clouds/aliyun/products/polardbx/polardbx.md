# 云原生分布式数据库 PolarDB-X（DRDS）产品入口

云原生数据库 PolarDB 分布式版（简称 PolarDB-X）是阿里云面向高吞吐、大存储、低延时、易扩展和超高可用需求的云原生分布式数据库（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。本入口覆盖 PolarDB-X 1.0（DRDS）的数据库与实例级账号资源：`ALIYUN::DRDS::DrdsDB` 在既有实例建库，`DATASOURCE::DRDS::DrdsDB` 只读查库，`ALIYUN::DRDS::Account` 创建实例级账号。

## 核心选型

| 需求 | 结论 | 关键前提 |
| --- | --- | --- |
| 仅评估、选择或升级产品/实例形态 | 暂不声明 DrdsDB 资源 | 见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md) |
| 在已有实例上创建数据库 | `ALIYUN::DRDS::DrdsDB` | 目标实例已存在并传入 `DrdsInstanceId`；条件字段见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |
| 建库时底层 RDS 仍在创建中，还是复用已就绪 RDS | `DbInstanceIsCreating` 分别取 `true`、`false` | 按发起时 RDS 状态定值，见[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md) |
| 在已有实例上创建实例级账号 | `ALIYUN::DRDS::Account` | 实例已存在并传入 `InstanceId`；只引用既有账号名时不声明本资源，见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md) |
| 既有账号配置想迁入模板管理 | 先区分仅引用、同名新建与真正接管 | 同名声明不等于接管，未核实前保留旧账号与原访问路径，见[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md) |
| 只读查询既有数据库属性 | `DATASOURCE::DRDS::DrdsDB` | 库已存在并传入 `DrdsDatabaseName`；无实例 ID 输入，不接管生命周期，见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |
| 迁移前先只读核对既有库基线 | 按官方释义记录基线 | `StorageType`＝拆分模式、`SplitMode`＝数据库类型；冲突未消解不推进迁移，见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md) |
| 既有垂直拆分库迁入模板并切换访问 | 先逐实例逐库核对账号权限与清单 | 账号逐实例每库有权限证据；实例≤5、每实例库≤5；缺一即停手，见[垂直拆分迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md) |
| 改既有库拆分、挂载实例、存储类型、库名、编码、账号或密码 | 不能靠原地更新建库资源属性完成 | 官方 10 个属性允许更新均为“否”，见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) |
| 改账号密码、描述、授权库、权限或账号名/实例 | 按官方“允许更新”列逐项判定（限本栈账号） | 密码、描述可原地；账号名、实例与增删授权库不可；子项差异见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md) |
| 库可能栈外变更需持续核对，还是一次性读基线 | 前者显式 `RefreshOptions` 取 `Always`，后者保留默认 `Never` | 默认 `Never` 栈更新不重查，`Always` 每次重查；不改参数绑定，见[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) |
| 查询输出被误当库名、实例 ID 或回填输入 | 先对照官方释义纠正绑定 | `DrdsDatabaseName` 是库名；`Schema`、`InstRole` 语义不同，见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md) |
| 创建后确需读取库属性 | 先创建，再按同一库名查询并建立依赖 | 建库资源无 `Fn::GetAtt` 返回属性；字段与依赖见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md) |

**读取路径**：选型读本页和[能力页](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；垂直迁入先读[垂直拆分迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)，再读账号、基线与变更；其余按上表或索引。

## 关键属性约束

[`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 官方规定：`DrdsInstanceId` 必填；`Type` 取 `HORIZONTAL`/`VERTICAL`；水平拆分用 `RdsInstance`（最多 5 个 RDS 实例），垂直拆分用 `InstDbName`（最多 5 个 RDS 实例，每项 `DbInstanceId` 的 `ShardDbName` 最多 5 个库）＋`AccountName`（须拥有所有相应 RDS 库访问权限）；全部属性（含 `InstDbName` 子属性）允许更新均为“否”，`Fn::GetAtt` 无返回属性。[`ALIYUN::DRDS::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) 必填 `InstanceId`、`DrdsAccountName`、`Password`、`DbPrivileges`（1–1000 项）；[`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) 只读，必填输入 `DrdsDatabaseName`。字段细节见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 关键边界

- `DrdsInstanceId`、`DrdsDatabaseName` 与底层 RDS 实例 ID 指向不同对象，不能互相替代。
- 输出库属性用 `Fn::GetAtt` 读数据源返回属性，不用输入参数替代；调用方指定输出引用资源自身时用 `Ref` 逻辑 ID。
- 账号资源字段与返回属性自成一套；与建库账号字段的变更结论不可互套。
- 透明分布式、默认主键拆分、标准版原地升级企业版、HTAP 与高可用等属产品/实例层能力，不是建库参数或追加查询的理由。
- 调用方把业务名称映射到 DrdsDB 且要求只读、不接管时，该名称是资源逻辑 ID，不是 ROS 导入/接管功能；用数据源，不改用创建资源。
- 两个 DrdsDB 资源不管理实例、账号、网络或底层存储（实例级账号归 `ALIYUN::DRDS::Account`）；前提由既有资源或调用方满足，模板不证明实例库存、账号权限或运行时健康。

## 按需专题

- [产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)：产品/实例形态边界。
- [能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)：字段、枚举与返回属性。
- [拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)：拆分字段组合。
- [建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)：新建/复用 RDS 取值。
- [变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)：既有库能否原地更新。
- [账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)：账号前提与变更。
- [既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)：引用/新建/接管区分。
- [迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)：返回属性语义。
- [垂直拆分迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)：权限覆盖与停手。
- [刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)：刷新取值与输出。
- [DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)：误绑定排查。
- [创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)：复用、创建与依赖。
- [官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)：核对入口与边界。
