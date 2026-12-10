# 查询已注册数据库信息

本专题面向 `DATASOURCE::DMS::Database`，说明何时查询已注册数据库、查询依赖什么、刷新策略如何选择，以及输出属性与常见错误。

## 何时采用

- 需要在栈内获取一个已注册到 DMS 的数据库元数据（如 `DatabaseId`、`DbType`、`EnvType`、`State` 等）供 `Outputs` 或其他资源引用时，创建该数据源。
- 该资源只读：不创建、不注册、不修改任何资源。要把数据库注册到 DMS 必须使用 `ALIYUN::DMS::Instance`，见[注册数据库实例到 DMS](knowledge://clouds/aliyun/products/dms/register-dms-instance.md)。
- 数据库尚未注册且需要同栈完成注册与查询时，先创建注册资源，再创建本数据源，并保证依赖顺序，见[组合注册与查询](knowledge://clouds/aliyun/products/dms/dms-operational-decisions.md)。

## 查询定位与依赖

- 必填属性：`Host`（数据库连接地址）、`Port`（连接端口，官方 schema 给出 1–65535 范围）、`SchemaName`（数据库 schema 名）。
- 该资源没有 `InstanceId` 输入，按“连接地址 + 端口 + schema 名”定位单个已注册数据库。
- 可选属性：`RefreshOptions`、`Sid`、`Tid`。仅在需要指定刷新策略、数据库 SID 或租户 ID 时填写，不要为补齐默认值而主动添加。
- `RefreshOptions` 控制栈更新时数据源刷新策略。离线官方 schema 摘录给出常见取值 `Always`、`Never`，其中 `Never` 表示更新时不刷新该数据源；完整取值、`Always` 语义与默认值以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dms-database)为准，不要把常见示例当作校验白名单。
- `Sid` 为数据库 SID，Oracle 数据库的唯一标识符；`Tid` 为租户 ID，可通过 [GetUserActiveTenant](https://help.aliyun.com/zh/dms/developer-reference/api-dms-enterprise-2018-11-01-getuseractivetenant) 获取当前租户信息。
- 查询前提：目标数据库必须已注册到 DMS 且实际存在；未注册或不存在时查询失败，不会返回目标数据。

## 输出属性

`Fn::GetAtt` 合法目标：`CatalogName`、`DatabaseId`、`DbType`、`DbaId`、`DbaName`、`Encoding`、`EnvType`、`Host`、`InstanceAlias`、`InstanceId`、`OwnerIdList`、`OwnerNameList`、`Port`、`SchemaName`、`SearchName`、`Sid`、`State`。需要数据库 SID 时从本数据源的 `Sid` 输出获取。

## 容易踩的坑

- 用未注册的 `Host`+`Port`+`SchemaName` 查询会失败；排查时先确认注册资源已创建成功、连接信息一致。
- `Sid` 角色随资源不同：本资源中 `Sid` 既是可选输入也是输出；`ALIYUN::DMS::Instance` 的 `Sid` 是条件必填输入而非输出，实例输出仅 `Host`/`InstanceId`/`Port`。
- 本资源 `Port` 有 1–65535 范围约束；注册资源 `Port` 的官方定义未给范围，不要在两个资源间迁移同名字段约束。
- `Port`、`Tid` 为整型属性，对应的 ROS 参数使用 `Number` 类型。
- 同栈组合时只写数据源属性还不够：属性全部来自参数时缺少对注册资源的依赖，须补 `DependsOn`，否则查询可能先于注册执行。
- 不要为了查询而重复添加注册资源；存量数据库已注册时，直接查询即可。

## 官方来源

- [DATASOURCE::DMS::Database 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dms-database)
- [DMS 产品概述](https://help.aliyun.com/zh/dms/product-overview/what-is-dms)
