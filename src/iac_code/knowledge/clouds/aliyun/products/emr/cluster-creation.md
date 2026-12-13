# 创建 EMR 集群（ALIYUN::EMR::Cluster）

返回入口：[EMR 产品入口](knowledge://clouds/aliyun/products/emr/emr.md)

适用：模板需要由 ROS 栈创建并管理一个旧版 EMR 集群，而不是仅查询已有集群。`ALIYUN::EMR::Cluster` 基于旧版 EMR API，官方列举的早期集群类型包括 `HADOOP`、`KAFKA`、`DRUID`、`ZOOKEEPER`、`DATA_SCIENCE`、`GATEWAY` 等，常见示例并非完整枚举。若业务需要新版 API 的 `DATALAKE`、`OLAP`、`DATAFLOW`、`DATASERVING` 等类型，应核对新版 [`ALIYUN::EMR::Cluster2`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster2) 创建资源定义。

## 何时采用

- 集群生命周期应由 ROS 栈管理，创建后还要把 `ClusterId` 等属性输出给同栈资源或外部调用方。
- 需要一次性声明节点组、网络、安全组、元数据、软件版本等创建期配置。
- 仅想取得已有集群信息时不要使用本资源；改用[查询已有 EMR 集群](knowledge://clouds/aliyun/products/emr/cluster-query.md)。

## 创建期依赖与关键约束

必填属性位于 `Resources.<逻辑ID>.Properties` 下：`ChargeType`、`ClusterType`、`EmrVer`、`HostGroup`、`Name`、`NetType`、`UseLocalMetaDb`、`ZoneId`。只填写用户要求、必填或条件必填的属性，不为了“补默认值”而主动新增可选字段。

- 计费：`ChargeType` 常见规范取值为 `PostPaid`（按量付费）与 `PrePaid`（包年包月），官方 schema 还接受若干别名；用户限定业务取值时以用户约束为准。`ChargeType=PrePaid` 时提供 `Period`，单位月，官方允许值为 `1,2,3,4,5,6,7,8,9,12,24,36`；`AutoRenew` 表达包年包月自动续费选择。
- 网络与可用区：官方属性表确认 `NetType=VPC` 表示专有网络，此时 `VpcId` 与 `VSwitchId` 必填；`ZoneId` 必填。可用区、交换机和集群的实际匹配关系由部署环境确认，不要凭字段名推断网络层级。
- 机器组：`HostGroup` 是必填的机器组配置列表；列表项结构以官方 `HostGroup` 属性定义为准，不要按 ECS 或 API 参数推断 ROS 层级。用户以 `Json` 参数整体提供时可用 `Ref` 传入。
- 高可用：`HighAvailabilityEnable=true` 表示高可用集群，需要两个 master 节点，机器组配置必须满足。
- 网关集群：`ClusterType=GATEWAY` 时通过 `RelatedClusterId` 指向主集群 ID；该字段是集群 ID 引用，不是集群名称。
- 元数据：`UseLocalMetaDb` 表示是否使用本地 Hive 元数据库。`MetaStoreType` 官方列出 `local`、`unified`、`user_rds`；取 `user_rds` 时 `MetaStoreConf` 应为包含 `dbUrl` 等键的 JSON 字符串，完整键集以官方文档为准。
- 安全组：指定已有安全组用 `SecurityGroupId`；未指定 ID 时可用 `SecurityGroupName` 创建安全组。复用已有安全组的附加注意事项在官方摘要中不完整，采用前查官方属性说明。

## 常见可选能力

以下能力只在用户明确选择或条件成立时填写：

- 访问与凭据：`MasterPwd` 为 master 节点 SSH 密码，长度 8–30，其余复杂度以官方文档为准；敏感值应由调用方参数提供，不在模板中写明文。`SshEnable` 控制 SSH，`KeyPairName` 指定密钥对；密码与密钥的使用方式遵循用户指定。
- 网络与性能：`IoOptimized` 官方默认 `true`；`IsOpenPublicIp=true` 会分配公网 IP，摘要称默认带宽为 8 MB，单位与完整行为以官方文档为准。用户明确要求显式写入等于默认值的属性时仍应落实。
- 配置与引导：`Config`、`Configurations`、`ClickHouseConf`、`BootstrapAction`、`OptionSoftWareList`、`UserInfo` 等用于自定义配置、引导操作或组件选择；列表项或对象结构未在摘录中展开，引用子字段前查官方 schema。
- 其他资源关系：`ResourceGroupId` 指定资源组；`UserDefinedEmrEcsRole` 授权 EMR 内部 ECS 角色访问 OSS 等服务；`LogPath` 指定 OSS 日志路径。`Tags` 最多 20 项，每项含 `Key` 与 `Value`，键的完整约束以官方定义为准。
- 保留字段：`InitCustomHiveMetaDB`、`UseCustomHiveMetaDB` 为保留参数，无需填写，不要因字段存在而主动添加。
- 其他低频可选属性（如 `AuthorizeContent`、`DepositType`、`MachineType`、`WhiteListType`）仅在用户明确要求时填写，含义与取值以官方属性表为准。

## 可引用输出

官方列出 `Arn`、`ClusterId`、`HostGroups`、`MasterNodeInnerIps`、`MasterNodePubIps`。`ClusterId` 是单数集群 ID，可用于后续资源引用或数据源 `ClusterIds` 过滤列表。`HostGroups`、master IP 列表和 `Arn` 的元素结构需在引用具体子字段前查官方 schema；不要对创建资源取 `ClusterIds`。

## 易错边界

- `ClusterType` 在本资源为单值字符串；在 `DATASOURCE::EMR::Cluster2` 中是列表过滤条件，两者同名不同型。
- 创建资源输出单数 `ClusterId`；数据源输出复数 `ClusterIds` 和 `Clusters`。输出应读取用户指定资源的实际返回属性，不能直接引用资源对象本身。
- `EmrVer` 可用版本、`ClusterType` 完整枚举、`HostGroup` 子字段、名称完整字符规则等未完整给出时，先查官方资源定义或 ROS `GetResourceType`，不能臆造。
- 用户指定的逻辑 ID、参数名、引用表达式、约束和参数元数据应逐项保留；本页描述的是资源能力，不提供完整模板或命名方案。

## 官方资料

- [ALIYUN::EMR::Cluster 属性表、必填性、允许更新范围与输出](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster#concept-xsc-jmm-4fb)
- [`ALIYUN::EMR::Cluster2` 新版集群创建资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster2)
- [E-MapReduce 产品概述](https://help.aliyun.com/zh/emr/)
