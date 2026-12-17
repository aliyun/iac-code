# TSDB 实例选型与创建边界

本文覆盖 `ALIYUN::TSDB::HiTSDBInstance` 的选型、配置与排查边界。返回 [时间序列数据库 TSDB 产品入口](knowledge://clouds/aliyun/products/tsdb/tsdb.md)。

## 停售条件下的需求分流

企业新增时序监控容量、需要由栈统一创建并管理实例生命周期时才会用到本资源；只在既有实例上建库或建账号不需要它。

[官方实例资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)的重要提示明确：TSDB 实例停止售卖，如有需求可购买云原生多模数据库 Lindorm 实例。[【通知】TSDB实例停止售卖说明](https://help.aliyun.com/zh/document_detail/432278.html)写明 2022 年 02 月停止售卖，已购买实例可正常使用但后续不再新增功能；这是通知发布时的说明，当前存量状态仍须核对。

按需求分支给出决策与建议，不要一律新建：

- 新增时序容量：先完成下方核对；未确认目标账号、地域当前仍可创建前，不把新建当作可行路径，按官方提示评估 Lindorm。
- 复用既有实例：已有满足需求的实例优先复用实例 ID，由调用方传入并确认账号、地域与引擎，不为建库或建账号重复建实例。声明 `ALIYUN::TSDB::HiTSDBInstance` 即表示由栈新建；复用外部实例时把既有 ID 传给下游，不保留仅用于新建的实例声明。模板里已写有实例资源，不是当前可新建的证据。
- 维护存量实例：续费、扩容、迁移或下线按最新官方通知与实例实际状态决定；停售不推断存量已停服或不受影响。改 `InstanceClass`、`InstanceStorage` 不可更新，不是原地扩容；若按替换处理等同再新建实例，仍受停售与目标账号、地域可创建安排约束。
- 确需新建：仅当官方通知或目标账号、地域的实际安排确认当前仍允许新建，且业务确需 TSDB 时，才按下文边界创建。

选型核对项：

1. 读官方资源页重要提示及其链接的停售通知原文，确认停售范围、时间与例外安排。
2. 核对目标账号、地域当前的实际可创建安排，以官方通知说明的渠道、控制台售卖信息或官方支持答复为准；资源类型仍存在、模板能解析都不证明可新建。
3. 核对存量实例的实际状态、引擎与归属，再决定复用或维护。

证据边界：

- 停售提示与通知只说明售卖状态和建议方向，不承诺 Lindorm 与 TSDB 的兼容性、数据迁移能力或 ROS 部署支持；是否满足业务与部署需求分别查 Lindorm 官方资料、迁移文档与 ROS 资源目录。
- 通知未说明的账号、地域例外或存量处置方式保持待查，不在选型结论或模板中臆断。
- TSDB 实例停售与 TSDB for InfluxDB® 版退市是不同事项，不要混用两份通知；后者见[建库专题](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。通知只反映发布时点的售卖状态，不能作为任何形态当前仍可购买的依据；InfluxDB® 当前安排以该专题引用的资源页提示与最新公告为准。
- 官方入口未返回售卖信息不改变停售前提，也不证明当前仍可创建。资源用途、必填性、类型、返回属性与更新标记以官方 ROS 资源页或 `GetResourceType` 为准，产品 API 元数据不能替代 ROS 资源定义；元数据查询临时不可用不证明资源类型或属性不受支持，改用官方 ROS 资源页核对，仍无法确认的保持待查。

## 规格与容量

- `InstanceClass` 是实例规格字符串；`InstanceStorage` 是以 GB 为单位的整数容量，两者不能混淆。
- 若 ROS 元数据英文摘要与中文属性表冲突，以资源 schema 约束和中文属性表核对语义；不要把 `InstanceClass` 当作容量、`DiskCategory` 当作请求 ID 或 `PayType` 当作 VPC ID。
- 官方资源页按版本标注规格：`tsdb.1x.basic`、`tsdb.3x.basic`、`tsdb.4x.basic` 为基础版，`tsdb.12x.standard`、`tsdb.24x.standard` 为标准版，`tsdb.48x.large`、`tsdb.96x.large` 为旗舰版；另列 `influxdata.n1.*`（如 `influxdata.n1.xlarge`）。以上为常见示例，完整枚举以官方资源页为准，勿当校验白名单。官方未给出规格名与引擎的对应关系，勿凭前缀推断引擎或判断能否配套建库、建账号；引擎以创建后返回的 `EngineType` 或既有实例实际引擎为准。区域可售安排以当前 schema 与售卖信息为准。
- 容量边界按版本判断：基础版与标准版 40–6000 GB，旗舰版 320–32000 GB；schema 整体范围 40–32000 GB 不能替代按规格判断。先按上述版本定出档位再选 `InstanceStorage`；扩存储或改规格按目标规格档位核对目标容量。

## 网络与可选配置

- 首次建栈或需要环境隔离时，可在同一栈中创建 VPC 和交换机后引用其 ID；已有企业网络或需要固定部署位置时，由调用方传入 `VPCId`、`VSwitchId`、`ZoneId`。复用既有网络或实例前，确认资源仍存在且属于目标账号与地域。
- 创建实例的必填输入共五项：`InstanceClass`、`InstanceStorage`、`VPCId`、`VSwitchId`、`ZoneId`，官方均标必填且无默认值，须由部署方提供。ROS 参数承载时，`InstanceStorage` 对应 Number，其余四项对应 String。
- 逐项核对语义绑定：`InstanceClass` 与 `InstanceStorage` 不互换、不共用输入；`VPCId`、`VSwitchId`、`ZoneId` 分别对应 VPC、交换机与可用区，`VSwitchId` 须属于 `VPCId` 指定的 VPC，`ZoneId` 须与实际部署一致。不接受 `InfluxDBDatabase` 的 `DBName` 或 `InfluxDBUser` 的 `UserName`、`Password`、`UserType` 等另一资源输入，别名不能替代必填网络输入；业务属性勿绑定创建开关。
- `PayType`、`PricingCycle`、`Duration` 是创建期的付费选择，联动条件、取值范围与误配排查见下文“常见配置故障排查”。
- `SecurityIpList` 为访问白名单列表（List，ROS 参数用 Json），元素可为单 IP 或 CIDR 网段字符串。官方示例包括 `127.0.0.1`、`192.168.0.1/24`；完整定义和业务开放范围以官方文档为准。
- `InstanceAlias` 仅是实例别名，便于人工识别，不能替代 `InstanceId` 参与依赖引用。

### 磁盘类型与实例形态

- [官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)把 `DiskCategory`（String，可选）描述为 TSDB for InfluxDB® 的磁盘类型；不推断缺省磁盘类型，默认值以官方资源页为准。
- 写入前先确认实例形态：新建实例创建前读不到返回属性 `EngineType`，不能以它作为写入前提；目标形态按官方规格与引擎说明或控制台售卖信息确认，不凭规格名前缀推断；复用既有实例按实际引擎确认（见上文“规格与容量”）。确为 TSDB for InfluxDB® 才写入，未确认前不写入。
- 仅 InfluxDB 形态按官方取值选型：已核实 `cloud_efficiency` 为高效云盘、`cloud_ssd` 为 SSD 云盘；属性表在其后还列有其它取值，完整取值以官方资源页为准，不凭部分示例补全或自造取值。
- 非 InfluxDB 形态官方未说明该属性效力，“设置 `DiskCategory` 即生效、磁盘已按模板变更”无官方依据，不得把填写当作磁盘已变更；磁盘需求另查对应引擎的官方产品资料。
- `DiskCategory` 不可更新，改磁盘类型按[存量 TSDB 实例配置变更与迁移核对](knowledge://clouds/aliyun/products/tsdb/instance-config-migration.md)分流。

## 常见配置故障排查

排查顺序：先确认付费方式，再判断时长单位与购买时长是否生效、是否越界，最后判断变更能否原地生效。付费三项在官方属性表中均标记为可选，必填项齐全或模板能解析都不代表付费配置有效。

### 付费与时长联动

- `PayType` 可取 `POSTPAY`（按量付费）或 `PREPAY`（包年包月）。官方资源文档未给出可复用默认值；部署方案要求明确付费方式时显式写入。
- `PricingCycle` 与 `Duration` 仅在 `PayType: PREPAY` 时生效。`PricingCycle` 可取 `Month` 或 `Year`，默认 `Month`；`Duration` 默认 1，在 `Month` 下为 1–9，在 `Year` 下为 1–3。`PayType` 为 `POSTPAY` 或未设置时不要写入这两项。
- 用 ROS 参数承载时，`PayType`、`PricingCycle` 对应 String，`Duration` 官方类型为 Integer、对应 Number；购买时长不与 `InstanceStorage` 共用同一输入。
- 资源 schema 摘要的 `AllowedValues` 是整体取值列表（如 `Duration` 摘要仅列 1–9），不体现按 `PricingCycle` 的条件范围；须按[官方中文属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)的条件范围核对，不要据摘要放宽 `Year` 的购买时长。

### 后付费却填写了时长单位与购买时长

- 判定：`PayType: POSTPAY` 时 `PricingCycle`、`Duration` 不生效，实例仍按量计费，填了 `Month` 或 `Duration: 12` 也不会变成包年包月。未显式写入付费方式时，同样不能把这两项当作已生效的预付费配置。
- 处置：确需按量付费就删除这两项；确需包年包月则显式写 `PayType: PREPAY` 并补齐合法时长。不要用“模板里写了时长”反推计费方式。
- 证据边界：官方属性表只说明这两项在 `PREPAY` 下有效，未说明后付费下写入是否报错；不要断言校验一定失败，计费以产品计费文档和实际账单为准。

### 预付费购买时长越界

- 判定：`PricingCycle: Month` 配 `Duration: 12` 超出按月上限 9，是越界配置；按年上限为 3。
- 处置：要覆盖 12 个月改用 `PricingCycle: Year` 与 `Duration: 1`，或把按月时长降到上限内。只写 `PayType: PREPAY` 时按默认 `Month` 与 `Duration` 默认 1 理解，需要更长周期必须显式写入这两项。

### 计划日后直接改付费方式

- 判定：官方属性表把 `PayType`、`PricingCycle`、`Duration` 都标记为不可更新，改付费方式不是原地更新路径，创建时的选择会长期固定；不可更新标记本身不说明 ROS 会替换还是拒绝。
- 处置：改付费属于不可更新变更，按[存量 TSDB 实例配置变更与迁移核对](knowledge://clouds/aliyun/products/tsdb/instance-config-migration.md)完成各项核对后再决定；未确认可新建前，不把“先按量、后转包年包月”当作可行演进路径，也不执行栈更新。
- 存量实例的付费转换是否另有产品侧路径，ROS 资源页未说明；查产品计费、续费文档或控制台确认，不在模板层面推断。

## 输出与更新

- 可用 `Fn::GetAtt` 返回 `InstanceId`、`EngineType`、`ConnectionString`、`PublicConnectionString`、`ReverseVpcIp`、`ReverseVpcPort`、`OrderId`。
- 需要订单 ID 时对本资源用 `Fn::GetAtt` 读取 `OrderId`，需要实例 ID 时读取 `InstanceId`；官方资料未说明 `Ref` 本资源的返回值，不要把 `Ref` 资源逻辑 ID 或输入参数当作返回属性的等价替代。
- 这些返回属性属于本创建型资源；只读查询实例信息支持哪些返回属性需另查其定义，不能把创建资源的输出推广到查询，也不能用查询结果代替创建资源。
- `EngineType` 是返回属性，不是选择引擎的输入属性；将实例用于 `ALIYUN::TSDB::InfluxDBUser` 前，先确认实例确实为 TSDB for InfluxDB。
- 创建期的规格、网络与付费选择不可原地更新；逐项允许更新标记、原地/迁移分流与更新原栈前的核对清单见[存量 TSDB 实例配置变更与迁移核对](knowledge://clouds/aliyun/products/tsdb/instance-config-migration.md)。

## 官方资料

- [ALIYUN::TSDB::HiTSDBInstance ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)
- [【通知】TSDB实例停止售卖说明](https://help.aliyun.com/zh/document_detail/432278.html)
