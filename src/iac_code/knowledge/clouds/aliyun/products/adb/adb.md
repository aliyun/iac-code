# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）

AnalyticDB 是阿里云自研的云原生实时数据仓库：从 OLTP 数据库和日志文件实时写入数据，秒级完成 PB 级分析；存算分离、存储按量付费、计算弹性伸缩，离线处理与在线分析资源隔离，兼容 MySQL、PostgreSQL 与 Spark 生态（[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)）。

本页是 AnalyticDB 的 ROS 产品入口，覆盖为已有集群创建数据库账号的 `ALIYUN::ADB::Account`（数仓版）与 `ALIYUN::ADBLake::Account`（湖仓版）。集群实例等其他资源类型不在本页范围，用前查对应官方 schema 或 ROS `GetResourceType`，不凭产品名虚构类型名。

## 核心选型：按集群形态选账号资源

- 数仓版集群用 `ALIYUN::ADB::Account`：必填 `AccountName`、`AccountPassword`、`DBClusterId`，`AccountType` 可选；`Fn::GetAtt` 可取 `AccountName`、`AccountType`、`DBClusterId`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 湖仓版集群用 `ALIYUN::ADBLake::Account`：除上述三项外还必填 `AccountType` 与 `Engine`；`Fn::GetAtt` 仅可取 `AccountName`，对其取 `DBClusterId` 或 `AccountType` 不合法（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 两类资源必填与输出集合不同，不能因名称相近互换写法或类比补字段。取值全部经参数引用传入且不改账号类型时，按本页清单核对引用即可；写字面账号名/密码、选账号类型或引擎时读[创建数据库账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)。
- 业务账号默认选 `Normal`（普通，需手动授权）；`Super`（高权限）一个集群只能创建一个，不承载业务，权限与配额细节见账号专题。

## 关键约束与操作判断

- 账号资源不创建集群：`DBClusterId` 指向已存在且形态匹配的集群。复用还是同栈创建、`Ref`/`Fn::GetAtt`/`Condition` 写法、参数层校验与交付核对见[集群依赖与核对专题](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 密码属敏感输入，经 `NoEcho: true` 参数传入，不硬编码、不回显；账号名与密码的字面取值规则见账号专题。
- 参数层校验按调用方点名取舍：未点名取值限制时不把资源 schema 约束镜像进 `Parameters`，细节见[集群依赖与核对专题](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 存量集群只改账号某一项配置或换集群迁移：先用目标资源类型的官方更新矩阵划定可改字段，可改与须保留是两类判断，不能互相替代；维护性更新以变更前模板为基线，只改用户点名的属性，不顺手规范化或重写。账号逻辑 ID 与未请求改动的属性、资源、参数、输出一律原样保留，尤其不得顺手改变更即触发替换的账号名、账号类型、集群 ID、引擎。触发替换的改动须先备好授权与连接恢复清单，再在「直接替换」与「先并行新建再切换、后下线」之间选路径。逐项矩阵、最小差异保留与核对、所改属性波及的引用、替换风险、恢复清单与路径条件见[账号变更与迁移专题](knowledge://clouds/aliyun/products/adb/adb-account-change.md)；新建账号不读该专题。
- 必填性、枚举、长度与字符等字段约束被截断、未覆盖或有疑问时，不凭记忆补齐，按集群专题的查证顺序与临时故障口径处理。

## 相关页面

- [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)

通用模板规范按需查阅；本产品字段取舍与约束以本页和上述专题为准，不必通读通用页。
