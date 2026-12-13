# 新建实例：形态、规格与存储

资源类型 `ALIYUN::MONGODB::Instance`，完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh)。

## 何时采用

- 需要随栈交付一套新的 MongoDB 环境，且实例生命周期由该栈管理。
- 实例已存在、只是要读取信息时不要新建，改用 [复用已有实例](knowledge://clouds/aliyun/products/mongodb/reuse-existing-instance.md)。
- 需要从备份或时间点复制实例时，先读 [克隆与恢复实例](knowledge://clouds/aliyun/products/mongodb/clone-and-restore.md)，那里另有条件必填字段组。

## 必填项与规格存储

- `DBInstanceClass`（string，必填）：实例规格，取值须为该实例支持的有效规格；摘要未给出规格清单，写入前查官方规格文档或资源定义，不写未经核实的规格。
- `DBInstanceStorage`（integer，必填）：存储空间，单位 GB，范围 [5, 3000] 且按 10 GB 递增。
- 网络与可用区字段（`VpcId`、`VSwitchId`、`ZoneId` 及多可用区字段）的判断见 [网络接入与访问控制](knowledge://clouds/aliyun/products/mongodb/network-and-access.md)。

## 版本、存储引擎与磁盘

- `EngineVersion`：摘要列出的版本包括 8.0、7.0、6.0、5.0、4.4、4.2、4.0，完整取值以官方资源定义为准。
- `StorageEngine`：schema AllowedValues 为 `WiredTiger`、`RocksDB`、`TerarkDB`；与引擎版本的兼容关系摘要未给出，选型前核对官方文档。
- `StorageType`：MongoDB 4.4 及以上仅支持云盘，未指定时默认 `cloud_essd1`（摘要截断）；其他可选取值摘要未给出，需要时查官方 schema。
- `Encrypted` 与 `EncryptionKey`：云盘加密开关与自定义密钥 ID。
- `ProvisionedIops`：预配置 IOPS，范围 0–50000。

## 拓扑与只读节点

- `ReplicationFactor`：副本集节点数，AllowedValues [3, 5, 7]，默认 3。
- `ReadonlyReplicas`：只读节点数。描述为 0–5、默认 0，但 schema AllowedValues 为 [1, 2, 3, 4, 5]，两处不一致；显式写 0 可能被校验拒绝，填写前以目标官方 schema 核对。

## 付费方式与生命周期

- `ChargeType`：默认 `PostPaid`（按量付费）。常见示例为 `PostPaid` 与 `PrePaid`（包年包月），schema 还接受多种别名，完整列表见官方资源定义。
- `Period`：包年包月时长，单位月，与 `ChargeType` 配套。AllowedValues 为 1–9、12、24、36；描述另提及 60 但不在 AllowedValues 中，且描述提示存在必填条件而原文截断，显式填写前核对官方定义。
- `AutoRenew`：是否自动续费（true / false），用于包年包月场景。
- `CouponNo`：`default` 或空表示使用优惠券；其他取值语义摘要截断，使用前核对官方文档。
- `DBInstanceReleaseProtection`：实例释放保护开关。
- `Tags`：最多 20 项，每项为含 `Key` 与 `Value` 的对象；子字段必填性摘录截断，填写前以官方资源定义为准。
- `ResourceGroupId`、`ClusterId`（专属集群）、`BusinessInfo`（附加业务信息）按管理需要填写。
- `DBInstanceDescription`：实例名称须以中文或字母开头，schema 带 CustomConstraint `ecs.description`，完整规则见官方文档。

## 创建资源的输出

- 可用输出：`Arn`、`ConnectionURI`、`DBInstanceId`、`DBInstanceStatus`、`OrderId`、`ReplicaSetName`。
- `DBInstanceId` 是实例 ID，常传给查询资源或其他资源；`OrderId` 是订单 ID，二者不可混用；连接串用 `ConnectionURI`。
- 离线摘要未明示该资源 `Ref` 的返回值；需要实例标识时稳妥写法是用 `Fn::GetAtt` 取 `DBInstanceId`。
- 网络与可用区信息不在创建资源的输出中，取法见 [复用已有实例](knowledge://clouds/aliyun/products/mongodb/reuse-existing-instance.md)。

## 易错边界

- 描述与 AllowedValues 不一致的字段（如 `Period`、`ReadonlyReplicas`）以目标官方 schema 为准，不凭描述推断可写取值。
- 模板语法校验（如 `ROS/ValidateTemplate`）通过不代表规格库存、账号权限与配额可用，这些需实际部署验证。
