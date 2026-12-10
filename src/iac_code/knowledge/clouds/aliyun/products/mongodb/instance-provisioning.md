# 创建实例与配置选型（ALIYUN::MONGODB::Instance）

返回产品入口：[云数据库 MongoDB 版](knowledge://clouds/aliyun/products/mongodb/mongodb.md)。

`ALIYUN::MONGODB::Instance` 创建副本集架构的 MongoDB 实例。新建实例、克隆实例或从备份恢复时采用；只读取已有实例信息时改用查询数据源（见[查询已有实例](knowledge://clouds/aliyun/products/mongodb/instance-query.md)）。字段约束依据 [官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh)。

## 必填与最短写法

必填属性只有 `DBInstanceClass`（实例规格，须为该实例支持的有效规格，取值经官方规格文档核实）与 `DBInstanceStorage`（存储空间，5–3000 GB、按 10 GB 递增的整数）。最短局部片段（占位符仅示意结构，参数需在 `Parameters` 中声明）：

```json
"Properties": {
  "DBInstanceClass": {"Ref": "<规格参数名>"},
  "DBInstanceStorage": {"Ref": "<存储参数名>"}
}
```

规格参数为 String、存储参数为 Number。

## 计费选择

- `ChargeType`：`PostPaid`（按量付费，默认）或 `PrePaid`（包年包月）；schema 还接受 `PayAsYouGo`、`Subscription` 等别名写法，建议统一写 `PostPaid`/`PrePaid`，完整别名列表见官方 schema。
- `Period`：包年包月时长（月），与 `ChargeType` 配套；AllowedValues 为 1–9、12、24、36。官方描述另提及 60 但不在 AllowedValues 中，且必填条件描述不完整，显式取值前核对官方文档。
- `AutoRenew`：包年包月场景的自动续费开关（true/false）。
- `CouponNo`：`default` 或空（默认）表示使用优惠券；其余取值语义官方描述不完整，使用前查官方文档。

## 引擎、存储与加密

- `EngineVersion`：8.0/7.0/6.0/5.0/4.4/4.2/4.0；克隆场景另有版本条件，见官方文档。
- `StorageEngine`：`WiredTiger`/`RocksDB`/`TerarkDB`。
- `StorageType`：MongoDB 4.4 及以上仅支持云盘；未指定时默认 `cloud_essd1`（描述不完整），其他可选取值查官方 schema。
- `Encrypted`（云盘加密开关）与 `EncryptionKey`（自定义密钥 ID）配合使用。
- `ProvisionedIops`：预配置 IOPS，范围 0–50000。

## 拓扑与可用区

- `ReplicationFactor`：副本集节点数，AllowedValues [3, 5, 7]，默认 3。
- `ReadonlyReplicas`：只读节点数；官方描述为 0–5、默认 0，但 AllowedValues 为 [1, 2, 3, 4, 5]，两处不一致，显式写 0 可能被校验拒绝，填写前核对官方 schema。
- `VpcId`/`VSwitchId`：创建实例所用 VPC 与交换机；两者指定时 `ZoneId` 必填，且交换机须与实例同可用区。
- `HiddenZoneId`/`SecondaryZoneId`：多可用区部署时 hidden/secondary 节点所在可用区；存在与 `EngineVersion` 相关的版本条件（官方描述不完整），使用前查官方文档。

## 安全与访问

- `AccountPassword`：root 账号密码，至少包含三类字符；完整字符类别与长度规则见官方文档。
- `SecurityGroupId`：ECS 安全组 ID，每个实例最多加入 10 个安全组。
- `SecurityIPArray`：实例级 IP 白名单；更新该属性会整体覆盖当前白名单而非增量追加，修改前先确认完整名单。全局白名单模板是另一层级的机制，见[管理全局 IP 白名单模板](knowledge://clouds/aliyun/products/mongodb/global-security-ip-group.md)。
- `VpcPasswordFree`：VPC 内免密访问开关。
- `DBInstanceReleaseProtection`：实例释放保护开关。
- `TDEStatus`：透明数据加密，默认 false；启用后的附加限制官方描述不完整，启用前查官方文档。

## 管理与标签

- `Tags`：最多 20 项，每项为含 `Key`（必填）与 `Value` 的对象，路径 `Properties.Tags[*].Key` / `Properties.Tags[*].Value`。
- `DBInstanceDescription`：实例名称，须以中文或字母开头；schema 带 CustomConstraint `ecs.description`，完整规则见官方文档。
- `ResourceGroupId`（资源组）、`ClusterId`（专属集群）、`BusinessInfo`（附加业务信息）按需填写。
- `PrivateConnections`/`SSLOptions`/`AuditPolicyOptions`/`BackupPolicyOptions`：私网连接、SSL、审计策略、备份策略配置对象，均为 `Properties` 下的 map；内部子字段未随官方 schema 摘录给出，填写前用 `GetResourceType` 确认完整属性路径，不得凭 API/SDK 参数推断 ROS 层级。

## 克隆与恢复（条件必填组）

- `SrcDBInstanceId`：源实例 ID，克隆实例时必填，且须同时指定 `RestoreType`。
- `RestoreType`：恢复方式，AllowedValues [0, 1, 2, 3]；0 表示按指定备份集恢复，1/2/3 的完整语义官方描述不完整，使用前查官方文档。
- `BackupId`：备份点 ID，可调用 `DescribeBackups` 查询；须与 `SrcDBInstanceId` 一起指定。
- `RestoreTime`：恢复时间点，格式 `yyyy-MM-ddTHH:mm:ssZ`，仅在对应恢复方式下可指定，适用条件见官方文档。
- `SrcRegion`：源实例地域，`RestoreType` 为 2 或 3 时必填。
- `DatabaseNames`：克隆时指定要克隆的数据库；不指定时的行为官方描述不完整，见官方文档。

## 输出与下游引用

可用输出（`Fn::GetAtt`）：`Arn`、`ConnectionURI`、`DBInstanceId`、`DBInstanceStatus`、`OrderId`、`ReplicaSetName`。

- `DBInstanceId` 是实例 ID，传给查询数据源或 SRV 地址资源；`OrderId` 是订单 ID，二者不可混用；连接串用 `ConnectionURI`。
- 该资源 `Ref` 的返回值未在官方 schema 摘录中列出；需要实例标识时稳妥写法是 `Fn::GetAtt` 取 `DBInstanceId`，以 `Ref` 取标识前先核对官方文档或 `GetResourceType`。
- 跨资源字段对照（网络属性归属、大小写差异等）见主入口的跨资源易错边界。
