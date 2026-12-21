# 云原生分布式数据库 PolarDB-X 产品入口

PolarDB-X（云原生数据库 PolarDB 分布式版）面向高吞吐、大存储、低延时、易扩展、超高可用的业务增长场景，采用集中式/分布式一体化架构：标准版 100% 兼容原生 MySQL，企业版高度兼容 MySQL；需要分布式扩展时，标准版可原地无损升级为企业版，无需数据迁移与应用改造（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。

## 短路选型与查阅顺序

先按目标选资源与专题，再读唯一命中页；前一步未通过不进入后一步，停手即给停手结论和未明点，不为补流程追加查询、遍读其他专题或全库检索。

- **形态、适用场景或标准版→企业版升级**：首段能力与形态边界足以作答，不声明建库资源，不进 `Mode`、字符集与账号授权；需能力细节或跨层对照才读[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。
- **已有 2.0 数据库要把现状写入模板、调整配置或保护旧库**：仅读[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)；按其决策顺序先判不可原地更新项，命中即停手、不提交栈更新、不为归属查清单，仅剩可更新项才核本栈归属、未明停手，已核实才按允许项更新，清单仅按需读现状、不证明归属；作答按此顺序给出各步停手条件与该专题入口。
- **只读盘点既有 2.0 数据库、为输出或下游取库名/详情**：读[数据库清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/database-list-query.md)，不建库、不配账号、不接管库/账号/实例生命周期。
- **由本栈在已有 2.0 实例上新建数据库，含创建时设置字符集、`Mode`、描述或账号授权**：读[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)；该页已含类型、字段绑定与返回核对，先读完该页再判定缺口，无本地缺口或目标环境冲突时不另读资料核对页、不并行发起官方检索或 `GetResourceType`。调用方未明确目标库已存在时不读迁移专题、不查清单证明归属。实例不存在、实例代际或对象路径未核实即停手。
- **只读盘点既有 DRDS 实例、为输出或下游取实例 ID/属性**：读[DRDS 实例清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/instance-list-query.md)，不建库、不配账号、不接管实例生命周期；清单返回多条且下游要求主实例/只读实例、`InstRole` 缺失或多候选，或疑似把 `MasterInstanceId`、`OrderInstanceId` 当实例 ID 时，续读[实例主从角色与 ID 选择排查](knowledge://clouds/aliyun/products/polardbx/instance-role-id-troubleshooting.md)；输入误绑与类型/输出属性错误也先由该专题分流，未出现字段缺口、取值冲突或目标环境差异时不转资料核对页。
- **1.0（DRDS）建库、读库或账号操作**：直接按下方资源行命中对应专题，不套用 2.0 字段或可更新性结论。

资源行已给出各类型对应专题；命中后先读该专题，已收录字段、枚举与返回属性直接采用，不为复证重复发起联网检索或 `GetResourceType`。调用方只给通用模板约束而不新增产品字段、枚举或目标环境差异时，直接采用已命中专题的产品结论并按调用方约束核对，不因调用方专用词未命中而检索知识库或转读核对页。确有本地未覆盖、与目标环境冲突或需确认当前环境支持性时，才读[资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)定位官方定义或 `GetResourceType`，并按该页核对与停手规则处理；同一缺口无新增条件不重复检索，一次失败不推断不支持。

## 资源选型与关键约束

建库依赖已有实例，不创建实例/网络/底层存储、不执行形态升级；只读清单走数据源，不建库、不接管对象或实例生命周期；两代实例、库名、模式/拆分标识不互套；模板不证明实例库存、账号权限或运行时健康。

- [`ALIYUN::PolarDBX::Database`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)：由本栈在已有 2.0 实例上创建数据库，并在创建时设置字符集、`Mode`、描述或账号授权，依赖调用方提供实例 ID；不是既有库导入或接管工具。全新建库与创建时配置读[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)；仅当调用方明确既有库要迁配置或保护旧库才读[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)。
- [`DATASOURCE::PolarDBX::Databases`](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)：已有 2.0 实例上只读查询数据库清单，不建库、不配账号、不接管库/账号/实例生命周期；必填 `DBInstanceId` 指向既有实例，可选库名、刷新与名称/详情输出选择见[数据库清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/database-list-query.md)。
- [`DATASOURCE::DRDS::DrdsInstances`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances)：只读查询既有 1.0（DRDS）实例清单，供输出或下游绑定实例 ID/属性；`Type`/`Description`/`ResourceGroupId` 筛选、`Never`/`Always` 刷新与 `InstanceIds`/`Instances` 输出判定见[实例清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/instance-list-query.md)；主从角色与 ID 误用排查见[实例主从角色与 ID 选择排查](knowledge://clouds/aliyun/products/polardbx/instance-role-id-troubleshooting.md)。
- [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)：已有 1.0 实例上建库，生命周期归本栈，依赖 `DrdsInstanceId`；无 `Fn::GetAtt` 返回，读库属性另接数据源。按需：[字段边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)、[拆分](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)、[时序](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)、[创建后查询](knowledge://clouds/aliyun/products/polardbx/database-operations.md)、[变更](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)、[故障](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)。
- [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)：只读查询既有库，不接管生命周期；按 `DrdsDatabaseName` 查询、无实例 ID 输入，库名经 `Fn::GetAtt` 读返回。按需：[刷新与输出](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)、[迁移基线](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。
- [`ALIYUN::DRDS::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)：已有实例上创建实例级账号并声明库权限，不建库；目标库须已存在或同栈建库提供。必填/授权/返回/可更新性见[账号创建与变更](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)；报错见[账号故障](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)。

1.0 栈外既有库/账号迁入先分仅引用、同名新建、栈纳管，未核实接管前保护旧对象与访问路径：[1.0 既有库迁入](knowledge://clouds/aliyun/products/polardbx/database-existing-migration.md)、[垂直拆分迁入](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)、[既有账号迁入](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)。
