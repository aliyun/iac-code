# 创建灵骏集群与网络

`ALIYUN::Eflo::Cluster` 创建空灵骏集群及其拥有的初始空节点组，不购买、不导入节点；更多节点组与节点分配由专门的节点组资源管理（确切资源类型名在官方快照中截断，以资源目录为准）。本页适用于决定是否用该资源建立集群，以及如何选择既有网络与同栈网络。

## 何时采用

- 需要灵骏集群作为算力与网络管理单元时创建本资源；节点购买、导入与后续节点组扩展不在其职责内。
- 需要把灵骏 VPD 接入 VPC 或 CEN 时不要用 Cluster 完成，应使用 `ALIYUN::Eflo::Vcc`，见[配置灵骏云上连接](knowledge://clouds/aliyun/products/eflo/configure-vcc-connection.md)。
- 集群网络二选一：复用既有 VPD，或建集群时新建网络。复用既有 VPD 适合 VPD 已由其他栈或控制台管理的情况；确需随栈创建时再选 `NewVpdInfo`。

## 复用既有网络还是随栈创建

- 复用既有 VPD：填写 `VpdId`（可再用 `SubnetIds` 指定该 VPD 下既有灵骏子网）；Cluster 不创建、不删除该 VPD，适合 VPD 已由其他栈或控制台管理的情况。
- 建集群时新建网络：填写 `NewVpdInfo`，由 CreateCluster 随集群新建网络；与 `VpdId`、`SubnetIds` 互斥，不得同时出现。
- 删除集群仅调用 DeleteCluster；`NewVpdInfo` 所建网络是否随删除回收在官方快照中截断，删除前查官方文档确认。

## 依赖什么

- 复用 VPD 时，`VpdId` 指向既有灵骏 VPD；可与 `ALIYUN::Eflo::Vcc` 共用同一 VPD，二者无必然创建依赖。
- Cluster 不创建 VPC、vSwitch、安全组，也不管理它们的生命周期；`VpcId`、`VSwitchId`、`VSwitchZoneId`、`SecurityGroupId` 为既有云上资源标识，按需提供。同栈创建的云上资源经其返回值引用，复用已有资源用参数传入 ID。
- `InitialNodeGroup` 为必填 map，内部键名在官方快照中未展开；使用前核对官方 schema，不得凭字段名推断，可整体经 `Json` 类型参数 `Ref` 传入。

## 关键配置判断

- `ClusterName` 必填；`ClusterType` 在当前快照中的 `AllowedValues` 仅列出 `Lite`，版本差异以官方 schema 为准。
- `IpAllocationPolicy` 是集群 bond IP 分配策略，列表至少 1 项；快照中的列表项仅支持 `BondPolicy`，且子网取值是 CIDR 块而不是子网 ID；完整列表项结构以官方 schema 为准。
- `HpnZone` 是随节点库存分配的灵骏物理集群标识；填写前需确认实际分配结果，不得臆造取值，模板侧不证明库存可用。
- `ResourceGroupId` 省略时继承资源栈的资源组；更新时若未继承到资源组则恢复初始资源组，不是普通可选字符串。
- 其余可选能力按需启用：`OpenEniJumboFrame` 控制网络接口巨帧，`NimizVSwitches` 引用既有节点 vSwitch ID。
- `Tags` 创建时最多 21 个，每项含 `Key`、`Value`；`TailIpVersion` 的取值枚举快照未给出，需要时查官方 schema。
- 输出仅 `ClusterId`。若 Vcc 需要使用 `NewVpdInfo` 新建的 VPD，先确认可用输出；快照仅列出 `ClusterId`，不得臆造 `VpdId` 等返回值，必要时改用参数或独立资源提供的既有 VPD。

## 容易踩什么坑

- `NewVpdInfo` 与 `VpdId` / `SubnetIds` 互斥，同时填写无效；`VpdId` 本身可与 `SubnetIds` 配合。
- `IpAllocationPolicy` 中的子网取值是 CIDR 块；既有灵骏子网 ID 列表是 `SubnetIds`，两者不可混淆。
- `NimizVSwitches` 是官方拼写，不要按直觉改写。
- `VpcId`、`VSwitchId`、`VpdId` 在 Cluster 中可选、在 Vcc 中必填；`Tags` 上限也不同（21 对 20），同名字段按资源分别核对。
- 属性层级、必填性与输出清单以 ROS 资源目录为准，不要按 API/SDK 参数名或产品简称推断。

## 官方来源

- [ROS ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)：Cluster 属性约束、网络互斥关系、标签上限与输出的离线快照来源。
- 快照未展开或截断的字段，经 ROS `GetResourceType`（API 版本 2019-09-10）核对官方 schema 后再使用。
