# ALIYUN::CS::ASKCluster 字段明细

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页补充 ASK（ACK Serverless）集群资源的字段约束与返回属性说明，通用生成约束、引用规则与核对清单以主参考为准。以下属性路径均相对该资源的 `Properties`。本页约束仅适用于 `ALIYUN::CS::ASKCluster`，不得跨类型套用到 `ManagedKubernetesCluster` 或 `ClusterNodePool`。

## 必填与网络属性

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Name` | String | 是 | 集群名称，长度 1~63 个字符，可含大小写英文字母、汉字、数字和短划线（-），不得以短划线开头 |
| `VpcId` | String | 否 | VPC ID；官方备注要求与 `VSwitchIds` 成对指定，复用既有网络时两者同时传入，不得只设置其中一个 |
| `VSwitchIds` | List | 否 | 交换机 ID 列表，官方约束长度 1~3（Min 1 / Max 3）；留空时系统自动创建交换机；交换机须属于 `VpcId` 所指 VPC，通常选用不同可用区的交换机 |
| `ClusterSpec` | String | 否 | `ack.pro.small`（ACK Pro 专业版）/ `ack.standard`（标准版）；用户明确指定时显式写入（即使等于服务默认值），默认取值以目标官方 schema 为准 |

复用既有 VPC/交换机时优先显式引用（参数 `Ref` 或新建 VPC 资源输出）；省略 `VpcId` 与 `VSwitchIds` 以自动创建网络时，必须指定 `ZoneId`，ROS 在该可用区创建网络资源。

## 常用可选属性（仅在用户要求或条件满足时写入）

| 属性 | 类型 | 说明与约束 |
| --- | --- | --- |
| `Addons` | List | 集群安装组件列表；列表项字段以本资源官方 schema 为准，不跨类型套用 `ManagedKubernetesCluster` 的 Addons 约束 |
| `DeleteOptions` | List | 删除选项，仅在删除资源时生效；列表项字段按需查询官方 schema |
| `DeletionProtection` | Boolean | 集群删除保护，启用后集群不能被直接删除 |
| `EncryptionProviderKey` | String | KMS 托管密钥 ID，用于加密数据盘；官方说明仅专业版（ACK Pro，`ClusterSpec` 为 `ack.pro.small`）集群支持 |
| `EndpointPublicAccess` | Boolean | 是否开启 API Server 公网端点：`true` 开启；`false` 时不开放公网端点。与 `SnatEntry` 分别判断，互不替代 |
| `IpStack` | String | 集群 IP 栈：`ipv4`（单栈，默认）/ `ipv6`（双栈） |
| `KubernetesVersion` | String | Kubernetes 集群版本；可选版本随时间、地域变化，使用前查目标官方 schema 或版本说明 |
| `MaintenanceWindow` | Map | 集群维护窗口；子字段按需查询官方 schema |
| `PrivateZone` | Boolean | 是否启用 PrivateZone。`ServiceDiscoveryTypes` 选用 `PrivateZone` 时需先启用 PrivateZone 服务 |
| `ResourceGroupId` | String | 资源组 ID |
| `SecurityGroupId` | String | 安全组 ID |
| `ServiceCidr` | String | Service 网段，不得与 VPC 网段及容器网段冲突；未指定时的默认行为以官方 schema 为准，交付前离线核对与既有网络无冲突 |
| `ServiceDiscoveryTypes` | List | 集群内服务发现方式，官方约束长度 1~2（Min 1 / Max 2），可选 `CoreDNS`（Kubernetes 原生服务发现）或 `PrivateZone` |
| `SnatEntry` | Boolean | 是否为网络配置出公网 SNAT：VPC 已可出公网时设 `false`；既有 VPC 不能出公网且需要公网出站时设 `true`。与 `EndpointPublicAccess` 分别判断，互不替代 |
| `Tags` | List | 集群标签；列表项字段以官方 schema 为准 |
| `TimeZone` | String | 集群时区 |
| `ZoneId` | String | 可用区 ID。自动建网时必填 |

本资源官方属性表未列出 `ContainerCidr`、`PodVswitchIds`、`KeyPair`、`LoginPassword` 及内联 `NodePools` 等托管集群字段。未列出的字段在任务需要时查询本资源官方 schema 后使用，不凭字段名或 API/SDK 参数推断 ROS 层级，也不得把 `ManagedKubernetesCluster` 的网络插件（`ContainerCidr`/`PodVswitchIds`）、节点认证（`KeyPair`/`LoginPassword`）或内联 `NodePools` 约束直接套用到本资源。

## 返回属性（Fn::GetAtt）

`APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。属性名大小写敏感。

- `ClusterId`：集群 ID，供数据源或后续资源引用；`TaskId`：集群创建任务 ID，可用于输出创建任务标识。
- 内网凭证属性的官方拼写为 `PrivateUserKubConfig`（无 e，与 `DefaultUserKubeConfig` 拼写不同），不得凭直觉改写为 `PrivateUserKubeConfig` 等变体；取用前以目标官方 schema 核实。
- `DefaultUserKubeConfig`/`PrivateUserKubConfig` 属敏感凭证，写入 `Outputs` 会随资源栈输出暴露，仅在用户明确要求时输出并控制共享范围；也可按主参考改用 `DATASOURCE::CS::ClusterUserKubeconfig` 数据源控制内网/公网凭据与有效期，来源按用户指定选择。
- 不得对未在官方返回列表内的属性使用 `Fn::GetAtt`；仅生成模板不得声称已获取凭证或集群已创建。

## 官方来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster
