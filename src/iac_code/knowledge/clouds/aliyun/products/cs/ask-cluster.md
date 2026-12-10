# 创建 ACK Serverless 集群

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 `ALIYUN::CS::ASKCluster` 的采用条件与易错边界；未覆盖字段按[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)核对。

## 何时采用

需要 Serverless 形态、不管理 ECS 工作节点时使用 `ALIYUN::CS::ASKCluster`。它不是 `ALIYUN::CS::ManagedKubernetesCluster` 的简化写法：两者的属性集、网络条件与返回属性不同。ASK 不需要 `ALIYUN::CS::ClusterNodePool`，也不要把 `DATASOURCE::CS::ClusterNodePools` 当作 ASK 的节点信息来源。

## 网络与依赖判断

- `Name` 必填，可含大小写英文字母、汉字、数字和短划线；完整长度约束以官方 schema 为准。
- `VpcId` 与 `VSwitchIds` 复用既有网络时必须成对指定。`VSwitchIds` 官方约束为 1~3 个，且属于同一 VPC；留空触发自动创建交换机时，默认行为按目标 schema 核对。跨可用区交换机可提高可用性。
- `ServiceCidr` 不得与 VPC 网段和容器网段冲突；未指定时的默认行为以官方 schema 为准。
- `SnatEntry` 只表示是否由集群为网络配置出公网 SNAT；`EndpointPublicAccess` 只控制 API Server 公网端点。二者独立判断，不能互相替代。
- `SecurityGroupId`、`ZoneId`、`ResourceGroupId` 等只在复用既有资源或明确指定时写入。

## 会改变选择的条件

- `ClusterSpec` 常见示例为 `ack.pro.small`（Pro）与 `ack.standard`（标准版）；用户明确选择时写入，即使等于服务默认值。
- `EncryptionProviderKey` 使用 KMS 托管密钥加密数据盘，官方说明仅 Pro 集群支持。
- `IpStack` 常见示例为 `ipv4`、`ipv6`；双栈网络需先确认 VPC、交换机与集群版本支持。
- `ServiceDiscoveryTypes` 官方约束为 1~2 项，`CoreDNS` 是 Kubernetes 原生标准服务发现的常见示例；`PrivateZone` 是独立开关，不要用服务发现列表代替。
- `KubernetesVersion`、`Addons`、维护窗口、删除保护、删除选项等按需求写入；嵌套结构以本类型 schema 为准。
- 本类型官方属性表未列出 `ContainerCidr`、`PodVswitchIds`、`KeyPair`、`LoginPassword` 和内联 `NodePools`；不要凭托管集群或 API 参数推断这些字段存在。

## 返回值与凭证边界

`Fn::GetAtt` 可用返回包括 `APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。`ClusterId` 供后续引用；`TaskId` 是创建任务标识。`PrivateUserKubConfig` 是官方拼写，不要自行更正为其他形式。kubeconfig 类返回值敏感，通常优先用 `DATASOURCE::CS::ClusterUserKubeconfig` 控制内网/公网与有效期。

## 官方来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster
