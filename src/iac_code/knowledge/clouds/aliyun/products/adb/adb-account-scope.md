# 确认 AnalyticDB 账号适用边界

复用账号模板前核对目标集群的产品系列、引擎和 ID。AnalyticDB 的生态兼容范围不能直接推导 ROS 账号资源的适用范围。

## 判定顺序

先查目标产品的账号管理文档和 ROS 资源定义，核对适用引擎、必填项与输出。

仅在文档明确支持目标引擎时复用模板。否则按目标产品的账号管理流程操作。

## 三类输入怎么判定

- **MySQL 集群**：数仓版用 `ALIYUN::ADB::Account`，湖仓版用 `ALIYUN::ADBLake::Account` 并填写 `Engine`。两者的[必填项和输出](knowledge://clouds/aliyun/products/adb/adb.md)不同，不能只改 `DBClusterId`。跨形态迁移时按[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)保护授权与连接。
- **PostgreSQL 兼容分析需求**：AnalyticDB for PostgreSQL 有自己的用户体系，官方文档说明连接数据库、操作数据库对象前需先创建数据库用户，并区分高权限用户与普通用户（[创建和管理用户](https://help.aliyun.com/zh/analyticdb/analyticdb-for-postgresql/user-guide/create-and-manage-users)）。不要因产品总览提到 PostgreSQL 兼容，就把 `ALIYUN::ADB::Account` 或 `ALIYUN::ADBLake::Account` 当作 PostgreSQL 版账号资源；先查 PostgreSQL 版对应的官方用户/账号文档或匹配的 ROS 资源。
- **Spark 作业接入**：AnalyticDB for MySQL 的 Spark 作业前提包含集群产品系列（企业版、基础版或湖仓版）、Job 型资源组与数据库账号；RAM 用户访问时还需创建高权限账号和普通账号，并把 RAM 用户绑定到普通账号（[Notebook 开发 Spark 作业](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/notebook-editor)）。若目标仍是本页覆盖的数仓版或湖仓集群，可按对应资源创建登录账号；但账号资源不负责创建 Spark 作业资源组、授权或连接配置，也不要为此虚构 `Spark` 引擎值。

## 引擎取值与查证

数仓版没有 `Engine` 属性。湖仓版只接受 `AnalyticDB` 和 `Clickhouse`，填 `PostgreSQL` 或 `Spark` 会导致校验或部署失败。

依次查[AnalyticDB 产品文档](https://help.aliyun.com/zh/analyticdb/)、资源 schema（[数仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）和 ROS `GetResourceType`。字段取值见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)，集群依赖见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。
