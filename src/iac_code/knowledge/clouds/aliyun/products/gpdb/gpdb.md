# 云原生数据仓库 AnalyticDB PostgreSQL 版（GPDB）

AnalyticDB PostgreSQL 版是阿里云自研的云原生实时数据仓库，适合承载持续写入、PB 级秒级分析和弹性成本控制的分析型负载（[产品指南](https://help.aliyun.com/zh/analyticdb/)）。本入口覆盖 ROS 资源 `ALIYUN::GPDB::Account` 与 `ALIYUN::GPDB::Database`，用于在已有实例上初始化访问账号和数据库，不涉及实例创建、规格变更或网络规划。

## 核心判断

- 两类资源都不创建实例：`DBInstanceId` 均为必填，且应指向同一个已有实例；实例详情可按 Account 资源文档提示调用 `DescribeDBInstances` 查询。
- 数据库 `Owner` 必填，取值为属主账号名。属主由同模板账号资源创建时，用 `Fn::GetAtt` 引用该账号的 `AccountName` 输出；复用已有账号时，直接传入账号名，不为排序虚构资源依赖。
- 字段必填性、`AllowedPattern`、默认值和输出属性以官方资源 schema 为准；官方摘录未覆盖的取值不要推断为完整枚举或校验白名单。
- 输入属性与可引用输出不是同一集合；引用前先核对官方输出列表，不能凭输入属性名推断 `Fn::GetAtt` 目标。

## 按需专题

- [产品能力与选型](knowledge://clouds/aliyun/products/gpdb/product-capabilities.md)：何时选择 AnalyticDB PostgreSQL 版、能力边界与成本扩展判断。
- [在已有 GPDB 实例上初始化账号和数据库](knowledge://clouds/aliyun/products/gpdb/account-database-initialization.md)：复用已有账号还是同栈创建、依赖顺序、字段约束与易错边界。
- [字段核对与资料选择](knowledge://clouds/aliyun/products/gpdb/schema-lookup.md)：字段不确定或资料冲突时的查询顺序与未知项处理。

## 官方来源

- AnalyticDB 产品指南：<https://help.aliyun.com/zh/analyticdb/>
- `ALIYUN::GPDB::Account` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e>
- `ALIYUN::GPDB::Database` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database>
