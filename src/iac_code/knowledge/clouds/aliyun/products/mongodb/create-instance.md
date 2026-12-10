# 创建 MongoDB 实例（ALIYUN::MONGODB::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/mongodb/mongodb.md)。

何时采用：需要新建副本集架构的 MongoDB 实例时声明本资源；只读取已有实例改用 [DATASOURCE 查询](knowledge://clouds/aliyun/products/mongodb/query-instance.md)。资源定义见 [ALIYUN::MONGODB::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh)；以下约束依据该文档与 GetResourceType 属性摘要，标注“摘录不完整”的细节使用前核对官方 schema 或文档。

## 规格与存储（必填）

`DBInstanceClass`（string）与 `DBInstanceStorage`（integer，单位 GB）必填。存储范围 [5, 3000]，按 10 GB 递增；规格取值须为该实例支持的有效规格，先经官方规格文档或 `ROS/GetResourceType` 核实，不写入未经核实的规格。

## 计费方式

- `ChargeType`：`PostPaid`（按量付费，默认）或 `PrePaid`（包年包月）。schema 的 AllowedValues 还接受多种别名与大小写写法，建议统一写 `PostPaid` / `PrePaid`，完整列表见官方 schema。
- 选 `PrePaid` 时配套 `Period`（单位月）：AllowedValues 为 1–9、12、24、36；官方描述另提及 60 但不在 AllowedValues 中，显式写 60 前先核对目标 schema。`Period` 的必填条件描述摘录不完整，包年包月场景按官方文档确认。
- `AutoRenew`（boolean）控制自动续费；`CouponNo` 为 `default` 或空表示使用优惠券，其余取值语义摘录不完整，使用前核对官方文档。

## 版本、存储引擎与云盘

- `EngineVersion`：官方描述给出 8.0 / 7.0 / 6.0 / 5.0 / 4.4 / 4.2 / 4.0；克隆场景另有版本条件（摘录不完整，见官方文档）。
- `StorageEngine`：`WiredTiger` / `RocksDB` / `TerarkDB`。
- MongoDB 4.4 及以上仅支持云盘；`StorageType` 未指定时默认 `cloud_essd1`（摘录不完整，其他可选取值需查官方 schema）。该默认值属可选默认，非用户明确要求不主动写入。
- 云盘加密：`Encrypted`（boolean）开关，`EncryptionKey` 指定自定义密钥 ID；`ProvisionedIops` 预配置 IOPS，范围 0–50000。

## 节点拓扑与可用区

- `ReplicationFactor`：副本集节点数，AllowedValues [3, 5, 7]，默认 3。
- `ReadonlyReplicas`：只读节点数。描述为 0–5、默认 0，但 AllowedValues 为 [1, 2, 3, 4, 5]，两处不一致；显式写 0 可能被校验拒绝，先核对目标 schema。
- VPC 部署：指定 `VpcId` 与 `VSwitchId` 时 `ZoneId` 必填，且交换机须与实例同可用区。
- 多可用区：`SecondaryZoneId` / `HiddenZoneId` 指定 secondary / hidden 节点所在可用区；存在 `EngineVersion` 版本条件（摘录不完整，使用前查官方文档）。

## 访问安全与管理

- `AccountPassword`：root 账号密码，至少包含三类字符（字符类别与长度细节摘录不完整，以官方文档为准）。
- `SecurityGroupId`：ECS 安全组 ID，每个实例最多加入 10 个安全组。
- `SecurityIPArray`：实例级 IP 白名单（string）；覆盖式更新的坑与全局白名单模板的选择见[配置 IP 白名单](knowledge://clouds/aliyun/products/mongodb/ip-whitelist.md)。
- `VpcPasswordFree`：VPC 内免密访问开关；`DBInstanceReleaseProtection`：实例释放保护；`TDEStatus`：透明数据加密（TDE），默认 false，启用后的附加限制摘录不完整，启用前查官方文档。
- `DBInstanceDescription`：实例名称须以中文或字母开头，schema 带 CustomConstraint `ecs.description`，完整规则见官方文档。`Tags` 最多 20 项，每项含 `Key`（必填）与 `Value`，路径 `Properties.Tags[*].Key` / `Properties.Tags[*].Value`。另有 `ResourceGroupId`（资源组）、`ClusterId`（专属集群）、`BusinessInfo`（附加业务信息）。

## 嵌套配置对象

`PrivateConnections` / `SSLOptions` / `AuditPolicyOptions` / `BackupPolicyOptions` 为 `Properties` 下的 map（私网连接 / SSL / 审计策略 / 备份策略）。内部子字段未随官方摘录给出，不得凭字段名或 API/SDK 参数推断 ROS 层级；先用 `ROS/GetResourceType` 确认完整属性路径再填写。

## 克隆与恢复（条件必填组）

- `SrcDBInstanceId`：克隆实例时必填，且须同时指定 `RestoreType`。
- `RestoreType`：AllowedValues [0, 1, 2, 3]；0 表示按指定备份集恢复，1、2、3 的完整语义摘录不完整，使用前核对官方文档。
- `BackupId`：备份点 ID，可经 `DescribeBackups` 查询，须与 `SrcDBInstanceId` 一起指定。
- `RestoreTime`：恢复时间点，格式 `yyyy-MM-ddTHH:mm:ssZ`，仅在对应恢复方式下可指定（适用条件摘录不完整，以官方文档为准）。
- `SrcRegion`：`RestoreType` 为 2 或 3 时必填。
- `DatabaseNames`：克隆时指定要克隆的数据库；不指定时的行为摘录不完整，见官方文档。

## 输出与依赖

`Fn::GetAtt` 可用输出：`Arn`、`ConnectionURI`、`DBInstanceId`、`DBInstanceStatus`、`OrderId`、`ReplicaSetName`。

- `DBInstanceId` 是实例 ID，常传给 `DATASOURCE::MONGODB::Instance` 的 `InstanceId`；`OrderId` 是订单 ID，二者不可混用；连接串用 `ConnectionURI`。
- 网络与详情信息不在本资源输出中，经 [DATASOURCE 查询](knowledge://clouds/aliyun/products/mongodb/query-instance.md)获取。
- 官方摘录未明示 `Ref` 返回值；取实例标识的稳妥写法是 `Fn::GetAtt` 取 `DBInstanceId`，用 `Ref` 前先核对官方文档或 GetResourceType。
