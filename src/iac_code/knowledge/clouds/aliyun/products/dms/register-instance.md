# DMS 数据库实例注册

[返回数据管理 DMS 主入口](knowledge://clouds/aliyun/products/dms/dms.md)

## 何时采用

使用 `ALIYUN::DMS::Instance` 把一个已有数据库实例注册到 DMS，纳入 DMS 的管理、授权、审计或查询体系（字段与条件以 [官方 Instance 页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance#concept-1930538) 为准）。该资源建立注册关系，不创建数据库实例本身，也不替代 RDS、ECS、Redis、MongoDB 等产品资源。

- 新版录入选择：需求或调用方明确要求新版 DMS 录入时，不使用本资源，改用 `ALIYUN::DMS::Instance2`，见 [DMS 新版数据库实例录入](knowledge://clouds/aliyun/products/dms/register-instance2.md)；两者的 DBA 标识与条件必填不同，不要因字段同名迁移约束。
- 同栈创建：先创建或引用底层实例并获得可访问的连接信息，再注册到 DMS；底层资源变更仍由对应云产品资源管理。
- 复用存量：数据库已经注册到 DMS 时，不需要为了查询它而重复声明 Instance；后续查询见 [DMS 数据库查询](knowledge://clouds/aliyun/products/dms/query-database.md)。
- 只录入用户：不需要注册实例，使用 [DMS 用户录入](knowledge://clouds/aliyun/products/dms/enroll-user.md)。

## 依赖与配置决策

官方 schema 将以下属性设为必填：`DatabasePassword`、`DatabaseUser`、`DbaUid`、`EnvType`、`ExportTimeout`、`Host`、`InstanceAlias`、`InstanceSource`、`InstanceType`、`NetworkType`、`Port`、`QueryTimeout`、`SafeRule`。所有属性均位于 `Resources.<逻辑ID>.Properties` 下。

按决策分组：

- 连接与登录：`Host`、`Port`、`DatabaseUser`、`DatabasePassword`。密码经参数传入时使用 `NoEcho: true`；连接失败会影响注册结果，底层网络与账号需先可用。
- 实例来源与网络：`InstanceSource`、`NetworkType`。`NetworkType` 允许 `CLASSIC`、`VPC`。官方摘录确认 `PUBLIC_OWN`（公网自建）与 `RDS`，并出现 `ECS_OWN`；`InstanceSource` 完整枚举与触发条件被截断，生成前查官方 schema。
- 引擎与环境：`InstanceType` 支持 `MySQL`、`SQLServer`、`PostgreSQL`、`Oracle`、`DRDS`、`OceanBase`、`Mongo`、`Redis`；`EnvType` 已确认 `product`、`dev` 等取值，完整枚举未确认。两者分别决定引擎类型与环境类型，不能混填。
- DMS 管理项：`InstanceAlias` 便于检索；`SafeRule` 填企业安全规则名称，官方摘要中查询指定安全规则的方式被截断，需要时查官方文档；`DbaUid` 是实例 DBA 的阿里云账号 UID，可在 DMS 企业版控制台查询；`Tid` 是租户 ID，可在 DMS 企业版控制台「系统管理 > 实例管理」查询。`DbaUid`、`Tid`、端口与超时均为整型，对应 ROS 参数用 Number。
- 超时与跨库：`ExportTimeout`、`QueryTimeout` 单位为秒；`UseDsql` 取 `0`（关闭）或 `1`（开启）；`DataLinkName` 用于跨库查询链路；`DdlOnline` 表示在线 DDL，官方摘要注明仅部分数据库类型支持，适用范围未完整确认。

条件必填与来源相关属性：

- `EcsInstanceId`：数据库所在 ECS 实例 ID，官方摘要确认在 `ECS_OWN` 场景需要，完整触发说明被截断。
- `EcsRegion`、`VpcId`：分别对应 ECS 地域与 VPC ID；官方摘录显示与 ECS/VPC 类来源相关，具体触发取值不完整，未核实前不要补写枚举。
- `Sid`：`InstanceType` 为 `PostgreSQL` 或 `Oracle` 时需要。
- 条件触发值不全时，以官方资源页或 ROS schema 返回为准；不要把同名字段在其他资源上的约束迁移过来。

## 输出与组合

`Fn::GetAtt` 可引用 `Host`、`InstanceId`、`Port`。`InstanceId` 是注册后的 DMS 实例 ID；`Host` 与 `Port` 可传给 `DATASOURCE::DMS::Database`，同时形成先注册后查询的隐式依赖。`Sid`、`InstanceAlias`、`SafeRule` 等是输入属性，不是本资源输出。

同栈先注册后查询时，可用最短片段表达依赖：

```json
"Host": { "Fn::GetAtt": ["<实例逻辑ID>", "Host"] },
"Port": { "Fn::GetAtt": ["<实例逻辑ID>", "Port"] }
```

若数据源属性均来自参数，需为数据源添加 `"DependsOn": "<实例逻辑ID>"`。逻辑 ID 与输出名按实际模板声明替换。

## 易错边界

- `InstanceType` 是数据库引擎类型，`InstanceSource` 是实例来源；不要用 `RDS`、`PUBLIC_OWN` 等来源值填写引擎字段。
- `EnvType` 使用小写环境标识（已确认 `product`、`dev` 等），`NetworkType` 使用大写枚举（`CLASSIC`、`VPC`）；大小写不要混用。
- `DbaUid`、`Tid` 不是数据库登录账号或密码；登录凭据是 `DatabaseUser` 与 `DatabasePassword`。
- 实例 `Port` 的官方摘要未给范围；不能把 `DATASOURCE::DMS::Database` 的 1–65535 范围直接迁移为实例端口约束。
- `UseDsql` 与 `DdlOnline` 是整型开关，不是布尔值；未启用对应能力或未满足适用条件时不要主动补默认值。
- 条件必填遗漏：`InstanceType` 为 `PostgreSQL`/`Oracle` 时遗漏 `Sid`，或特定 `InstanceSource` 下遗漏 `EcsInstanceId`/`EcsRegion`/`VpcId`，即不满足官方条件必填约束。
- 本页不验证网络连通性、数据库凭据、安全规则名称、云端库存或部署结果。

## 官方资料

- `ALIYUN::DMS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance#concept-1930538
- 数据管理 DMS：https://help.aliyun.com/zh/dms/
- 返回主入口：knowledge://clouds/aliyun/products/dms/dms.md
