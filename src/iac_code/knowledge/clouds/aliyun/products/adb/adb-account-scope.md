# 确认 AnalyticDB 账号适用边界

本页是 [云原生数据仓库 AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的账号适用边界专题，用于在复用既有数据库账号模板前判断目标引擎与集群形态。官方总览说明 AnalyticDB 兼容 MySQL、PostgreSQL 与 Spark 生态（[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)）；这是产品能力描述，ROS 账号资源的适用范围由具体资源定义决定，不能从产品级兼容推导。字段必填、命名、密码、账号类型与引擎取值见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)；集群依赖与输入边界见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)；湖仓账号创建后需要与资源组关联时，另见[为 AnalyticDB 湖仓账号绑定资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。

## 判定顺序

1. 先从目标集群的实际产品系列、引擎与集群 ID 入手，确认要创建的是哪一类账号。
2. 再读该目标对应的官方 ROS 资源或账号管理文档，核对创建能力、必填字段与返回属性。
3. 官方文档没有写明支持时，不凭产品名、类型名前缀或生态兼容推断，也不把 `ALIYUN::ADB::Account` 缺少 `Engine`、`ALIYUN::ADBLake::Account` 存在 `Engine` 当成跨引擎开关。
4. 只有资源定义或官方账号文档明确覆盖目标引擎时，才复用对应模板；否则改用目标产品自己的账号管理方式，不做跨引擎类比。

## 三类输入怎么判定

- **MySQL 数仓或湖仓已有集群建账号**：可沿用本页覆盖的两类资源——先确认 `DBClusterId` 指向数仓版或湖仓版集群，再分别使用 `ALIYUN::ADB::Account` 或 `ALIYUN::ADBLake::Account`，并按目标集群填写湖仓版必填的 `Engine`。两类资源的必填集合与可用 `Fn::GetAtt` 输出不同（清单见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)），不能从数仓版模板删除/补字段后直接复用；跨形态迁移还须改用匹配的资源类型，并按[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)保护存量授权与连接。
- **PostgreSQL 兼容分析需求**：AnalyticDB for PostgreSQL 有自己的用户体系，官方文档说明连接数据库、操作数据库对象前需先创建数据库用户，并区分高权限用户与普通用户（[创建和管理用户](https://help.aliyun.com/zh/analyticdb/analyticdb-for-postgresql/user-guide/create-and-manage-users)）。不要因产品总览提到 PostgreSQL 兼容，就把 `ALIYUN::ADB::Account` 或 `ALIYUN::ADBLake::Account` 当作 PostgreSQL 版账号资源；先查 PostgreSQL 版对应的官方用户/账号文档或匹配的 ROS 资源。
- **Spark 作业接入**：AnalyticDB for MySQL 的 Spark 作业前提包含集群产品系列（企业版、基础版或湖仓版）、Job 型资源组与数据库账号；RAM 用户访问时还需创建高权限账号和普通账号，并把 RAM 用户绑定到普通账号（[Notebook 开发 Spark 作业](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/notebook-editor)）。若目标仍是本页覆盖的数仓版或湖仓集群，可按对应资源创建登录账号；但账号资源不负责创建 Spark 作业资源组、授权或连接配置，也不要为此虚构 `Spark` 引擎值。

## 误复用风险与易错边界

- 两个已核实资源都没有 `Engine: PostgreSQL` 或 `Engine: Spark` 之类的取值：给 `ALIYUN::ADBLake::Account` 写这类非法 `Engine` 值，或给 `ALIYUN::ADB::Account` 类比添加 `Engine`，都会因不符合资源定义导致模板校验或部署失败。
- 只改 `DBClusterId` 就复用模板，可能把账号建到不匹配的集群或产品形态；生态兼容不改变资源 schema、必填集合或可用输出。
- 把「兼容 PostgreSQL/Spark」理解为「本页账号资源可跨引擎使用」，或只看资源名相似就互换字段、必填项与输出属性。
- 用账号资源代替集群、Spark 资源组或授权资源；生态兼容不能替代资源适用范围、集群形态、账号类型与授权方式的逐项核对。

## 查证入口

按顺序使用：目标产品官方文档（[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)）、目标资源官方 schema（[数仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）、ROS `GetResourceType` 元数据。仍无法确认时，不臆造类型、属性或取值，按[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)的集群依赖与输入边界核对。

本页只判断离线适用边界，不宣称未核实的 PostgreSQL 或 Spark 接入能力已通过云端验证。
