# DMS 产品能力与边界

DMS 是面向数据库与数据资产的研发治理平台，覆盖数据建模、数据开发、数据管理、数据安全、权限管控、数据资产、数据服务、数据集成与灾备等能力，适合把分散的数据库纳入统一管控（[DMS 产品概述](https://help.aliyun.com/zh/dms/product-overview/what-is-dms)）。

## 何时采用 DMS

- 需要统一管理多个数据库实例的账号、权限、安全规则、审计、变更与研发流程时，先把数据库实例注册到 DMS。
- 需要在 DMS 内做数据建模、库表变更、数据导出/导入、数据归档、订阅或跨环境集成时，先确认目标数据库已被 DMS 纳管。
- 需要在 ROS 栈中查询已注册数据库的元数据，并把 `DatabaseId`、`DbType`、`EnvType`、`State` 等信息暴露给其他资源或 `Outputs` 时，使用 `DATASOURCE::DMS::Database`。
- 仅创建数据库实例本身不属于本专题范围；应选择对应数据库产品或实例资源，再决定是否注册到 DMS。

## ROS 覆盖范围

- `ALIYUN::DMS::Instance` 只承担“把已有数据库实例注册到 DMS”的 ROS 操作，不能替代数据库实例、账号或安全规则的创建资源。
- `DATASOURCE::DMS::Database` 只承担“查询已注册数据库元数据”的 ROS 操作，不会把数据库注册进 DMS，也不会修改 DMS 中的管控配置。
- ROS 资源覆盖的是 DMS 管理链路中的注册与查询，不等同于 DMS 全部产品能力；控制台、API、SDK 或其他产品资源可能提供更完整的配置项。

## 能力边界

- 注册前必须确认数据库实例已存在，且 DMS 可按 `InstanceSource`、`NetworkType` 对应的网络与权限访问该实例。
- 已注册数据库才能被 `DATASOURCE::DMS::Database` 查询；目标未注册、连接信息不一致或数据库不存在时，查询会失败。
- 产品能力中的权限、审计、数据开发、集成和灾备是否可用，需按 DMS 版本、租户、实例来源和数据库类型核对产品文档；本专题不提供完整控制台操作流程。
- ROS 模板中的字段层级、必填属性和输出属性以官方资源 schema 为准，不要用 API/SDK 参数名推断模板结构。

## 官方来源

- [DMS 产品概述](https://help.aliyun.com/zh/dms/product-overview/what-is-dms)
- [DMS 产品介绍](https://help.aliyun.com/zh/dms/)
- [ALIYUN::DMS::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance)
- [DATASOURCE::DMS::Database 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dms-database)
