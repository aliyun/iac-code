# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）

AnalyticDB 是阿里云自研云原生实时数据仓库：存算分离、存储按量付费、计算弹性伸缩，支持 OLTP/日志实时写入与秒级 PB 级分析，离线/在线资源隔离，兼容 MySQL、PostgreSQL、Spark（[产品文档](https://help.aliyun.com/zh/analyticdb/)）。账号、资源组与绑定之外的资源查官方 schema 或 ROS `GetResourceType`，不凭产品名推断类型。

## 账号、资源组与绑定怎么选

按集群形态与操作目的选类型；创建与绑定不互相替代，必填、输出与更新规则不互推：

| 操作目的 | 类型、用途与依赖 |
|---|---|
| 数仓版创建账号 | `ALIYUN::ADB::Account` 建数据库账号，`DBClusterId` 指向已有或同栈数仓版集群（[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)、[schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。 |
| 湖仓版创建账号 | `ALIYUN::ADBLake::Account` 建数据库账号，`DBClusterId` 指向湖仓版集群；`Engine` 必填、创建前按集群引擎定案且不可原地更新（[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)、[schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。 |
| 湖仓版创建资源组 | `ALIYUN::ADBLake::ResourceGroup` 在湖仓版 3.0 集群内建自定义资源组；`GroupType` 选 `Interactive`/`Job` 隔离交互/批处理负载（[资源组专题](knowledge://clouds/aliyun/products/adb/adb-resource-group.md)、[schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroup)）。 |
| 湖仓版账号绑组 | `ALIYUN::ADBLake::ResourceGroupAccountBinding` 把已有账号绑到同集群自定义资源组，不创建集群/账号/资源组（[绑定专题](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)、[schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。 |

**换绑分流**：仅改 `AccountName` 可原地更新；改 `GroupName`/`DBClusterId` 按绑定替换评估；保留既有账号/集群/资源组时只调绑定引用、不删建这些对象。必填来源、默认组限制与保护细则见[绑定专题](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。

账号选型：业务读写用 `Normal`，`Super` 仅用于统一管理账号与权限（[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)）。

## 失败排查短路径

先按集群形态、操作目的与失败阶段分流，不跨形态或跨资源类推；已核实结论直接采用、不重复联网。输入参数、变更被拒与输出错误的逐项核对，以及通用 `Ref`/条件/参数写法，按需读[集群专题](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
