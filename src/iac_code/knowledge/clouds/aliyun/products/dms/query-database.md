# DMS 数据库查询

[返回数据管理 DMS 主入口](knowledge://clouds/aliyun/products/dms/dms.md)

## 何时采用

使用 `DATASOURCE::DMS::Database` 查询已经注册到 DMS 的单个数据库元数据（字段与输出以 [官方 Database 页](https://help.aliyun.com/zh/ros/developer-reference/datasource-dms-database) 为准）。它是只读数据源，不创建、不注册、不修改数据库；需要注册实例时使用 [DMS 数据库实例注册](knowledge://clouds/aliyun/products/dms/register-instance.md)，需求要求新版 DMS 录入时见 [DMS 新版数据库实例录入](knowledge://clouds/aliyun/products/dms/register-instance2.md)。

必填输入为 `Host`、`Port`、`SchemaName`。可选输入包括 `RefreshOptions`、`Sid`、`Tid`：

- `Port` 范围为 1–65535。
- `RefreshOptions` 允许 `Always`、`Never`；`Never` 表示栈更新时不刷新该数据源，完整语义以官方文档为准。
- `Tid` 为租户 ID（integer）；`Sid` 为数据库 SID。官方摘要未给出其他格式约束，不要自行补写白名单。

## 依赖与查询顺序

查询目标必须已经在 DMS 注册。未注册或数据库实际不存在时，数据源不会创建目标，查询会失败。

- 同栈先注册后查询：优先将 `Host`、`Port` 写为 `{"Fn::GetAtt": ["<实例逻辑ID>", "Host"]}`、`{"Fn::GetAtt": ["<实例逻辑ID>", "Port"]}`，既取得连接信息，又让 ROS 先完成实例注册。
- 数据源属性全部来自参数时，属性引用无法形成依赖，需显式添加 `"DependsOn": "<实例逻辑ID>"`。
- 跨栈或复用存量：模板中可只声明数据源，不重复声明 Instance；使用前需确认数据库已注册到 DMS。是否同栈是业务选择，不是 `DATASOURCE::DMS::Database` 的全局限制。

## 输出引用

`Fn::GetAtt` 可引用：`CatalogName`、`DatabaseId`、`DbType`、`DbaId`、`DbaName`、`Encoding`、`EnvType`、`Host`、`InstanceAlias`、`InstanceId`、`OwnerIdList`、`OwnerNameList`、`Port`、`SchemaName`、`SearchName`、`Sid`、`State`。

其中 `DatabaseId` 是数据库 ID，`InstanceId` 是查询结果中的实例 ID；两者不是输入属性。需要数据库 SID 时引用数据源输出 `Sid`。

## 易错边界

- 该数据源没有 `InstanceId` 输入；定位数据库使用 `Host` + `Port` + `SchemaName`，不要凭字段名添加 `InstanceId` 输入。
- `Sid` 在数据源中既是可选输入也是输出；而 `ALIYUN::DMS::Instance` 的 `Sid` 是条件必填输入且不是输出。不能从实例资源 `Fn::GetAtt` 获取 `Sid`。
- 查询失败时先核对实例是否已注册、数据库是否存在、连接信息是否与注册信息一致；数据源本身不会修复注册状态。
- `DATASOURCE::DMS::Database` 只做查询，不能注册实例；旧版注册使用 `ALIYUN::DMS::Instance`，新版录入使用 `ALIYUN::DMS::Instance2`。同模板组合时必须保证目标注册先于查询（属性引用或 `DependsOn`）；新版录入目标是否适用本数据源，以官方数据源页与实际注册状态为准。
- 本页只说明查询建模与依赖，不代表已验证数据库状态、权限或网络可达性。

## 官方资料

- `DATASOURCE::DMS::Database`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dms-database
- 数据管理 DMS：https://help.aliyun.com/zh/dms/
- 返回主入口：knowledge://clouds/aliyun/products/dms/dms.md
