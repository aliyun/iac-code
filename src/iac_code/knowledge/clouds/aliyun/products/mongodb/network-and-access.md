# 网络接入与访问控制

适用于新建 `ALIYUN::MONGODB::Instance` 时规划网络落点与访问来源；属性完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh)。

## 何时采用

- 实例必须落在指定 VPC、交换机与可用区，或需要跨可用区部署节点。
- 需要限制访问来源（安全组、IP 白名单）、启用免密访问或加密。

## 依赖什么

- VPC 与交换机须先存在（同栈创建或已有 ID），交换机所在可用区决定实例可用区。
- 安全组来自 ECS，使用其安全组 ID。
- 读取实例当前网络与白名单现状要用查询资源，见 [复用已有实例](knowledge://clouds/aliyun/products/mongodb/reuse-existing-instance.md)。

## 网络与可用区决策

- 指定 `VpcId` 与 `VSwitchId` 时 `ZoneId` 必填，且交换机须与实例同可用区，否则落点与预期不一致。
- 跨可用区部署用 `SecondaryZoneId`、`HiddenZoneId` 指定 secondary / hidden 节点所在可用区；两者存在 `EngineVersion` 版本条件（摘要截断），启用前核对官方资源定义。

## 访问控制决策

- `SecurityGroupId`：ECS 安全组 ID，每个实例最多加入 10 个安全组。
- `SecurityIPArray`：IP 白名单，取值为半角逗号分隔的 IP 或 CIDR 网段（前缀长度 1–32），不可重复，最多 1000 个；默认 `0.0.0.0/0` 表示所有 IP 均可访问，有访问控制要求时必须显式收紧白名单，不能依赖默认值（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh)）。更新该属性会整体覆盖当前白名单，不是增量追加；修改前先确认完整名单，避免误删既有来源。
- `VpcPasswordFree`：VPC 内免密访问开关，与白名单是不同层面的控制，不能互相替代。
- `AccountPassword`：root 账号密码，至少包含三类字符；具体字符类别与长度要求摘要截断，以官方文档为准。

## 加密与策略对象

- `Encrypted` 启用云盘加密，`EncryptionKey` 指定自定义密钥 ID。
- `TDEStatus`：透明数据加密，默认 false；启用后的附加限制摘要截断，启用前查官方文档。
- `PrivateConnections`、`SSLOptions`、`AuditPolicyOptions`、`BackupPolicyOptions` 都是 `Properties` 下的 map，内部子字段未随摘要给出；不得凭字段名或 API/SDK 参数推断 ROS 层级，需要时用 `ROS/GetResourceType` 确认完整属性路径后再填写。

## 易错边界

- 白名单覆盖式更新是最常见的误操作来源：只写新增 IP 会丢掉原有名单。
- 网络与可用区属性的读取归属见 [复用已有实例](knowledge://clouds/aliyun/products/mongodb/reuse-existing-instance.md)，不要对创建资源取这些属性。
