# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）

AnalyticDB 是阿里云自研的云原生实时数据仓库：从 OLTP 数据库和日志文件实时写入数据，秒级完成 PB 级数据分析；存算分离、存储按量付费、计算弹性伸缩，并具备离线处理与在线分析资源隔离能力，兼容 MySQL、PostgreSQL 与 Spark 生态（[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)）。

本页是 AnalyticDB 的 ROS 产品入口，覆盖数仓版 MySQL 集群账号 `ALIYUN::ADB::Account`、湖仓版集群账号 `ALIYUN::ADBLake::Account` 与湖仓版账号资源组绑定 `ALIYUN::ADBLake::ResourceGroupAccountBinding`；只保留产品用途、选型、依赖与易错边界，字段细则、输出清单和操作决策按同目录专题按需读取。产品级生态兼容不扩大 ROS 资源适用范围，跨引擎或跨形态判定见[确认 AnalyticDB 账号适用边界](knowledge://clouds/aliyun/products/adb/adb-account-scope.md)；未列出的集群等资源先查官方 schema 或 ROS `GetResourceType`，不凭产品名虚构类型。

## 核心选型

- `ALIYUN::ADB::Account`：在数仓版 MySQL 集群上创建数据库账号，依赖已存在且形态匹配的目标集群 `DBClusterId`；账号类型、密码、字段与输出见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。
- `ALIYUN::ADBLake::Account`：在湖仓版集群上创建登录账号，除账号与集群输入外还须按目标集群填写 `Engine`；账号只创建身份，不绑定资源组，字段与输出见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。
- `ALIYUN::ADBLake::ResourceGroupAccountBinding`：把湖仓版集群上的已有数据库账号（普通或高权限均可）关联到已有资源组，用于按账号选择 XIHE SQL 查询资源组。必填 `AccountName`、`DBClusterId`、`GroupName`；`Fn::GetAtt` 仅返回 `GroupName`。它不创建账号、资源组或集群，也不授予数据库权限；仅明确要建立该关联时选用，细则见[为 AnalyticDB 湖仓账号绑定资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。
- 成本速判：按量存储、弹性计算与资源隔离是产品能力；官方绑定定义只写账号与资源组关联，未写明会调整计费或资源组规格（[产品总览](https://help.aliyun.com/zh/analyticdb/)、[绑定资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。仅有降成本诉求时不要据此新增绑定，转查资源组自身管理与计费资料；只有明确要把已有账号关联到已有资源组时才选用，细节见[绑定专题](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。

## 依赖与查证顺序

- 创建账号时，目标集群已存在且形态匹配；复用外部输入还是引用同栈集群输出，见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
- 建立绑定时，目标 ADBLake 集群、资源组与数据库账号均已存在且同属目标环境；三个输入是关联命令，不是创建命令。只处理绑定选型、字段或输出时读[绑定专题](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)，不额外读账号变更专题。
- 点名输出时，只用官方列出的 `Fn::GetAtt` 属性；绑定仅 `GroupName`，账号输出见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)。不用资源自身 `Ref`、输入参数或跨资源输出替代实际返回属性；三类资源的必填集合与输出不同，不因名称相近互换写法、类比补字段或借用输出。
- 存量账号改配置、换账号类型或换集群时，先判断是否触发替换并保护授权与连接，见[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)；新建账号或绑定不读该专题。
- 必填性、枚举、长度与字符等字段约束缺失、截断或冲突时，查目标资源官方 schema 与产品文档，不凭记忆或跨资源类比补齐。
