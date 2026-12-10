# 管理集群节点池

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页讨论 `ALIYUN::CS::ClusterNodePool` 的使用决策、依赖与易错边界；集群创建见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)，节点池查询见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。

## 何时采用

- 为新建或既有 ACK 集群添加可独立管理的 ECS 节点池时，声明 `ALIYUN::CS::ClusterNodePool`；它管理实例规格、磁盘、节点数量、伸缩与运行时，不创建集群。
- 节点池只需随托管集群一次性创建且后续不需要独立更新定义时，可使用集群内联 `NodePools`；该列表不可更新，生命周期受集群资源约束。
- ASK（Serverless）不管理 ECS 工作节点，不使用本资源；`DATASOURCE::CS::ClusterNodePools` 只读，不能替代本资源创建或修改节点池。

## 依赖关系

- `ClusterId` 必填且不可更新。引用同栈集群资源或其 `ClusterId` 返回值时，引用本身形成隐式依赖；未直接引用时必须用 `DependsOn` 指向本模板集群资源。集群 ID 来自参数时，集群在模板外，不能对模板外集群写 `DependsOn`。
- `ScalingGroup` 必填，其中 `SystemDiskSize` 与 `VSwitchIds` 必填；`SystemDiskSize` 常见范围为 40~500 GiB，随版本可能变化。节点交换机须属于集群所在 VPC，唯一规格或唯一交换机仍使用单元素列表。
- `DATASOURCE::CS::ClusterNodePools` 需要覆盖同栈新建节点池时，若未直接引用该节点池资源，必须显式 `DependsOn` 指向节点池，确保查询发生在创建之后。

## 配置决策

- 独立节点池的节点数是顶层 `Count`；托管集群内联 `NodePools` 的期望节点数是 `ScalingGroup.DesiredSize`。两者属不同 schema，不要互相搬运。
- 提供 `NodePoolInfo` 时其 `Name` 必填。`ScalingGroup.InstanceTypes` 是 List，唯一规格即单元素列表；`SystemDiskCategory` 常见示例包括 `cloud_efficiency`、`cloud_ssd`、`cloud_essd`，实际可用性随地域与实例规格变化。`ImageId` 指定自定义镜像；官方约束要求 `ImageType` 与 `Platform` 至少指定其一。
- 计费：`InstanceChargeType` 常见取值为 `PostPaid`（按量付费）与 `PrePaid`（包年包月）；`PrePaid` 时需指定 `PeriodUnit`，`AutoRenew` 仅预付费生效，开启时 `AutoRenewPeriod` 条件必填。`Period` 与 `AutoRenewPeriod` 在官方中文文档中语义存在重叠，使用预付费前先核对目标 schema。
- 节点认证 `ScalingGroup.KeyPair` 与 `ScalingGroup.LoginPassword` 二选一，托管节点池仅支持 `KeyPair`；密码须满足官方复杂度要求，凭据经参数传入。
- 指定 `KubernetesConfig` 时必须提供 `Runtime` 与 `RuntimeVersion`，并与集群版本兼容；它与集群级 `Runtime` Map 的层级和类型不同。提供 `AutoScaling` 时 `Enable` 必填，为 `false` 时其余伸缩子字段不生效；`ScalingPolicy` 常见取值 `release`（标准模式）与 `recycle`（极速模式）。
- `SpotStrategy` 为 `SpotWithPriceLimit` 时才使用 `SpotPriceLimit`。`Tags` 仅作用于节点池创建的 ECS 实例；标签键不重复且不超过 128 字符，键值不得以 `aliyun`、`acs:` 开头或包含 `https://`、`http://`。实例规格、镜像与运行时和地域、可用区及集群版本的兼容性需部署前确认。

## 易错边界

- 官方 ROS 属性拼写是 `ScalingGroup.VSwitchIds`，不要写成 `VswitchIds`，也不能按 API/SDK 参数（如 `vswitch_ids`）推断 ROS 属性名；集群侧 Pod 交换机属性拼作 `PodVswitchIds`。
- `ScalingGroup.InternetMaxBandwidthOut` 的官方属性表标注 1~100 Mbit/s，同页示例使用 `0`。用户指定范围外取值时，先核对目标资源类型定义；仍无法确认时保留用户值并说明校验风险。
- `KubernetesConfig.Unschedulable` 的布尔调度行为在 ROS 属性表与 ACK 节点池 API 文档中描述相反；依赖该行为时先核实目标环境，不要凭字段名推断。
- 常见返回属性为 `NodePoolId`（单数）；数据源返回的是复数 `NodePoolIds` / `NodePools`，不要混用。模板校验通过不代表节点池已创建或实例规格可用。

官方依据：[ClusterNodePool 中文文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusternodepool)、[英文文档](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-clusternodepool)、[官方节点池示例](https://github.com/aliyun/ros-templates/blob/master/resources/cs/cluster-node-pool-case1.yml)。
