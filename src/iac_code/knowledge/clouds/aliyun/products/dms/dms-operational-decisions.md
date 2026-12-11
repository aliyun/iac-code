# 组合注册与查询

本专题说明“复用已有注册”与“同栈注册后查询”的选择、依赖顺序和常见错误。

## 何时选择复用已有注册

- 数据库已在其他栈或控制台注册到 DMS，且仅需获取其元数据时，栈内只创建 `DATASOURCE::DMS::Database`，不要重复创建 `ALIYUN::DMS::Instance`。
- 复用前先确认目标数据库仍处于已注册状态，且 `Host`、`Port`、`SchemaName` 与 DMS 中的注册信息一致。
- 如果注册资源属于另一个 ROS 栈，不要凭栈名或资源名推断依赖；数据源在本栈内应通过参数或输出获得所需连接信息。

## 何时选择同栈注册后查询

- 数据库尚未注册，且业务要求同一栈内完成“注册到 DMS”和“读取数据库元数据”时，先创建 `ALIYUN::DMS::Instance`，再创建 `DATASOURCE::DMS::Database`。
- 同栈组合必须保证创建顺序：数据源查询的目标是已注册数据库，注册资源未完成前查询会失败。
- 不要为了依赖而把注册资源的 `InstanceId` 当作数据源输入；`DATASOURCE::DMS::Database` 没有 `InstanceId` 输入，定位条件仍是 `Host`、`Port`、`SchemaName`。

## 依赖写法选择

- 首选隐式依赖：数据源的 `Host`、`Port` 用 `Fn::GetAtt` 取自注册资源输出，ROS 会先完成注册再解析数据源。
- 若数据源属性全部来自参数、与注册资源没有引用关系，但仍需保证同栈顺序，为数据源显式添加 `DependsOn` 指向注册资源。
- 不要为同一目标添加无意义的重复依赖；依赖应服务于明确的创建顺序或属性引用。
- 跨栈场景不能依赖本栈内的 `DependsOn`，应先确认注册状态，再通过参数或跨栈输出传递连接信息。

## 组合边界与排查

- 注册资源只输出 `Host`、`InstanceId`、`Port`；不能从注册资源 `Fn::GetAtt` 获取 `Sid`、`InstanceAlias` 等输入属性。
- 需要数据库 SID 时，应从 `DATASOURCE::DMS::Database` 的 `Sid` 输出获取。
- 查询失败时，先核对注册资源是否创建成功、连接地址与端口是否一致、`SchemaName` 是否对应目标数据库，再检查 DMS 中该数据库的注册状态。
- 同栈注册后查询不改变两个资源各自的属性约束；`ALIYUN::DMS::Instance` 的 13 个必填属性和条件必填仍须逐项满足，`DATASOURCE::DMS::Database` 的 `Host`、`Port`、`SchemaName` 也须完整提供。
- 不要用产品概述或 API/SDK 参数推断 ROS 层级、字段必填性或输出属性；以官方资源定义为准。

## 官方来源

- [ALIYUN::DMS::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance)
- [DATASOURCE::DMS::Database 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dms-database)
- [DMS 产品概述](https://help.aliyun.com/zh/dms/product-overview/what-is-dms)
