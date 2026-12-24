# 托管集群与节点池配置

返回主入口：[容器服务 Kubernetes 版（CS / ACK）](knowledge://clouds/aliyun/products/cs/cs.md)。

## 何时采用

- 需要节点级规格、磁盘、扩缩与登录方式控制时，用 `ALIYUN::CS::ManagedKubernetesCluster` 创建托管控制面，节点计算配置放在节点池 `ALIYUN::CS::ClusterNodePool`。
- 为已有集群挂接节点池：只声明 `ALIYUN::CS::ClusterNodePool`；`ClusterId` 用 `Ref` 引用既有集群参数，或 `Fn::GetAtt` 取本模板已声明集群的 `ClusterId`；不新建集群、VPC、交换机等网络资源，交换机、密钥对、镜像均来自既有输入。
- 同栈新建：集群 `VpcId` 引用既有 VPC，`VSwitchIds` 为节点交换机列表，通常选用该 VPC 中不同可用区的交换机并保持用户指定顺序；节点池 `ClusterId` 引用该集群资源或其输出。
- 不要求节点池时不声明节点池资源，也不在集群资源中补写节点规格、数量等节点属性。是否创建节点池、是否开放公网是场景选择，不是产品全局限制。

官方资源定义与示例：[ManagedKubernetesCluster](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-managedkubernetescluster)、[ClusterNodePool](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-clusternodepool)、[托管集群模板示例](https://github.com/aliyun/ros-templates/blob/master/resources/cs/managed-kubernetes-cluster-case2.yml)、[节点池模板示例](https://github.com/aliyun/ros-templates/blob/master/resources/cs/cluster-node-pool-case1.yml)。

## 对象边界

- 集群承载控制面与集群级配置；节点计算、磁盘、扩缩字段属于节点池的 `ScalingGroup`，不要写到集群上。
- 集群标识用 `Fn::GetAtt` 取 `ClusterId`；节点池标识用 `Fn::GetAtt` 取 `NodePoolId`。

## 集群网络与插件选择

- 集群规格 `ClusterSpec` 取值见产品入口「核心选型」。
- 网络插件通过 `Addons` 表达，在 `flannel` 与 `terway-eniip` 中按需求选择一种：
  - `Addons` 是组件对象列表。`Name`（组件名，String）必填，`Config`（组件配置，String）可选。无附加配置时可省略 `Config`，需要显式传入空配置时使用空字符串 `""`。最短局部片段：`{"Name": "flannel"}`。
  - 选 Flannel：`ContainerCidr` 指定 Pod 网段、`ServiceCidr` 指定 Service 网段；部署前核实两者与既有 VPC 及规划网段无冲突。
  - `ALIYUN::CS::ManagedKubernetesCluster.Addons` 选 Terway 时，`PodVswitchIds` 须为每个节点所在可用区至少指定一个独立的 Pod 交换机，不复用节点交换机，不额外设置 `ContainerCidr`。部署前核对 Pod 交换机的 CIDR 前缀长度。
- 集群建成后再安装或更新组件用 `ALIYUN::CS::ClusterAddons`，见[为既有集群安装与更新组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)；建集群时的 `Addons` 与建成后的组件治理不互相替代。
- 节点登录：`KeyPair`（既有 SSH 密钥对名称，按名称引用）与 `LoginPassword`（节点登录密码）二选一，使用密钥对时不再设置密码；不硬编码凭据。
- `EndpointPublicAccess` 控制 API Server 的公网端点。托管集群的默认值为 `false`，ASK 集群的配置见[创建 ASK Serverless 集群](knowledge://clouds/aliyun/products/cs/ask-cluster.md)。`SnatEntry` 单独控制自动 SNAT 出站。若关闭自动 SNAT 而业务仍需公网出站，确认既有网络已提供出口。
- 可选能力按需启用，不主动补默认值：`DeletionProtection`（删除保护）、`RrsaConfig.Enabled`（嵌套对象开关，开启服务账号 RAM 角色 RRSA）、`SecurityGroupId`（绑定既有安全组）、控制面日志 `ControlPlaneLogProject`（既有 SLS Project）、`ControlPlaneLogComponents`（采集组件列表）、`ControlPlaneLogTtl`（保留时长，单位天，类型以官方 schema 为准）；日志启用与保留受服务支持及授权约束。

## 节点池计算与磁盘配置

属性路径相对资源 `Properties`；类型与范围以官方资源定义为准。

- `NodePoolInfo.Name` 为嵌套对象下的节点池名称；`Count` 为整型节点数。
- `ScalingGroup`（对象）承载节点计算与磁盘配置，其中 `SystemDiskSize` 与 `VSwitchIds` 为必需配置：
  - `SystemDiskSize`：整型，单位 GiB，不要与 MB 混淆；摘录版本范围 40–500，范围随版本变化，以目标版本官方 schema 为准。
  - `ALIYUN::CS::ClusterNodePool.ScalingGroup.InstanceTypes` 和 `VSwitchIds` 单值也写成列表。指定 GPU 时核对[型号与卡数](knowledge://clouds/aliyun/products/ecs/gpu-availability.md)，仅凭架构和显存无法确认型号。无法核实时，在必填参数的描述中保留指定型号与卡数，不设默认值。
  - `SystemDiskCategory`（如 `cloud_essd`）、`InstanceChargeType`（按量付费为 `PostPaid`）按版本与地域选取；`ImageId` 需与集群版本、地域兼容。
  - `KeyPair` 为既有密钥对名称。
  - `InternetMaxBandwidthOut`：整型公网出带宽，`0` 表示不分配公网出带宽；`InternetChargeType`（常见示例 `PayByTraffic`）的枚举与适用条件离线资料未覆盖，使用前须查官方 ROS schema；可选，不主动补齐。
- `KubernetesConfig`（对象）一旦指定，必须同时提供 `Runtime` 与 `RuntimeVersion`，不能只写一半。

挂接已有集群的节点池最短局部片段（占位符，非完整模板）：

```json
{
  "Type": "ALIYUN::CS::ClusterNodePool",
  "Properties": {
    "ClusterId": { "Ref": "<已有集群参数名>" },
    "NodePoolInfo": { "Name": { "Ref": "<节点池名称参数名>" } },
    "ScalingGroup": {
      "InstanceTypes": [ { "Ref": "<实例规格参数名>" } ],
      "VSwitchIds": [ { "Ref": "<交换机参数名>" } ],
      "SystemDiskSize": "<整型GiB>"
    }
  }
}
```

控制台选择器与引用规则见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。

## 易错边界

- 列表属性（`InstanceTypes`、`VSwitchIds`、`PodVswitchIds`、`Addons`、`ControlPlaneLogComponents` 等）单值也保持列表结构；`Count`、`SystemDiskSize` 等整型字段不带引号。
- 实例规格、镜像、运行时、磁盘类别的兼容性需结合地域、账号与集群版本确认；无法离线确认时说明需查询官方 schema。
