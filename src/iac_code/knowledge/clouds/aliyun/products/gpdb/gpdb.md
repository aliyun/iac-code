# 云原生数据仓库 AnalyticDB PostgreSQL 版（GPDB）

AnalyticDB 是阿里云自研的云原生实时数据仓库，支持从 OLTP 数据库和日志文件实时写入数据并秒级完成 PB 级数据分析；采用存算分离架构，存储按量付费、计算弹性伸缩，具备离线处理与在线分析的资源隔离能力，兼容 MySQL、PostgreSQL 和 Spark 生态（以上为 AnalyticDB 家族能力，见[产品概述](https://help.aliyun.com/zh/analyticdb/)）。本页面向其中的 AnalyticDB PostgreSQL 版（GPDB），说明如何用 ROS 在**已有实例**上初始化账号、数据库与资源组；实例本身的创建不在本页范围内，涉及实例生命周期时查询官方 ROS 资源目录。

## 核心选型

- 实例前提：`ALIYUN::GPDB::Account`、`ALIYUN::GPDB::Database`、`ALIYUN::GPDB::DBResourceGroup` 都不创建实例，均以必填 `DBInstanceId` 指向已存在的实例。复用已有实例时，实例 ID 由调用方参数传入（可经 `DescribeDBInstances` 查询）；同栈创建实例时引用实例资源的返回值，由引用形成隐式依赖。实例属于其他 GPDB 资源类型，先经 ROS `GetResourceType` 元数据或官方资源目录确认类型与属性，本页约束不适用于实例资源。
- 账号权限：默认创建高权限账号（`AccountType` 默认 `Super`），业务只需普通账号时显式写 `Normal`；密码经 `NoEcho: true` 的参数传入，不写死在模板里。
- 数据库归属：`Database` 的 `Owner` 必填，既决定数据库属主，也决定账号与数据库的创建先后——属主来自同栈新建账号时让 `Owner` 引用账号输出，属主为已有账号时无强制先后。
- 负载隔离：需要按业务约束 CPU、内存与并发时叠加资源组；只做账号与数据库初始化时不必声明资源组。
- 复用还是同栈创建：账号或数据库已存在时直接把已有名称作为参数传入，不用 ROS 重复声明；依赖写法与顺序控制见[在已有实例上初始化账号与数据库](knowledge://clouds/aliyun/products/gpdb/account-database-init.md)。
- 各类型的命名规则、必填项与输出列表只适用于自身，不得在类型之间类推，也不得据本页删除既有非目标资源。

## 关键约束

- 三类资源的 `Fn::GetAtt` 输出集合互不相同，`DBResourceGroup` 的输出不含 `DBInstanceId`；可引用性以各类型官方输出列表为准，不要按属性名推断或跨类型类推。
- 账号名与密码受官方 AllowedPattern 约束（账号名禁用 `root`、`gp` 前缀等），不合规会被拒绝；完整模式与字符规则见账号与数据库专题。
- 按环境开关选择创建时，资源与其输出挂同一 `Condition`；条件不成立时既不创建资源也不产生输出，其属性引用（如 `Owner`）也不会被求值；条件成立的分支仍须满足全部必填属性。
- 官方摘要未覆盖的命名规则、取值枚举和部署模式条件必填项不要推断，先查对应资源 schema（ROS `GetResourceType` 元数据或官方资源文档页）再落值；查询临时失败时如实说明，不据此判定 API 不受支持或资源类型不存在。

## 资源用途与专题

### ALIYUN::GPDB::Account（账号）

在已有实例上创建访问账号。必填 `AccountName`、`AccountPassword`、`DBInstanceId`，可选 `AccountDescription`、`AccountType`。影响选择的条件：账号名与密码必须满足官方模式；权限类型默认高权限，普通账号需显式指定。命名与密码边界、可引用输出见[在已有实例上初始化账号与数据库](knowledge://clouds/aliyun/products/gpdb/account-database-init.md)（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e)）。

### ALIYUN::GPDB::Database（数据库）

在已有实例上创建数据库并指定属主。必填 `DBInstanceId`、`DatabaseName`、`Owner`，可选 `CharacterSetName`、`Collate`、`Ctype`、`Description`。依赖：除实例外还依赖属主账号先存在，`Owner` 指向已有账号还是同栈账号资源直接决定依赖顺序。字符集默认 `UTF8`（`CharacterSetName`），需要默认行为时不必显式写入；有明确排序或字符分类要求时显式写入 `Collate`、`Ctype`。属主依赖、区域设置与输出边界见[在已有实例上初始化账号与数据库](knowledge://clouds/aliyun/products/gpdb/account-database-init.md)（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database)）。

### ALIYUN::GPDB::DBResourceGroup（资源组）

在已有实例上创建资源组，按 CPU、内存、并发等维度划分资源配额。必填 `DBInstanceId`、`ResourceGroupName`、`ResourceGroupConfig`，其中 `ResourceGroupConfig` 是 map（JSON 配置对象）而非字符串，经参数传入时参数 `Type` 为 `Json`。影响选择的条件：与 Account/Database 之间没有属性引用关系，仅共同依赖实例；不同部署模式可能存在额外条件必填项，使用前先查官方 schema。配置字段、常见示例与输出边界见[在已有实例上配置资源组](knowledge://clouds/aliyun/products/gpdb/resource-group.md)（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-dbresourcegroup)）。
