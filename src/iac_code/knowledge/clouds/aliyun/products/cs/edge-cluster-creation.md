# 创建边缘托管版集群

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `ALIYUN::CS::ManagedEdgeKubernetesCluster` 的适用条件、依赖、建群时的初始组件决策与输出引用；标准托管版、ASK 与通用类型的选型见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)，集群建成后的组件补装见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。字段事实依据[官方 ManagedEdgeKubernetesCluster 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managededgekubernetescluster)与同页 GetResourceType 属性摘要。

## 何时采用

- 本类型用于创建 Kubernetes 边缘托管版集群实例。只有用户明确需要边缘托管形态时才选它；用户只要求“新建 ACK 集群”而未指明形态时，仍优先 `ALIYUN::CS::ManagedKubernetesCluster`。
- 本类型是新建集群资源，不接管既有集群。既有边缘集群只需查询、授权、补装组件或部署应用时，用对应数据源、`ALIYUN::CS::GrantPermissions`、`ALIYUN::CS::ClusterAddons` 等资源，不重复建群。
- 边缘托管版与标准托管版是不同 schema：标准托管版的名称长度、Terway 的 Pod 交换机要求、Flannel 的 `NodeCidrMask` 默认值等结论不能直接搬用。本页只写本类型官方资料给出的约束，其余按本类型官方定义核对，见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。

## 依赖与建栈前定案

- `Name` 必填（String）且不允许更新：集群名须以英文字母或数字开头，可包含英文字母、汉字、数字和短划线（-）。改名不能靠栈更新完成，须在建栈前定案。
- 网络复用与自动创建分开选择：`VpcId` 留空时由系统自动创建 VPC，官方说明自动创建的网段为 `192.168.0.0/16`；复用既有网络时传入既有 `VpcId` 与 worker 节点交换机 `VSwitchIds`（官方摘要标注长度 1~5），交换机必须属于该 VPC。已知网络 ID 经参数引用，不在本模板重复创建。
- 安全组复用与新建分开判断：`IsEnterpriseSecurityGroup`（Boolean）决定是否创建企业级（高级）安全组，官方说明该属性仅在未指定安全组 ID（官方描述写作 `security_group_id`）时生效，复用既有安全组时不起作用。本类型属性摘要未列出安全组 ID 的属性名与完整生效条件，按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managededgekubernetescluster)核对后再写入，不套用其他集群类型的属性名。
- 网段规划不能冲突：`ServiceCidr` 不得与 VPC 网段和容器网段冲突，`ContainerCidr` 不得与 VPC 网段冲突；两者与既有集群的网段一起在建栈前确定。
- 访问入口与出公网分别判断：`EndpointPublicAccess`（Boolean）只控制是否开启 API Server 公网端点，`SnatEntry` 只控制是否为网络配置 SNAT；官方说明 VPC 已能访问公网环境时 `SnatEntry` 设 `false`，其余情形按官方属性说明核对，两者互不替代。
- 节点认证 `KeyPair` 与 `LoginPassword` 二选一，凭据经参数传入不硬编码；`LoginPassword` 官方说明为 8~30 位并包含多类字符，完整复杂度规则查官方定义。
- 影响选型且需显式定案的可选项：`ClusterSpec` 常见取值 `ack.pro.small`（专业托管）与 `ack.standard`；`EncryptionProviderKey` 用 KMS 密钥加密数据盘，官方说明指向仅专业版可用（摘录截断，完整条件核对官方）；`Profile` 默认 `Edge`；`ProxyMode` 默认 `iptables`，另支持 `ipvs`；`IpStack` 默认 `ipv4`，另支持 `ipv6` 双栈；`CloudMonitorFlags` 默认 `false`，决定是否安装云监控插件；`TimeoutMins` 默认 60 分钟。用户明确指定的取值即使等于服务默认值也显式写入属性。
- `DeletionProtection` 开启后集群不可删除，删栈前先评估。内联 `NodePools` 官方摘要标注长度上限 1；边缘侧节点接入方式与云端 ECS 节点池的差异在摘录中未展开，按官方边缘集群文档核对，不套用[管理集群节点池](knowledge://clouds/aliyun/products/cs/node-pool-management.md)中标准 ECS 节点池的结论。

## 初始组件：Addons 必须建栈前定案

`Addons`（List，可选）不允许更新：网络、存储、日志、Ingress 与事件中心的取舍必须在创建集群前确定，栈更新改不了这份列表。官方 Addons 列表项结构为 `Name`（String，项内必填、不可更新）、`Config`（String，可选）、`Disabled`（Boolean，是否禁止组件默认安装）、`Version`（String，可选，不指定时默认最新版本）。`Config` 是字符串（内嵌 JSON 文本，内部 JSON 键以转义字符串书写），空配置写 `""`，不要写成对象。

- 网络二选一：Flannel 写 `{"Name":"flannel","Config":""}`，Terway 写 `{"Name":"terway-eniip","Config":""}`，创建集群时只能选一种网络类型。
- 存储二选一：CSI 需同时写 `csi-plugin` 与 `csi-provisioner` 两项；FlexVolume 写 `flexvolume` 一项。
- 日志与集群审计绑定：不开启日志服务就无法使用集群审计。需要审计时安装 `logtail-ds`，并二选一决定 Project 来源：复用既有 SLS Project 时在 `Config` 内写 `sls_project_name`；只写 `IngressDashboardEnabled` 则新建 SLS Project。
- Ingress：安装并开启公网写 `{"Name":"nginx-ingress-controller","Config":"{\"IngressSlbNetworkType\":\"internet\"}"}`；明确不安装写 `{"Name":"nginx-ingress-controller","Config":"","Disabled":true}`。
- 事件中心：可选但默认开启，组件为 `ack-node-problem-detector`，提供 Kubernetes 事件的存储、查询与告警，其关联的 Logstore 在 90 天内免费。开启写法的 `Config` 内含 `sls_project_name`（官方摘录在此截断，完整配置查官方文档）。事件中心属默认开启的组件，需要显式不安装时按官方 `Disabled`（禁止组件默认安装）的定义为该列表项写 `Disabled: true`，如 `{"Name":"ack-node-problem-detector","Config":"","Disabled":true}`；官方未单列事件中心关闭示例，其余开关字段不臆造。
- 集群建成后新增组件或调整组件配置用 `ALIYUN::CS::ClusterAddons`（其 `Addons` 允许更新），不为此修改或重建集群资源，见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。

只示意组合方式的最小局部片段（完整属性定义与可运行示例见官方文档）：

```json
"Addons": [
  {"Name": "flannel", "Config": ""},
  {"Name": "csi-plugin", "Config": ""},
  {"Name": "csi-provisioner", "Config": ""},
  {"Name": "logtail-ds", "Config": "{\"IngressDashboardEnabled\":\"true\"}"},
  {"Name": "nginx-ingress-controller", "Config": "", "Disabled": true}
]
```

## 输出引用与易错边界

- 官方文档 `Fn::GetAtt` 列出的返回属性为 `ClusterId`、`TaskId`、`APIServerSLBId`、`IngressSLBId`、`Nodes`、`ScalingGroupId`、`ScalingConfigurationId`、`ScalingRuleId`、`WorkerRamRoleName`，以及 kubeconfig 类 `DefaultUserKubeConfig` 与官方拼写为 `PrivateUserKubConfig` 的内网凭证（已对照官方资源页核对，为完整清单）。把集群 ID 交给节点池、授权、组件安装或数据源时用 `Fn::GetAtt` 取 `ClusterId`；不要对官方未列出的属性取返回值。
- kubeconfig 类返回是敏感凭证，写入 `Outputs` 会随资源栈输出暴露，仅在用户明确要求时输出；读取既有集群凭证用 `DATASOURCE::CS::ClusterUserKubeconfig`，见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。
- 按环境或模式只在部分场景建群时，集群资源与引用其属性的输出声明同一 ROS `Condition`：条件不成立时不建群、不输出，条件成立时必填要求不变，见[ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- 常见错误：把 `Addons` 当作可更新列表，在栈更新时切换网络或存储插件；同时装 Flannel 与 Terway，或同时装 CSI 与 FlexVolume；把 `Config` 写成对象；需要集群审计却省略日志组件；期望通过栈更新修改 `Name`；把标准托管版的字段约束直接套到边缘类型。
- 模板静态校验通过不代表集群已创建、组件已安装或边缘节点已接入；实际结果在资源栈执行后结合真实环境确认。

官方依据：[ManagedEdgeKubernetesCluster 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managededgekubernetescluster)、[GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managededgekubernetescluster#concept-2493912)、[ACK 产品文档](https://help.aliyun.com/zh/ack/)。
