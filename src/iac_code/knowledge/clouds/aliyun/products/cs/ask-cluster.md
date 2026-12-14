# 新建 ASK / Serverless 集群（ALIYUN::CS::ASKCluster）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。

ASK（ACK Serverless）集群不管理 ECS 工作节点，也不需要节点池。应用无需自管节点容量时选它，可省去节点池的规格、磁盘与计费决策；需要自管工作节点时改用 [托管集群](knowledge://clouds/aliyun/products/cs/managed-kubernetes-cluster.md) 加 [节点池](knowledge://clouds/aliyun/products/cs/cluster-node-pool.md)。

## 不要套用托管集群的字段

本资源与 `ManagedKubernetesCluster`、`ClusterNodePool` 属不同 schema：官方属性表未列出 `ContainerCidr`、`PodVswitchIds`、`KeyPair`、`LoginPassword` 及内联 `NodePools`，因此网络插件网段、节点认证与内联节点池的约束都不能搬用。任务需要未覆盖字段时先查本类型官方 schema，不凭字段名或 API/SDK 参数推断层级。

## 名称与网络怎么给

- `Name` 必填，可含大小写英文字母、汉字、数字和短划线（-），完整长度约束以官方文档为准；`ClusterSpec`、`VpcId`、`VSwitchIds` 在官方属性表中均为可选。
- 复用既有网络时 `VpcId` 与 `VSwitchIds` 必须同时指定，不得只设置其中一个；`VSwitchIds` 官方约束长度 1~3，交换机须属于同一 VPC，通常选用不同可用区。留空时系统自动创建交换机；优先显式引用既有或新建网络资源，只有需求明确允许自动新建网络时才同时留空。
- `ServiceCidr` 为 Service 网段，不得与 VPC 网段及容器网段冲突，未指定时的默认行为以官方 schema 为准。

## 规格与公网能力

- `ClusterSpec` 取 `ack.pro.small`（ACK Pro 专业版）或 `ack.standard`（标准版）；用户指定规格时即使等于服务默认值也显式写入，默认取值以官方 schema 为准。`EncryptionProviderKey`（KMS 托管密钥加密数据盘）仅专业版可用。
- `SnatEntry` 决定是否为网络配置出公网 SNAT：VPC 已具备公网访问能力时设 `false`，既有 VPC 无法出公网又需要公网出站时设 `true`。`EndpointPublicAccess` 单独控制 API Server 公网端点（`true` 开放、`false` 不开放）。两者是独立开关，互不替代。
- `IpStack` 取 `ipv4`（单栈，默认）或 `ipv6`（双栈）。

## 服务发现

`ServiceDiscoveryTypes` 为集群内服务发现方式，官方约束列表长度 1~2，`CoreDNS` 表示 Kubernetes 原生标准服务发现，完整枚举以官方文档为准。`PrivateZone` 是另一个独立开关，控制是否启用 PrivateZone 服务发现，两者不互相替代。

## 其余可选能力

`Addons`、`KubernetesVersion`、`SecurityGroupId`、`ResourceGroupId`、`ZoneId`、`TimeZone`、`Tags`、`MaintenanceWindow`、`DeletionProtection`（启用后集群不能被直接删除）、`DeleteOptions`（仅删除资源时生效）等仅在用户要求或条件满足时写入，不主动补齐可选默认值；嵌套结构使用前查官方 schema。

## 返回与凭证

- 返回属性（`Fn::GetAtt`，大小写与拼写敏感，官方列表共 11 项）：`APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。集群标识用 `ClusterId`，`TaskId` 为集群创建任务 ID。
- 内网凭证属性的官方拼写是 `PrivateUserKubConfig`（无 e），与 `DefaultUserKubeConfig` 不同，不要自行"更正"。kubeconfig 类返回值属敏感凭证，仅在明确要求时写入输出并控制共享范围，也可改用 [集群访问凭证数据源](knowledge://clouds/aliyun/products/cs/cluster-access.md)。
- 不得对官方返回列表外的属性使用 `Fn::GetAtt`；仅生成模板不代表集群已创建或凭证已取得。
- 查询既有 ASK 集群时，[集群列表查询](knowledge://clouds/aliyun/products/cs/cluster-queries.md) 的 `ClusterType`/`Profile` 取值取决于创建时指定的类型；ASK 不管理 ECS 节点，节点池列表查询不是它的节点信息来源。

## 官方资料

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster
