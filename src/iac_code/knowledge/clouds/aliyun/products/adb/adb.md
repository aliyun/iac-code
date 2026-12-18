# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）

AnalyticDB 是阿里云自研的云原生实时数据仓库，支持从 OLTP 数据库和日志文件实时写入数据并秒级完成 PB 级分析；存算分离架构下存储按量付费、计算弹性伸缩、离线处理与在线分析资源隔离，兼容 MySQL、PostgreSQL 与 Spark 生态（[产品文档](https://help.aliyun.com/zh/analyticdb/)）。本入口覆盖数据库账号创建与湖仓版资源组账号绑定的 ROS 选型；集群实例等其他资源先查官方 schema 或 ROS `GetResourceType`，不凭产品名推断类型。入口与专题中附官方来源的结论均已核实，配置与排查直接采用，不必为同一事实重复联网求证；只有未覆盖、摘录截断或与报错冲突的细节才在线查证。

## 账号与资源组绑定怎么选

先按集群形态和操作目的选类型：账号创建与资源组绑定是不同资源、不互相替代，必填、输出与更新规则不互相类推。

| 操作目的 | 类型、用途与依赖 |
|---|---|
| 数仓版创建数据库账号 | `ALIYUN::ADB::Account` 创建数据库账号，`DBClusterId` 绑定已存在或同栈声明的数仓版集群（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。 |
| 湖仓版创建数据库账号 | `ALIYUN::ADBLake::Account` 创建数据库账号，`DBClusterId` 绑定已存在或同栈声明的湖仓版集群，`Engine` 必须匹配目标集群引擎（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。 |
| 湖仓版账号绑定资源组 | `ALIYUN::ADBLake::ResourceGroupAccountBinding` 将已有数据库账号绑定到目标湖仓版集群内的资源组，不创建集群、账号或资源组（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。 |

资源组绑定选型结论：`AccountName`、`DBClusterId`、`GroupName` 必填且为 String；普通与高权限账号均可绑定；仅更换 `AccountName` 允许原地更新，改绑 `DBClusterId` 或 `GroupName` 须按替换重建评估；`Fn::GetAtt` 仅返回 `GroupName`。绑定前来源核对、账号类型判定、变更分流与故障排查见[将 AnalyticDB 湖仓版账号绑定到资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。

若要填写 `AccountDescription`，先做创建前校验：不能以 `http://` 或 `https://` 开头，长度不超过 256 个字符；逐项判断与改写见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)，不把可选描述当作无约束备注。

业务读写选 `Normal`；`Super` 仅用于统一管理账号和权限，数量与渠道限制、字段细则见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)，集群绑定、条件与部署期排查见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)；无对应需求不展开。

## 失败排查短路径

先筛集群形态、操作目的与失败阶段，再核对命中条件，避免把湖仓版约束套到数仓版、把账号创建约束套到资源组绑定、把部署期问题当参数层问题。仅截断、未核实或冲突项按对应专题的查询顺序与回退边界复核，通用顺序见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)：

1. 模板或参数层错误：按上表锁定类型后，逐个资源核对调用方明确绑定的 `Ref` 目标、其余参数命名与类型、下游引用和输出属性，确认没有把另一资源的输入或启用开关误用作本资源属性值。账号字段与输出读账号专题；资源组绑定的必填来源、命名规则、账号类型判定与变更分流读[将 AnalyticDB 湖仓版账号绑定到资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)；通用条件写法读集群专题。
2. 部署期错误：核对集群存在性、形态匹配、就绪状态与云端约束；资源组绑定还要核对账号与资源组名称来源是否指向目标集群。模板校验通过不代表云端权限、库存或部署结果已通过。读集群专题与绑定专题。
3. 输出或引用错误：创建资源按该类型可用输出核对；绑定资源仅 `GroupName`，账号资源输出见账号专题。只读查询按其自身支持的返回属性核对，不与创建资源混用。
4. 变更错误：先比对新旧模板定位真正变化的字段，再查字段是否允许更新；绑定资源改 `DBClusterId` 或 `GroupName` 不按原地更新处理，账号不可更新字段见账号专题。

## 相关页面

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
