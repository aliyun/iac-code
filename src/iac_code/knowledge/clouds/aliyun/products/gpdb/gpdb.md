# 云原生数据仓库 AnalyticDB PostgreSQL 版（GPDB）产品参考

云原生数据仓库 AnalyticDB 是阿里云自研的云原生实时数据仓库，适合把 OLTP 数据库和日志文件中的数据实时写入后进行 PB 级分析。官方产品页说明其采用存算分离架构：存储按量付费，计算弹性伸缩，支持离线处理与在线分析之间的资源隔离，并兼容 MySQL、PostgreSQL 和 Spark 生态。AnalyticDB PostgreSQL 版面向 PostgreSQL 生态的分析型负载；本入口覆盖在既有实例上初始化账号、数据库与资源组的 ROS 资源，不覆盖实例创建、变配、删除、网络或备份等实例生命周期管理。

## 资源选型

- `ALIYUN::GPDB::Account`：在既有实例上创建数据库账号，为业务建立访问身份。`AccountType` 默认 `Super`，创建高权限账号；需要权限受控的普通账号时显式指定 `Normal`。命名、密码、敏感信息处理和输出边界见[在既有实例上初始化账号与数据库](knowledge://clouds/aliyun/products/gpdb/account-database-initialization.md)。
- `ALIYUN::GPDB::Database`：在既有实例上创建数据库，并通过必填 `Owner` 指定属主账号。属主采用已有账号还是同栈新建账号，会改变取值来源、依赖关系和创建顺序；字段与输出边界见[在既有实例上初始化账号与数据库](knowledge://clouds/aliyun/products/gpdb/account-database-initialization.md)。
- `ALIYUN::GPDB::DBResourceGroup`：在既有实例上创建资源组，用于需要划分实例内计算资源、隔离负载或设置配额的场景。`ResourceGroupConfig` 是 map（JSON 对象），不是字符串；配置键、依赖关系和返回值边界见[在既有实例上创建资源组](knowledge://clouds/aliyun/products/gpdb/resource-group-management.md)。
- 共同前提：三类资源都不创建实例，`Properties.DBInstanceId` 均指向已存在的 AnalyticDB PostgreSQL 实例。实例 ID 由调用方参数或同模板中能返回实例 ID 的资源提供；实例详情可调用 `DescribeDBInstances` 查询。

## 操作判断

- 实例选择：先确认实例已经存在。实例尚未创建时，应先创建或导入实例，再使用本目录资源；不要用账号、数据库或资源组资源替代实例创建。
- 数据库属主：属主账号已存在时直接使用调用方传入的账号名；属主是同栈新建账号时，引用该账号资源的 `AccountName` 返回值，让引用关系同时确定取值和创建顺序。
- 资源组：在官方属性覆盖范围内，资源组与账号、数据库没有相互引用关系；三者引用同一实例只表示作用于同一实例，需要先后执行时才显式声明依赖。
- 字段级差异、部署模式条件必填项或版本适用范围未在官方摘要中给出时，先查询对应资源定义或 ROS `GetResourceType` 元数据，再把结论用于模板；未确认内容不要写成事实。

## 适用边界

- 本文仅提供产品定位、资源选型和模板设计判断，不承诺云端库存、权限、部署结果或运行时健康。
- 各资源类型的属性约束、输出列表和配置结构只适用于其自身，不得在 GPDB 资源类型之间互相类推。

## 官方来源

- [AnalyticDB 产品概览](https://help.aliyun.com/zh/analyticdb/)
- [`ALIYUN::GPDB::Account` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e)
- [`ALIYUN::GPDB::Database` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database)
- [`ALIYUN::GPDB::DBResourceGroup` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-dbresourcegroup)
