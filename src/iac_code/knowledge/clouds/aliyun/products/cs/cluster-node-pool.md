# 为集群管理工作节点（ALIYUN::CS::ClusterNodePool）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。

该资源为指定集群创建一个节点池，管理节点的计算规格、磁盘、数量与伸缩。集群同栈新建或已存在（ID 经参数传入）都适用；ASK / Serverless 形态不管理 ECS 工作节点，不需要节点池。

## 何时用独立资源、依赖什么

- 需要独立生命周期与更新能力（调整节点数量、伸缩组）时用本资源；集群内联 `NodePools` 随集群一次性创建且不可更新，见 [托管集群专题](knowledge://clouds/aliyun/products/cs/managed-kubernetes-cluster.md)。
- `ClusterId` 必填且不可更新：`Ref` 既有集群参数或本模板集群资源，引用即形成隐式依赖，未直接引用时须显式 `DependsOn` 指向集群资源；`DependsOn` 只能指向本模板已声明资源，集群 ID 来自参数时不需要也不能写。
- `ScalingGroup`（Map）必填，其中 `SystemDiskSize` 与 `VSwitchIds` 必填。`NodePoolInfo` 提供时 `Name` 必填（`ResourceGroupId` 可选），该 Map 不可更新；`KubernetesConfig` 可更新，`AutoScaling`、`Management`、`TeeConfig` 不可更新。

## 节点数量与规格

- 节点数写在顶层 `Count`（Integer，可更新）。本资源属性表没有 `DesiredSize`——那是集群内联 `NodePools` 的 `ScalingGroup` 字段，属不同 schema，不得凭字段名混用层级。
- `ScalingGroup.InstanceTypes` 是 List，唯一规格即单元素列表；规格须与镜像、地域/可用区兼容，兼容性在部署前确认。
- 节点交换机属性官方拼写为 `VSwitchIds`（大写 S），不要写成 `VswitchIds` 等变体，也不能按 API/SDK 参数（如 `vswitch_ids`）推断；交换机须属于集群所在 VPC，唯一交换机即单元素列表，可更新。集群侧 Pod 交换机则拼作 `PodVswitchIds`，各以自身官方 schema 为准。

## 计费与续费的条件字段

- `ScalingGroup.InstanceChargeType` 取 `PostPaid`（按量付费，默认）或 `PrePaid`（包年包月）。
- `PrePaid` 时需指定 `PeriodUnit`（`Month` 默认 / `Year`）。`AutoRenew` 仅 `PrePaid` 生效（默认 false），`AutoRenew=true` 时 `AutoRenewPeriod` 条件必填，`PeriodUnit` 为 `Month` 时取 1/2/3/6/12。
- `Period` 的官方中文措辞描述为节点自动续费周期：预付费且自动续费时生效且为必选值，`PeriodUnit` 为 `Month` 时取 1（默认）/2/3/6/12，其他周期单位取值以官方 schema 为准。该措辞与 `AutoRenewPeriod` 语义重叠，使用 `PrePaid` 前先按目标官方 schema 核实两字段再写入。
- 抢占式实例用 `SpotStrategy`（`NoSpot` / `SpotWithPriceLimit` / `SpotAsPriceGo`）；`SpotPriceLimit` 仅 `SpotWithPriceLimit` 时生效，价格最多支持 3 位小数。`ScalingPolicy` 取 `release`（默认，标准模式）或 `recycle`（极速模式）。

## 磁盘、镜像与节点登录

- `SystemDiskSize` 必填，单位 GiB，取值 40~500，可更新；范围随版本可能变化，超出时查目标 schema。`SystemDiskCategory` 取 `cloud_efficiency`（高效云盘，默认）/ `cloud_ssd` / `cloud_essd` / `cloud` / `ephemeral_ssd`，可用性随地域与实例规格变化；ESSD 用 `SystemDiskPerformanceLevel`（`PL1`/`PL2`/`PL3`），`SystemDiskEncrypted` 默认 false，`DataDisks` 为数据盘列表（字段查官方 schema）。
- `ImageId` 指定自定义镜像，默认使用系统镜像；官方 `ImageType` 行约束要求 `ImageType` 与 `Platform` 至少指定其一，`Platform` 取值随集群版本变化，使用前查目标 schema，不凭 API/SDK 参数推断。
- `KeyPair` 与 `LoginPassword` 二选一；托管节点池（`Management`）仅支持 `KeyPair`；密码 8~30 字符且须同时包含字母、数字和特殊字符，凭据经参数传入，不硬编码。
- `SecurityGroupId` 为节点安全组。`Tags` 只给 ECS 实例打标签：键不重复且不超过 128 字符，键值不得以 `aliyun`、`acs:` 开头或含 `https://`、`http://`。`ZoneIds` 为可用区列表，`RdsInstances` 用于关联 RDS 实例白名单。

## 公网带宽与文档差异处理

- `InternetChargeType` 取 `PayByBandwidth`（按带宽，默认）或 `PayByTraffic`（按流量）。
- `InternetMaxBandwidthOut` 官方中英文 ROS 文档标注取值范围 1~100 Mbit/s，可更新。用户明确指定的值按原样写入，即使落在文档标注范围之外也不擅自改写为默认值或范围内其他值，也不默认补写；同时在交付说明中注明该值与文档标注的差异，实际有效性以目标地域与 API 版本为准。离线校验通过不代表云端接受该取值。此规则同样适用于其他用户指定值与文档标注冲突的场景。

## 节点调度、运行时与自动伸缩

- 指定 `KubernetesConfig` 时 `Runtime` 与 `RuntimeVersion`（均为 String）必填，取值须与集群版本兼容。可选 `Labels`、`Taints`（不可更新）、`CmsEnabled`（默认 false）、`Unschedulable`（默认 false，语义与字段名直觉相反：`true` 表示调度新添加的节点，`false` 表示节点扩容后设置为不可调度）；`CpuPolicy`、`UserData`、`NodeNameMode` 等按需查官方 schema。
- 指定 `AutoScaling` 时 `Enable` 必填，`false` 时其他子字段不生效；`MinInstances`/`MaxInstances` 为伸缩上下限，`Type` 取 `cpu`（默认）/ `gpu` / `gpushare` / `spot`；`IsBondEip`、`EipBandwidth`、`EipInternetChargeType`（`PayByBandwidth` 默认 / `PayByTraffic`）等 EIP 字段按需查官方 schema。
- `Management` 为托管节点池配置，`TeeConfig` 为加密计算配置，子字段按需查询官方 schema。

## 返回与输出

返回属性只有 `NodePoolId`（节点池 ID），不要套用集群类型的返回列表。输出最短局部结构（占位符）：

```json
"Outputs": {
  "<输出名>": {"Value": {"Fn::GetAtt": ["<节点池逻辑ID>", "NodePoolId"]}}
}
```

## 官方资料

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusternodepool
- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-clusternodepool
- 官方示例：https://github.com/aliyun/ros-templates/blob/master/resources/cs/cluster-node-pool-case1.yml
