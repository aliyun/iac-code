# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）

AnalyticDB 是阿里云自研的云原生实时数据仓库：从 OLTP 数据库和日志文件实时写入数据，秒级完成 PB 级分析；存算分离、存储按量付费、计算弹性伸缩，离线处理与在线分析资源隔离，兼容 MySQL、PostgreSQL 与 Spark 生态（[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)）。

本页是 AnalyticDB 的 ROS 产品入口，覆盖为数仓版 MySQL 集群与湖仓版集群创建数据库账号的 `ALIYUN::ADB::Account` 与 `ALIYUN::ADBLake::Account`，以及把湖仓版已有数据库账号绑定到资源组的 `ALIYUN::ADBLake::ResourceGroupAccountBinding`。产品级生态兼容不扩大本页资源适用范围；跨引擎或跨形态复用前先看[确认 AnalyticDB 账号适用边界](knowledge://clouds/aliyun/products/adb/adb-account-scope.md)。集群实例等其他资源类型不在本页范围，用前查对应官方 schema 或 ROS `GetResourceType`，不凭产品名虚构类型名。

## 核心选型：按目标引擎、集群形态与资源组需求选资源

- 生态兼容与资源适用范围分开判定：先确认目标集群的实际引擎、产品系列与集群 ID，再按对应官方 ROS 资源或账号管理文档核对创建能力、必填字段与返回属性。数仓版 MySQL 集群用 `ALIYUN::ADB::Account`，湖仓版集群用 `ALIYUN::ADBLake::Account`；PostgreSQL 兼容分析或 Spark 作业接入不能只凭产品总览沿用本页，判定与查证入口见[账号适用边界专题](knowledge://clouds/aliyun/products/adb/adb-account-scope.md)。
- `ALIYUN::ADB::Account` 用于创建数仓版 MySQL 数据库集群账号，必填 `AccountName`、`AccountPassword`、`DBClusterId`，`AccountDescription` 与 `AccountType` 可选；`Fn::GetAtt` 可取 `AccountName`、`AccountType`、`DBClusterId`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- `ALIYUN::ADBLake::Account` 用于创建湖仓版数据库账号，必填 `AccountName`、`AccountPassword`、`AccountType`、`DBClusterId`、`Engine`，`AccountDescription` 与 `RamUser` 可选；`Fn::GetAtt` 仅可取 `AccountName`，对其取 `DBClusterId` 或 `AccountType` 不合法（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- `ALIYUN::ADBLake::ResourceGroupAccountBinding` 用于把资源组与数据库用户绑定：`AccountName`、`DBClusterId`、`GroupName` 均必填，普通账号与高权限账号均可绑定，`Fn::GetAtt` 仅返回 `GroupName`。适用对象按 ADBLake 资源定义与目标集群核对，不凭产品总览推断；它不创建资源组、账号或集群，也不授予数据库权限。需要把业务账号关联到专用资源组以隔离在线分析与离线处理时，不能只建账号，创建期选用条件见[为 AnalyticDB 湖仓账号绑定资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。
- 三类资源职责、必填与输出集合不同：账号资源负责创建登录账号，绑定资源只表达数据库账号与资源组的关联，不能因名称相近互换写法或类比补字段。取值全部经参数引用传入且不改账号类型时，按本页清单核对引用即可；写字面账号名/密码、选账号类型或引擎时读[创建数据库账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)。
- 业务读写通常选 `Normal`（普通账号，需单独授权）；`Super`（高权限账号）一个集群只能创建一个，适合管理而非承载业务，权限与配额细节见账号专题。数仓版 `AccountType` 可选且已核实来源未给出服务端默认值，需要确定类型时显式写入。

## 依赖与关键约束

- 账号资源不创建集群：`DBClusterId` 指向已存在且形态匹配的集群，或引用同栈集群资源可返回集群 ID 的 `Ref`/`Fn::GetAtt` 表达式。复用还是同栈创建、集群引用与依赖边界见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 资源组绑定的前置对象须已存在：`DBClusterId` 指向目标 ADBLake 集群，`AccountName` 与 `GroupName` 指向同一环境中的既有数据库账号与资源组；同栈创建时用可返回名称或集群 ID 的引用形成依赖。绑定不补建对象、不代替授权，前置核对见[为 AnalyticDB 湖仓账号绑定资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。
- 湖仓版 `Engine` 由目标集群引擎决定，已核实 schema 仅列 `AnalyticDB` 与 `Clickhouse`；不要给 `ALIYUN::ADB::Account` 类比添加 `Engine`，也不要把 PostgreSQL 或 Spark 当作账号资源取值。
- 密码属敏感输入，经 `NoEcho: true` 参数传入，不硬编码、不回显；账号名与密码的字面取值规则见账号专题。
- 外部输入参数按调用方点名取舍：要求「必填、无默认值」时不写 `Default` 即为必填；`Required` 仅在前端体现效果、不影响参数验证，未逐字点名不补写，口径见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 存量账号只改某一项配置或换集群迁移：先用目标资源类型的官方更新矩阵判断是否触发替换，可改与须保留是两类判断；逐项矩阵、最小差异更新、授权与连接恢复、迁移路径见[账号变更与迁移专题](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。新建账号不读该专题。
- 输出按调用方点名取舍：未点名时不添加；取账号或绑定属性时，`Fn::GetAtt` 只能使用目标资源可用输出清单中的属性，不要用资源自身 `Ref` 或参数替代。资源组绑定同理，只可取官方列出的 `GroupName`。
- 必填性、枚举、长度与字符等字段约束被截断、未覆盖或有疑问时，不凭记忆或跨资源类比补齐，先查目标资源官方 schema 与产品文档，查证入口见集群专题。

## 相关页面

- [确认 AnalyticDB 账号适用边界](knowledge://clouds/aliyun/products/adb/adb-account-scope.md)
- [为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)
- [为 AnalyticDB 湖仓账号绑定资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)
- [关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)
- [变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)

本产品字段取舍与约束以本页和上述专题为准；ROS 通用模板与参数规范不在本产品目录，需要时查 [ROS 官方文档](https://help.aliyun.com/zh/ros/)。
