# 创建 E-MapReduce 集群

本专题整理 `ALIYUN::EMR::Cluster` 的创建时机、前置依赖、条件约束和易错边界。属性位于 `Resources.<资源逻辑ID>.Properties` 下；完整字段清单、截断字段的完整枚举与嵌套结构以 [`ALIYUN::EMR::Cluster` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster#concept-xsc-jmm-4fb) 为准。

## 何时采用

- 业务需要新的 EMR 集群、新的集群版本或节点组拓扑，并希望由当前栈管理其生命周期时，采用本资源。
- 只是查找已存在集群的 ID 或详情时，改用[查询已有 E-MapReduce 集群](knowledge://clouds/aliyun/products/emr/query-cluster.md)，不要为了查询而先建集群。
- 创建 `GATEWAY` 集群仍使用本资源，但必须先确定主集群 ID，并通过 `RelatedClusterId` 建立关联；网关集群不是主集群的替代资源。

## 必备输入与依赖

- 基础必填属性共 8 个：`ChargeType`、`ClusterType`、`EmrVer`、`HostGroup`、`Name`、`NetType`、`UseLocalMetaDb`、`ZoneId`。其中 `HostGroup` 是 list，可经 `Json` 类型参数整体传入，但列表项结构未在摘录中展开，写入前必须核对资源 schema。
- 集群身份与版本：`ClusterType` 官方常见示例包含 `HADOOP`、`KAFKA`、`DRUID`、`ZOOKEEPER`、`DATA_SCIENCE`、`GATEWAY` 等，不是完整枚举或校验白名单；`EmrVer` 未提供版本清单，按目标环境的已发布版本选择。
- `Name` 长度为 1–64 个字符，摘录确认可包含中文、字母、数字和连字符；其余字符规则以官方定义为准。
- `ZoneId` 必填；可用区、实例规格和 EMR 版本可用性由目标环境确认，不在知识页固化取值。
- 网络与安全组按来源选择：复用已有 VPC、交换机或安全组时，把对应 ID 写入 `VpcId`、`VSwitchId`、`SecurityGroupId`；同栈准备网络时，先由相应云产品资源创建并输出 ID，再让 EMR 集群引用。`NetType=vpc` 时必须提供 `VpcId` 与 `VSwitchId`。
- 安全组 ID 未指定时，可用 `SecurityGroupName` 创建安全组。复用已有安全组的附加注意事项在官方摘录中截断，采用前查资源 schema。
- 元数据：`UseLocalMetaDb` 是必填布尔值，表示是否使用本地 Hive 元数据库；`MetaStoreType` 可选 `local`（本地集群）、`unified`（统一元数据）、`user_rds`（用户 RDS）。选择 `user_rds` 时需提供 `MetaStoreConf`，即包含 `dbUrl` 等键的 JSON 字符串，完整键集以官方定义为准。

## 计费、高可用与常用能力

- `ChargeType` 的规范取值为 `PostPaid`（按量付费）与 `PrePaid`（包年包月）；资源 schema 另接受 `PayAsYouGo`、`Subscription` 等兼容别名，完整清单见 schema。无用户指定时优先写规范值。
- `ChargeType=PrePaid` 时必须提供 `Period`，单位为月，允许 `1、2、3、4、5、6、7、8、9、12、24、36`；`AutoRenew` 用于包年包月集群自动续费。
- `HighAvailabilityEnable=true` 表示高可用集群，需要两个 master 节点；`HostGroup` 的角色、规格和数量必须支撑该拓扑，但列表项结构未在摘录中展开，不要臆造字段层级。
- 访问与网络能力：`SshEnable`、`KeyPairName`、`MasterPwd` 控制 SSH 访问；`MasterPwd` 长度 8–30，其余复杂度规则摘录截断。master 密码是敏感值，应参数化传入，不要写入模板明文。
- `IsOpenPublicIp=true` 分配公网 IP，官方摘录称默认设置 8 MB 带宽，单位与完整影响以官方文档为准；`IoOptimized` 官方默认 `true`，业务明确要求该能力时仍显式写入。
- 归属与运维：`Tags` 最多 20 项，每项由 `Key` 与 `Value` 组成；`LogPath` 指向 OSS 日志路径，使用前确认路径与权限；`ResourceGroupId` 归属资源组；`EasEnable` 表示高安全集群；`UserDefinedEmrEcsRole` 指定 EMR 调用 ECS 资源所用角色。
- 其他高级能力涉及托管形态、实例代际、机器类型、可选服务、初始化脚本、配置和白名单等字段，例如 `DepositType`、`InstanceGeneration`、`MachineType`、`OptionSoftWareList`、`BootstrapAction`、`Config`、`ClickHouseConf`、`Configurations`、`AuthorizeContent`、`UserInfo`、`WhiteListType`。仅在业务明确需要时启用，结构与版本支持先查 schema。`InitCustomHiveMetaDB`、`UseCustomHiveMetaDB` 是官方标注的保留参数，不要当作当前元数据方案主动添加。
- 不要为“配置齐全”主动补齐可选默认值；用户或部署条件明确要求的能力才写入对应属性。

## 输出与引用

官方摘要列出的 `Fn::GetAtt` 输出为 `Arn`、`ClusterId`、`HostGroups`、`MasterNodeInnerIps`、`MasterNodePubIps`。后续资源或数据源需要新集群 ID 时，读取单数 `ClusterId`；`HostGroups`、master 节点 IP 列表与 `Arn` 的元素结构未在摘录中展开，引用子字段前查 schema。

## 易错边界

- 创建资源没有复数 `ClusterIds` 输出；取查询结果列表应引用数据源。
- `HostGroup` 必须是列表，不要因参数化写成普通对象。
- `UseLocalMetaDb`、`MetaStoreType` 与 `MetaStoreConf` 是不同层面的元数据选择；选择 `user_rds` 前，外部 RDS 依赖应已准备完整。
- 条件必要输入不要遗漏：`PrePaid` 对应 `Period`，`vpc` 对应 `VpcId` 与 `VSwitchId`，`GATEWAY` 对应 `RelatedClusterId`，`user_rds` 对应 `MetaStoreConf`，高可用对应双 master 节点组。
- 摘要未确认的字段保留未知并查询官方 schema，不推断缺失枚举、嵌套结构或默认值。

## 官方资料

- [`ALIYUN::EMR::Cluster` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster#concept-xsc-jmm-4fb)
- [E-MapReduce 产品指南](https://help.aliyun.com/zh/emr/)
