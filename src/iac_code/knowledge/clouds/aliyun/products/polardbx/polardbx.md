# 云原生分布式数据库 PolarDB-X 产品入口

云原生数据库 PolarDB 分布式版（简称 PolarDB-X）是阿里云面向高吞吐、大存储、低延时、易扩展与超高可用的云原生分布式数据库（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。建库有两条路径：PolarDB-X（2.0）用 `ALIYUN::PolarDBX::Database` 在已有实例上建库（`Mode` 可选 `auto`/`drds`）；PolarDB-X 1.0（DRDS）建库、按库名只读查询与实例级账号用下表 DRDS 资源。这些资源都不创建实例、网络或底层存储。

## 按需查阅

- 按需求取选型表一行，只读该行点名的专题；入口与该专题已给出的字段、取值、绑定与返回属性结论可直接采用，本页索引即本目录专题全集。
- 本栈新建库或账号、无失败与变更诉求：按“关键约束”对应行与建库模式专题确定必填、模式与授权即可；DrdsDB 与数据源专题只在字段、绑定、拆分或时序未决时读。
- 由栈新建或创建时配置数据库用创建资源；只读既有库属性才用 `DATASOURCE::DRDS::DrdsDB`，两者不可互相顶替。
- 失败、更新不生效或既有配置迁入：按选型表对应行直达单专题（账号故障按①来源→②阶段→③现象）；环境未核实即停手，不改模板试探。
- 专题未覆盖、与官方资源定义冲突或需确认目标环境时，按[资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)查官方定义、实时 `GetResourceType` 或控制台，并保留未核实点。

## 核心选型与直达查阅

| 需求 | 选择 | 先核对与直达 |
| --- | --- | --- |
| 仅评估、选择或升级产品/实例形态 | 暂不声明建库资源 | 见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md) |
| 在已有 PolarDB-X（2.0）实例上建库、希望建表少写分区语法 | `ALIYUN::PolarDBX::Database` | 按是否接受自动分区选 `Mode`，主键仍需设计；路径未核实即停手。见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md) |
| 在已有 PolarDB-X 1.0（DRDS）实例上建库 | `ALIYUN::DRDS::DrdsDB` | 传入已存在实例的 `DrdsInstanceId`，生命周期归本栈；字段/拆分/时序未定才读[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)、[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)、[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md) |
| 只读查询既有数据库属性 | `DATASOURCE::DRDS::DrdsDB` | 传入 `DrdsDatabaseName`，无实例 ID 输入、不接管生命周期；刷新见[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) |
| 栈外既有库配置迁入模板并保护旧库 | 只读引用选数据源；栈纳管未核实即停手保旧库与访问路径 | 同名建库/改模板不等于接管；见[既有库迁入与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-migration.md)、[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)、[垂直拆分迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md) |
| 调整既有 DRDS 库拆分、挂载、存储、库名、编码或账号密码 | 不能靠改模板属性原地更新 | 属性均不可更新，替代路径见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) |
| 在已有实例上创建实例级账号 | `ALIYUN::DRDS::Account` | 传入已存在实例的 `InstanceId`，只声明权限不建库；按“关键约束”账号行处理即可 |
| 既有账号配置迁入模板 | 先区分仅引用、同名新建与真正接管 | 未核实接管前保留旧账号与访问路径，见[既有账号迁入与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md) |
| 账号创建/更新失败、更新不生效或绑定/类型/输出报错 | 按①来源→②阶段→③现象分流，命中单行即止 | ①非本栈/未核实→上行既有账号迁入；②未失败只评估能否改→关键约束账号行的变更专题；③已失败/报错→[账号故障排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)；环境未核实即停手 |
| 建库/查库输出被误当库名、实例 ID 或连接信息 | 先按官方释义纠正绑定 | 见[DrdsDB 故障排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md) |
| 本栈创建后确需读取库属性 | DRDS 先创建再同库名查询并建立依赖 | DRDS `DrdsDB` 无 `Fn::GetAtt`，见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)；`PolarDBX::Database` 可直接 `Fn::GetAtt` 读 `DatabaseName`；不读返回属性时不追加数据源 |

## 关键约束

- [`ALIYUN::PolarDBX::Database`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database) 必填 `DBInstanceId`、`DatabaseName`、`CharacterSetName`、`Accounts`（每项必填 `AccountName`+`AccountPrivilege`，权限 `ReadWrite`/`ReadOnly`/`DMLOnly`/`DDLOnly`，不套 DRDS 缩写）；`Mode` 选 `auto`（建表无需分区键）或 `drds`（需专用分库分表语法），auto 仍需设计主键；字符集与模式建库后不可改，须建库前定，库级授权可后续更新。详见[模式与授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)。
- [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 唯一必填 `DrdsInstanceId`；拆分字段组合、数量上限与更新边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)、[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；`Fn::GetAtt` 无返回，读库属性须另接数据源。
- [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) 只读：唯一必填输入 `DrdsDatabaseName`；库名经 `Fn::GetAtt` 读返回属性，不回显输入参数。
- [`ALIYUN::DRDS::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) 必填仅 `InstanceId`、`DrdsAccountName`、`Password`（String）与 `DbPrivileges`（List，1–1000 项，子项 `DbName`/`Privilege` 必填）；`Privilege` 取值说明列出 `R`/`W`/`DDL`/`DML`（非完整白名单）；`Fn::GetAtt` 返回 `DbPrivileges`、`Description`、`DrdsAccountName`、`Host`、`AccountType`，不含 `Password`，账号名等经 `Fn::GetAtt` 读取，不用 `Ref`/回显。可更新性见[账号变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)；字段/可更新结论不套到 DrdsDB 的 `AccountName`/`Password`。

## 关键边界

- `DrdsInstanceId`、`DrdsDatabaseName` 与底层 RDS 实例 ID 指向不同对象；`PolarDBX::Database` 的 `DBInstanceId`/`DatabaseName`/`Mode` 与 DRDS 的 `DrdsInstanceId`/`DbName`/`Type` 不互套，建库路径未核实即停手。
- 产品/实例层能力（透明分布式、默认主键拆分、升级、HTAP、高可用）不是建库参数或追加查询的理由。
- 模板不证明实例库存、账号权限或运行时健康。
