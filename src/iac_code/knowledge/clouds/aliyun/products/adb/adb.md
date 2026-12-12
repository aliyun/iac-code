# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）

AnalyticDB 是阿里云自研的云原生实时数据仓库：支持从 OLTP 数据库和日志文件实时写入数据，秒级完成 PB 级数据分析；存算分离架构下存储按量付费、计算弹性伸缩，离线处理与在线分析资源隔离，兼容 MySQL、PostgreSQL 与 Spark 生态（[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)）。

本页是 AnalyticDB 的 ROS 产品入口，覆盖数据库账号资源 `ALIYUN::ADB::Account`（数仓版集群）与 `ALIYUN::ADBLake::Account`（湖仓版集群），用于为已有集群创建数据库登录账号。集群实例等其他资源类型不在本页范围，使用前查询对应资源类型的官方 schema 或 ROS `GetResourceType`，不凭产品名虚构类型名，也不据本页约束删除模板中既有的其他资源。

## 核心选型：按集群形态选账号资源

- 数仓版（AnalyticDB MySQL）集群的账号用 `ALIYUN::ADB::Account`，必填 `AccountName`、`AccountPassword`、`DBClusterId`，`AccountType` 可选（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 湖仓版（Lake）集群的账号用 `ALIYUN::ADBLake::Account`，除上述三项外还必填 `AccountType` 与 `Engine`，前置输入更多（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 两者必填集合与可用 `Fn::GetAtt` 输出集合都不同，不能因名称相近互换写法或类比补字段；逐项字段约束、引擎枚举、命名与密码规则、更新行为与输出清单见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。
- 账号类型取舍：`Super`（高权限）一个集群只能创建一个，`Normal`（普通）账号有数量配额且需手动授权，不要把特权账号当默认选择；权限、配额与创建渠道判断见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)。

## 关键约束与操作判断

- 账号资源不创建集群：必填 `DBClusterId` 指向一个已存在的集群，且集群形态须与账号资源匹配。复用已有集群还是同栈创建、条件创建、引用写法与交付前核对见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 账号名与密码有严格的长度、字符与保留名规则（见账号专题）；密码属敏感输入，参数须设 `NoEcho: true`，参数层写法与可选前置校验见集群专题。
- 账号配置变更先分清可否原地更新：数仓版只有密码可原地轮转，账号名、类型、所属集群与描述变更都触发替换重建；湖仓版另允许原地更新描述与 `RamUser`，`Engine` 同样触发替换。替换涉及旧账号删除与新账号创建（账号名不变的改动同样重建，先后顺序未核实，见变更专题），数据库授权不在资源属性内、不会自动恢复。存量集群改配置或换集群迁移，按[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)在「直接替换」与「先并行新建再切换、后下线旧账号」之间选路径，并先备好授权与连接恢复清单。
- 只补必填、条件必填与用户明确要求的属性，不主动补齐 `AccountDescription`、`RamUser` 等可选项；字段未覆盖或不确定时先查官方 schema，不臆造。

## 何时需要官方核实

必填性、枚举取值、长度与字符约束在离线摘录中被截断或存在疑问时，不要凭记忆补齐：按[集群专题交付核对段](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)的查证顺序、临时故障重试与离线验证口径处理。

## 专题与相关页面

- [为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)：逐项必填、账号类型与配额、命名与密码、湖仓版引擎与 RAM 绑定、更新行为与可用输出。
- [关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)：复用集群与同栈创建、条件创建与引用写法、参数层校验、查证顺序与临时故障重试、交付核对与易错边界。
- [变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)：可原地更新与触发替换的划分、替换对旧账号与手动授权的影响、两条变更路径取舍、变更前核对项与未核实云端行为的查证口径。
- [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
