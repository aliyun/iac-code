# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）

AnalyticDB 是阿里云自研的云原生实时数据仓库，支持从 OLTP 数据库和日志文件实时写入数据并秒级完成 PB 级分析；存算分离架构下存储按量付费、计算弹性伸缩、离线处理与在线分析资源隔离，兼容 MySQL、PostgreSQL 与 Spark 生态（[产品文档](https://help.aliyun.com/zh/analyticdb/)）。本入口覆盖数据库账号 ROS 资源；集群实例等其他资源先查官方 schema 或 ROS `GetResourceType`，不凭产品名推断类型。

## 账号资源怎么选

先按集群形态选类型；两类资源都只创建数据库账号、不创建集群，必填、输出与更新规则不互相类推：

| 集群形态 | 类型、用途与依赖 |
|---|---|
| 数仓版 | `ALIYUN::ADB::Account` 创建数据库账号，`DBClusterId` 绑定已存在或同栈声明的数仓版集群（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。 |
| 湖仓版 | `ALIYUN::ADBLake::Account` 创建数据库账号，`DBClusterId` 绑定已存在或同栈声明的湖仓版集群，`Engine` 必须匹配目标集群引擎（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。 |

若要填写 `AccountDescription`，先做创建前校验：不能以 `http://` 或 `https://` 开头，长度不超过 256 个字符；逐项判断与改写见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)，不把可选描述当作无约束备注。

业务读写选 `Normal`；`Super` 仅用于统一管理账号和权限，数量与渠道限制、字段细则见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)，集群绑定、条件与部署期排查见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)；无对应需求不展开。

## 失败排查短路径

先筛集群形态与失败阶段，再核对命中条件，避免把湖仓版约束套到数仓版、把部署期问题当参数层问题。已核实并附官方来源的结论先用，仅截断、未核实或冲突项按[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)的查询顺序与回退边界复核：

1. 模板或参数层错误：按上表锁定类型后，逐个资源核对调用方明确绑定的 `Ref` 目标、其余参数命名与类型、下游引用和输出属性，确认没有把另一资源的输入或启用开关误用作本资源属性值。字段与输出清单读账号专题，绑定与条件写法读集群专题。
2. 部署期错误：核对集群存在性、形态匹配、就绪状态与云端约束；模板校验通过不代表云端库存、权限或部署结果已通过。读集群专题。
3. 输出或引用错误：创建资源按该类型可用输出核对（见账号专题）；只读查询按其自身支持的返回属性核对，不与创建资源混用。

## 相关页面

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
