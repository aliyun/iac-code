# 注册数据库实例到 DMS

本专题面向 `ALIYUN::DMS::Instance`，说明何时注册、注册依赖哪些信息、属性如何取舍，以及容易出错的边界。

## 何时采用

- 需要把一个已存在的数据库实例纳入 DMS 统一管理、授权、审计或后续数据研发流程时，创建该资源完成注册。
- 该资源建立 DMS 与数据库实例之间的注册关系，不创建数据库实例本身；注册前须确认实例已存在且可被 DMS 访问。
- 数据库已注册且仅需获取元数据时，不需要本资源，应使用 `DATASOURCE::DMS::Database`，见[查询已注册数据库信息](knowledge://clouds/aliyun/products/dms/query-dms-database.md)。
- 数据库尚不存在时，先由对应数据库产品或线下环境创建并确认可连接，再注册；本资源不修复连接失败。

## 依赖与准备

注册前准备以下信息。属性均位于 `Resources.<逻辑ID>.Properties` 下，为平铺字段，无嵌套配置对象（[ALIYUN::DMS::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance)）。

- 数据库连接：`Host`、`Port`。
- 登录凭据：`DatabaseUser`、`DatabasePassword`。密码为敏感信息，用参数传入并设 `NoEcho: true`，不要写入模板明文。
- 纳管元数据：`InstanceAlias`、`InstanceSource`、`InstanceType`、`EnvType`、`NetworkType`。
- 管理与审计：`DbaUid`、`SafeRule`、`ExportTimeout`、`QueryTimeout`。
  - `DbaUid` 可在 DMS 企业版控制台「系统管理 > 用户管理」查询。
  - `SafeRule` 可在「系统管理 > 安全规则」查询；填写企业内已有规则名称，不要凭空构造。
  - 可选 `Tid` 可在「系统管理 > 实例管理」或「系统管理 > 用户管理」的「服务规格」中查询。
- 特定来源或引擎还可能需要 `EcsInstanceId`、`EcsRegion`、`VpcId`、`Sid` 等条件必填属性，见下文。

## 属性决策与条件约束

- 以下 13 个属性为必填，生成模板时须全部显式声明：`DatabasePassword`、`DatabaseUser`、`DbaUid`、`EnvType`、`ExportTimeout`、`Host`、`InstanceAlias`、`InstanceSource`、`InstanceType`、`NetworkType`、`Port`、`QueryTimeout`、`SafeRule`。
- 条件必填按实际来源与引擎逐项核对：
  - `InstanceSource` 为 `RDS`、`ECS_OWN` 或 `VPC_IDC` 时，须声明 `EcsRegion`。
  - `InstanceSource` 为 `ECS_OWN` 时，须声明 `EcsInstanceId`。
  - `InstanceSource` 为 `VPC_IDC` 时，须声明 `VpcId`。
  - `InstanceType` 为 `PostgreSQL` 或 `Oracle` 时，须声明 `Sid`。
- `InstanceSource` 官方资源定义列出 `PUBLIC_OWN`（公网自建）、`RDS`（云数据库 RDS）、`ECS_OWN`（ECS 自建）、`VPC_IDC`（VPC 专线 IDC）。
- `InstanceType` 官方资源定义列出 `MySQL`、`SQLServer`、`PostgreSQL`、`Oracle`、`DRDS`、`OceanBase`、`Mongo`、`Redis`。
- `EnvType` 官方资源定义列出小写的 `product`（生产）、`dev`（测试）；`NetworkType` 为 `CLASSIC`、`VPC`。
- `UseDsql` 是否开启跨库查询，整型取 `0`（关闭）或 `1`（开启）；配套 `DataLinkName` 指定跨库查询的数据链路名称。
- `DdlOnline` 是否开启在线 DDL，取 `0`（不开启）、`1`（原生 online DDL 服务优先）、`2`（DMS 无锁表数据变更优先）；该能力目前仅支持 `MySQL` 与 `PolarDB`。官方 `InstanceType` 列表未包含 `PolarDB`，目标为 PolarDB 时先核对当前资源 schema 与 DMS 实际支持。
- `Tid` 为租户 ID，仅在用户需要或租户场景要求时填写；不要为补齐默认值而主动添加可选属性。
- 输出属性仅 `Host`、`InstanceId`、`Port`。`InstanceId` 是注册生成的 DMS 实例 ID；`Host`、`Port` 可传给 `DATASOURCE::DMS::Database` 并建立隐式依赖。
- 除上述影响选型、条件必填、引用目标或排错的字段外，其余属性细节见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance)。

## 容易踩的坑

- `InstanceType` 表示数据库引擎，`InstanceSource` 表示实例来源，两个维度不能混填。
- `EnvType` 使用小写环境标识，`NetworkType` 使用大写枚举，注意大小写。
- `DbaUid` 是 DBA 的阿里云账号 UID，`Tid` 是 DMS 租户 ID，`DatabaseUser` 是数据库登录账号；三者类型或含义相近但不能互换。
- `Sid` 在本资源是条件必填输入而非输出；需要数据库 SID 供下游使用时，应从 `DATASOURCE::DMS::Database` 的 `Sid` 输出获取。
- 官方资源定义未给出本资源 `Port` 的范围约束；不要把 `DATASOURCE::DMS::Database` 的 1–65535 范围迁移过来，也不要凭 API/SDK 参数推断 ROS 属性层级与约束。
- `DdlOnline` 的适用范围以官方资源定义为准；不要在 MySQL/PolarDB 之外的数据库上启用。
- `Port`、`ExportTimeout`、`QueryTimeout`、`DbaUid`、`Tid`、`UseDsql`、`DdlOnline` 为整型属性，对应 ROS 参数使用 `Number`。

## 官方来源

- [ALIYUN::DMS::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance)
- [DMS 产品概述](https://help.aliyun.com/zh/dms/product-overview/what-is-dms)
