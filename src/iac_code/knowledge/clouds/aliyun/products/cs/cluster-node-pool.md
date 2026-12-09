# ALIYUN::CS::ClusterNodePool 字段明细

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页补充节点池资源的字段约束、计费条件字段与文档差异处理，通用生成约束、依赖规则与核对清单以主参考为准。以下属性路径均相对该资源的 `Properties`。

## 顶层属性

| 属性 | 类型 | 必填 | 可更新 | 说明 |
| --- | --- | --- | --- | --- |
| `ClusterId` | String | 是 | 否 | 所属集群 ID；`Ref` 既有集群参数或本模板集群资源（引用形成依赖，否则须 `DependsOn`） |
| `ScalingGroup` | Map | 是 | 是 | 节点伸缩组配置，见下表 |
| `Count` | Integer | 否 | 是 | 节点池节点数量，写在顶层；本资源属性表无 `DesiredSize`，见表后 schema 区分说明 |
| `NodePoolInfo` | Map | 否 | 否 | 节点池信息：`Name`（String，提供该 Map 时必填）、`ResourceGroupId`（String，可选） |
| `KubernetesConfig` | Map | 否 | 是 | 指定时需提供 `Runtime` 与 `RuntimeVersion`；子字段见下文 |
| `AutoScaling` | Map | 否 | 否 | 自动伸缩配置，子字段见下文 |
| `Management` | Map | 否 | 否 | 托管节点池配置；托管节点池认证仅支持 `KeyPair`，其余子字段按需查询官方 schema |
| `TeeConfig` | Map | 否 | 否 | 加密计算配置，子字段按需查询官方 schema |

schema 区分：独立 `ALIYUN::CS::ClusterNodePool` 资源的节点数是顶层 `Count`（官方中英文属性表均无 `DesiredSize`）；`ALIYUN::CS::ManagedKubernetesCluster` 文档中内联 `NodePools` 的 `ScalingGroup` 属性表则含 `DesiredSize`（期望节点数）。两者是不同 schema，不得凭字段名跨 schema 混用属性层级。

## ScalingGroup 字段（完整路径均为 Properties.ScalingGroup.*）

必填：

| 字段 | 类型 | 约束 |
| --- | --- | --- |
| `SystemDiskSize` | Integer | 系统盘大小，单位 GiB，取值 40~500；可更新；范围随版本可能变化，超出时查目标 schema |
| `VSwitchIds` | List | 节点交换机列表，须属于集群所在 VPC；唯一交换机即单元素列表；可更新。官方拼写为 `VSwitchIds`（大写 S），不要写成 `VswitchIds` 等变体，也不能按 API/SDK 参数（如 `vswitch_ids`）推断 ROS 属性名 |

常用可选（仅在用户要求或条件满足时写入）：

| 字段 | 类型 | 说明与约束 |
| --- | --- | --- |
| `InstanceTypes` | List | 实例规格列表；唯一规格即单元素列表，规格须与镜像、地域/可用区兼容，兼容性需部署前确认 |
| `SystemDiskCategory` | String | `cloud_efficiency`（高效云盘，默认）/ `cloud_ssd`（SSD 云盘）/ `cloud_essd`（ESSD 云盘）/ `cloud`（普通云盘）/ `ephemeral_ssd`（本地 SSD 盘）；可用性随地域与实例规格变化 |
| `SystemDiskPerformanceLevel` | String | ESSD 性能等级 `PL1` / `PL2` / `PL3` |
| `SystemDiskEncrypted` | Boolean | 系统盘加密，默认 false |
| `ImageId` | String | 自定义镜像 ID，默认使用系统镜像 |
| `ImageType` / `Platform` | String | 官方 `ImageType` 行约束要求二者至少指定其一；`Platform` 取值随集群版本变化，使用前查目标官方 schema，不凭 API/SDK 参数推断 |
| `InstanceChargeType` | String | `PostPaid`（按量付费，默认）/ `PrePaid`（包年包月） |
| `PeriodUnit` | String | `InstanceChargeType` 为 `PrePaid` 时需指定付费周期单位：`Month`（默认）/ `Year` |
| `Period` | Integer | 官方中文文档描述为节点自动续费周期：选择预付费且自动续费时才生效，且为必选值；`PeriodUnit` 为 `Month` 时取值 1（默认）/2/3/6/12，其他周期单位取值以目标官方 schema 为准。文档措辞与 `AutoRenewPeriod` 存在重叠，使用 `PrePaid` 时先按目标官方 schema 核实两字段语义再写入 |
| `AutoRenew` | Boolean | 仅 `PrePaid` 生效，默认 false |
| `AutoRenewPeriod` | Integer | `PrePaid` 且 `AutoRenew` 为 true 时生效且条件必填；`PeriodUnit` 为 `Month` 时取值 1/2/3/6/12 |
| `KeyPair` / `LoginPassword` | String | 二选一；托管节点池仅支持 `KeyPair`；密码 8~30 字符，须同时包含字母、数字和特殊字符；凭据经参数传入 |
| `InternetChargeType` | String | 公网计费：`PayByBandwidth`（按带宽，默认）/ `PayByTraffic`（按流量） |
| `InternetMaxBandwidthOut` | Integer | 公网出带宽最大值，单位 Mbit/s，可更新；官方 ROS 文档标注 1~100，见下文差异说明 |
| `SecurityGroupId` | String | 节点安全组 |
| `SpotStrategy` | String | `NoSpot` / `SpotWithPriceLimit` / `SpotAsPriceGo` |
| `SpotPriceLimit` | List | 仅 `SpotStrategy` 为 `SpotWithPriceLimit` 时生效；价格最多支持 3 位小数 |
| `ScalingPolicy` | String | 伸缩模式：`release`（默认，标准模式）/ `recycle`（极速模式） |
| `DataDisks` | List | 数据盘配置列表，字段查询官方 schema |
| `Tags` | List | 仅给 ECS 实例打标签；标签键不重复且不超过 128 字符，键值不得以 `aliyun`、`acs:` 开头或含 `https://`、`http://` |
| `ZoneIds` / `RdsInstances` | List | 可用区列表；RDS 实例白名单关联 |

## KubernetesConfig 子字段（完整路径 Properties.KubernetesConfig.*）

指定 `KubernetesConfig` 时 `Runtime`（String）与 `RuntimeVersion`（String）必填，取值须与集群版本兼容。可选字段：

- `Labels`（List）：节点标签；`Taints`（List）：污点，不可更新。
- `CmsEnabled`（Boolean，默认 false）：节点云监控。
- `Unschedulable`（Boolean）：ROS 属性表与 [ACK 节点池 API](https://help.aliyun.com/en/ack/ack-managed-and-ack-dedicated/developer-reference/api-cs-2015-12-15-modifyclusternodepool) 对布尔值的调度行为描述相反。依赖这一行为时，先核实目标环境的 ROS 行为。
- 另有 `CpuPolicy`、`UserData`、`NodeNameMode` 等字段，任务需要时查询官方 schema 后使用。

## AutoScaling 子字段（完整路径 Properties.AutoScaling.*）

- `Enable`（Boolean）：指定 `AutoScaling` 时必填；true 开启自动伸缩，false 时其他子字段不生效。
- `MinInstances` / `MaxInstances`（Integer）：伸缩实例数上下限。
- `Type`（String）：`cpu`（默认）/ `gpu` / `gpushare` / `spot`。
- 另有 `IsBondEip`、`EipBandwidth`、`EipInternetChargeType`（`PayByBandwidth` 默认 / `PayByTraffic`）等 EIP 相关字段，按需查询官方 schema。

## 公网出带宽的文档差异处理

ROS 属性表将 `ScalingGroup.InternetMaxBandwidthOut` 的范围标为 1~100 Mbit/s，同页示例却使用 `0`。用户指定范围外的值时，按目标 ROS 资源类型定义核对。仍无法确认时，说明冲突与校验风险，保留用户指定的值供确认。

## 返回属性（Fn::GetAtt）

`NodePoolId`：节点池 ID。输出示例（占位符）：

```json
{
  "Outputs": {
    "<输出名>": {
      "Value": {"Fn::GetAtt": ["<节点池逻辑ID>", "NodePoolId"]}
    }
  }
}
```

## 官方来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusternodepool
- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-clusternodepool
- https://github.com/aliyun/ros-templates/blob/master/resources/cs/cluster-node-pool-case1.yml
