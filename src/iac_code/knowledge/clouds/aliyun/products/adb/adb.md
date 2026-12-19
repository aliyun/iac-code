# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）

AnalyticDB 是阿里云自研的云原生实时数据仓库，支持从 OLTP 数据库和日志文件实时写入数据并秒级完成 PB 级分析；存算分离架构下存储按量付费、计算弹性伸缩、离线处理与在线分析资源隔离，兼容 MySQL、PostgreSQL 与 Spark 生态（[产品文档](https://help.aliyun.com/zh/analyticdb/)）。本入口覆盖数据库账号创建、湖仓版资源组创建与资源组账号绑定的 ROS 选型；集群实例等其他资源先查官方 schema 或 ROS `GetResourceType`，不凭产品名推断类型。未覆盖、摘录截断或与报错冲突的细节按[集群专题](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)的查询顺序与回退边界查证。

## 账号、资源组与绑定怎么选

先按集群形态和操作目的选类型：账号创建、资源组创建与资源组绑定是不同资源、不互相替代，必填、输出与更新规则不互相类推。

| 操作目的 | 类型、用途与依赖 |
|---|---|
| 数仓版创建数据库账号 | `ALIYUN::ADB::Account` 创建数据库账号，`DBClusterId` 绑定已存在或同栈声明的数仓版集群（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)）。 |
| 湖仓版创建数据库账号 | `ALIYUN::ADBLake::Account` 创建数据库账号，`DBClusterId` 绑定已存在或同栈声明的湖仓版集群；`Engine` 必填且在创建前按目标集群引擎定案：`AnalyticDB` 为 AnalyticDB MySQL 引擎（官方默认值），`Clickhouse` 为宽表引擎，须显式写入且不可原地更新。仅在需要把该数据库账号关联到指定 RAM 用户时填写 `RamUser`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)、[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)）。 |
| 湖仓版创建资源组 | `ALIYUN::ADBLake::ResourceGroup` 在湖仓版（3.0）集群内创建自定义资源组，`DBClusterId` 绑定目标集群，`GroupType` 按交互或批处理负载选择（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroup)、[选型专题](knowledge://clouds/aliyun/products/adb/adb-resource-group.md)）。 |
| 湖仓版账号绑定资源组 | `ALIYUN::ADBLake::ResourceGroupAccountBinding` 将已有数据库账号绑定到目标湖仓版集群内的资源组，不创建集群、账号或资源组（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)、[绑定专题](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)）。 |

资源 schema 的合法值用于选择资源属性取值；参数层 `AllowedValues` 只在调用方明确点名该参数并给出取值集合时写入。属性须遵循 schema 或属性表存在枚举，不等于调用方点名参数层限制，不要自动补齐 `AllowedValues` 等元数据（通用规则见[集群专题](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)）。

资源组选型结论：`GroupType` 在 `Interactive`（交互资源组）与 `Job`（批处理资源组）之间按负载隔离选择，任务类型与必填字段不可原地更新，`Engine` 取值与账号资源不同、不互推；集群自带的默认资源组不能作为账号绑定目标。必填来源、新建与复用、负载隔离与可用输出见[创建 AnalyticDB 湖仓版资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group.md)。

湖仓版账号是否关联 RAM 用户：仅当需要把数据库账号关联到指定 RAM 用户时填写 `RamUser`，值取该 RAM 用户的账号 ID，不用用户名、登录名或数据库账号名替代；无关联需求省略，不因字段存在默认绑定。填与不填判定及 ID 来源核对见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。

资源组绑定选型结论：普通与高权限账号均可绑定；改写既有绑定时先区分换账号与换资源组/换集群，仅更换 `AccountName` 允许原地更新，换绑 `DBClusterId` 或 `GroupName` 按绑定关系替换评估。账号、集群、资源组仍需保留时，迁移只调整绑定引用，不删除或重建这些对象。必填来源核对、账号类型判定、迁移分流与既有对象保护见[将 AnalyticDB 湖仓版账号绑定到资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。

可选字段不默认补齐：`AccountDescription` 仅调用方明确要求时填写，并按[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)的创建前校验与改写执行，不把可选描述当作无约束备注。

数仓版与湖仓版创建账号时，密码合法性分别按各自资源侧约束判定（长度区间、字符类别与特殊符号集合）；参数层 `MinLength`/`MaxLength`/`AllowedPattern` 只是输入预检、`NoEcho` 仅防回显，均不替代资源侧校验。逐条件判定与预检边界见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。

业务读写选 `Normal`；`Super` 仅用于统一管理账号和权限，数量与渠道限制、字段细则见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)，集群绑定、条件与部署期排查见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)；无对应需求不展开。

## 失败排查短路径

先筛集群形态、操作目的与失败阶段，再核对命中条件，避免把湖仓版约束套到数仓版、把账号创建约束套到资源组绑定、把部署期问题当参数层问题。仅截断、未核实或冲突项按对应专题的查询顺序与回退边界复核，通用顺序见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)：

1. 模板或参数层错误：按上表锁定类型后，逐个资源核对调用方明确绑定的 `Ref` 目标、其余参数命名与类型、下游引用和输出属性，确认没有把另一资源的输入或启用开关误用作本资源属性值。账号字段与输出读账号专题；资源组创建的必填字段与类型选择读[创建 AnalyticDB 湖仓版资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group.md)；资源组绑定的必填来源、命名规则与账号类型判定读[将 AnalyticDB 湖仓版账号绑定到资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)；通用条件与模板结构写法读集群专题。
2. 部署期错误：核对集群存在性、形态匹配、就绪状态与云端约束；资源组创建还要确认目标湖仓版（3.0）集群已就绪，绑定还要核对账号与资源组名称来源是否指向目标集群。模板校验通过不代表云端权限、库存或部署结果已通过。读集群专题与绑定专题。
3. 输出或引用错误：创建资源按该类型可用输出核对，账号、资源组创建与绑定三类资源的可用输出各不相同，分别见对应专题；只读查询按其自身支持的返回属性核对，不与创建资源混用。
4. 变更错误：先比对新旧模板定位真正变化的字段，再查字段是否允许更新；绑定改 `DBClusterId` 或 `GroupName`、资源组改必填字段或 `GroupType` 都不按原地更新处理。换绑只调整绑定引用并保护仍需保留的账号、集群、资源组，账号不可更新字段见账号专题。
