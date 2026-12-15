# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）

AnalyticDB 是阿里云自研的云原生实时数据仓库：支持从 OLTP 数据库和日志文件实时写入数据，秒级完成 PB 级数据分析；存算分离架构下存储按量付费、计算弹性伸缩，离线处理与在线分析资源隔离，兼容 MySQL、PostgreSQL 与 Spark 生态（[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)）。

本页是 AnalyticDB 的 ROS 产品入口，覆盖数据库账号资源 `ALIYUN::ADB::Account`（数仓版集群）与 `ALIYUN::ADBLake::Account`（湖仓版集群），用于为已有集群创建数据库登录账号。集群实例等其他资源类型不在本页范围，使用前查询对应资源类型的官方 schema 或 ROS `GetResourceType`，不凭产品名虚构类型名，也不据本页约束删除模板中既有的其他资源。

## 核心选型：按集群形态选账号资源

- 数仓版（AnalyticDB MySQL）集群的账号用 `ALIYUN::ADB::Account`，必填 `AccountName`、`AccountPassword`、`DBClusterId`，`AccountType` 可选（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 湖仓版（Lake）集群的账号用 `ALIYUN::ADBLake::Account`，除上述三项外还必填 `AccountType` 与 `Engine`，`Engine` 合法值只有 `AnalyticDB` / `Clickhouse` 且区分大小写（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 两者必填集合与可用输出集合都不同：数仓版可 `Fn::GetAtt` `AccountName` / `AccountType` / `DBClusterId`，湖仓版仅 `AccountName`。不能因名称相近互换写法或类比补字段；命名、密码、引擎、更新行为与输出清单见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。
- 账号类型取舍：`Super`（高权限）一个集群只能创建一个，`Normal`（普通）账号有数量配额且需手动授权，不要把特权账号当默认选择；权限、配额与创建渠道判断见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)。

## 关键约束与操作判断

- 账号资源不创建集群：必填 `DBClusterId` 指向一个已存在的集群，且集群形态须与账号资源匹配。复用已有集群还是同栈创建、条件创建、引用写法与配置故障排查见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 湖仓版账号密码通过 8–32 位长度校验不等于合规，还须按“长度 → 四类取三类 → 官方特殊符号集合”逐项核对，未列出标点不默认计入特殊字符类；数仓版按自身 schema 核对，排查与敏感输入处理分别见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)和[集群专题](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 改账号名、账号类型、引擎或所属集群不能原地更新，密码轮转可以直接更新栈；替换重建的影响见账号专题的更新行为一节。
- 只补必填、条件必填与用户明确要求的属性，不主动补齐 `AccountDescription`、`RamUser` 等可选项；字段未覆盖或不确定时先查官方 schema，不臆造。

## 资料核对边界

- 两类账号的必填性、枚举、约束、更新行为与输出分别以其官方资源文档或 ROS `GetResourceType` 为准；摘录被截断时不类推完整规则，查询临时不可用也不等于资源类型或产品能力不存在。
- 本页与专题用于模板生成和离线核对，不代表已验证云端库存、权限、部署结果或运行时健康。

## 专题与相关页面

- [为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)：账号类型与配额、命名与密码、湖仓版引擎与 RAM 绑定、更新行为与可用输出。
- [关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)：复用集群与同栈创建、输入绑定、条件启停、参数层校验、常见配置故障与更新保留。
- [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
