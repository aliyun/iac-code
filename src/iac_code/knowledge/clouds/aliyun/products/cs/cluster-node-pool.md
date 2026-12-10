# 为 ACK 集群创建节点池

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 `ALIYUN::CS::ClusterNodePool` 的采用时机、依赖与条件，并区分它与 `DATASOURCE::CS::ClusterNodePools` 的职责；完整属性、枚举与嵌套结构按[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusternodepool)核对。

## 何时采用

- 需要为新建或既有 ACK 集群管理 ECS 工作节点的实例规格、磁盘、节点数量、运行时、付费方式或伸缩时，使用独立资源 `ALIYUN::CS::ClusterNodePool`。
- 节点池随集群一次性创建且不需要独立更新时，可评估集群内联 `NodePools`；两者是不同 schema，独立资源用顶层 `Count` 表示节点数，内联定义用 `ScalingGroup.DesiredSize` 表示期望节点数，不能混用。
- ASK 不管理 ECS 工作节点，不要为其添加节点池。复用既有集群时只传入集群 ID，不重复声明集群资源；用户明确要求新建节点池时才创建节点池资源。

## 资源依赖

- `ClusterId` 必填且不可更新。同模板新建集群时，直接引用集群资源或其 `ClusterId` 返回值即形成隐式依赖；未直接引用时必须显式 `DependsOn` 集群资源。集群 ID 来自模板外参数（既有集群）时，不对该集群写 `DependsOn`。
- `ScalingGroup` 必填。其中 `SystemDiskSize` 必填，官方标注 40~500 GiB，范围随版本可能变化，超出时查目标 schema；`VSwitchIds` 必填，且须属于集群所在 VPC。属性拼写是 `VSwitchIds`，不要写成 `VswitchIds`，也不能按 API/SDK 参数（如 `vswitch_ids`）推断。
- `NodePoolInfo` 用于节点池名称等信息；提供该 Map 时其 `Name` 必填。
- 查询同栈新建节点池时，`DATASOURCE::CS::ClusterNodePools` 必须在相关节点池创建之后求值；未直接引用节点池资源时需要显式依赖。

## 会改变配置的条件

- `ScalingGroup.InstanceTypes` 是列表；唯一规格也写成单元素列表，并需与地域、可用区、镜像和集群版本兼容。
- `ScalingGroup.InstanceChargeType` 常见示例为 `PostPaid`（按量付费）与 `PrePaid`（包年包月）。选择 `PrePaid` 时需提供 `PeriodUnit`；`AutoRenew` 仅对 `PrePaid` 生效，开启后还需满足 `AutoRenewPeriod` 条件。`Period` 与 `AutoRenewPeriod` 的官方语义存在重叠，使用前按目标 schema 核实。
- `ScalingGroup.ImageType` / `Platform` 至少指定其一；自定义镜像用 `ImageId`。系统盘类型与 ESSD 性能等级的常见示例和地域可用性以官方 schema 为准。
- `ScalingGroup.KeyPair` 与 `LoginPassword` 二选一；托管节点池仅支持 `KeyPair`。密码满足官方长度与字符组合要求，凭据经参数传入，不硬编码。
- 指定 `KubernetesConfig` 时必须提供 `Runtime` 与 `RuntimeVersion`，并与集群版本兼容。`Unschedulable` 的官方语义与字段名直觉相反（`true` 表示调度新添加节点，`false` 表示扩容后设置为不可调度），修改调度行为前回读目标 schema。
- `AutoScaling.Enable` 是提供 `AutoScaling` 时的必填子字段；开启自动伸缩时再核对 `MinInstances`、`MaxInstances` 与伸缩类型。
- `ScalingGroup.InternetMaxBandwidthOut` 官方标注 1~100 Mbit/s。若需求值超出标注，不要静默改成其他值；保留需求值并说明差异，是否被云端接受需部署时结合目标地域与 API 版本验证。

## 返回值与易错边界

`Fn::GetAtt` 返回 `NodePoolId`。这是节点池资源的单数返回值，不能用于 `DATASOURCE::CS::ClusterNodePools`；后者返回 `NodePoolIds` 与 `NodePools`，查询条件与返回结构见[查询既有集群与节点池](knowledge://clouds/aliyun/products/cs/existing-cluster-queries.md)。实例规格库存、镜像兼容性、运行时兼容性和实际伸缩结果都发生在云端，需部署前或部署后结合真实环境确认。

## 官方来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusternodepool
- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-clusternodepool
- https://github.com/aliyun/ros-templates/blob/master/resources/cs/cluster-node-pool-case1.yml
