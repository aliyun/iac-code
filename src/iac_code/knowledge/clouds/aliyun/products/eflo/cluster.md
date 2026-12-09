# 创建灵骏集群与网络规划

产品入口：[智能计算灵骏（EFLO）](knowledge://clouds/aliyun/products/eflo/eflo.md)。本页说明 `ALIYUN::Eflo::Cluster` 的资源用途、网络选择与易错边界；字段存疑时以官方 ROS 资源 schema 核对（[GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)），资源目录入口见 [ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)。

## 产品能力

`ALIYUN::Eflo::Cluster` 创建空灵骏集群及其拥有的初始空节点组（`InitialNodeGroup`），不购买、不导入节点。灵骏集群是使用灵骏计算节点的基本单位，分为基础灵骏集群与 PAI 灵骏集群（[创建灵骏集群](https://help.aliyun.com/zh/intelligent-computing-lingjun/create-lingjun-cluster)）；节点购买、分组管理与扩缩容在控制台完成（[管理灵骏集群和节点](https://help.aliyun.com/zh/intelligent-computing-lingjun/manage-lingjun-clusters-and-lingjun-nodes-1)）。更多节点组与节点分配由专门的节点组资源管理，确切资源类型名以官方资源目录为准，使用前核对。

## 网络选型：复用既有 VPD 还是新建

- 复用既有网络：`VpdId` 指向既有灵骏 VPD，可配 `SubnetIds` 指定该 VPD 下既有灵骏子网 ID 列表。Cluster 不创建、不删除该 VPD；删除资源仅调用 DeleteCluster。
- 新建网络：`NewVpdInfo` 在 CreateCluster 时新建网络，与 `VpdId`、`SubnetIds` 互斥，不得同时填写；内部键名未展开，使用前查官方 schema。`NewVpdInfo` 所建网络是否随集群删除回收未确认，使用前以官方文档确认。
- CreateCluster API 同样提供复用已有 VPD（连同子网）与新建网络两种模式（[CreateCluster](https://help.aliyun.com/zh/intelligent-computing-lingjun/api-eflo-controller-2022-12-15-createcluster)）。
- 需要网络随栈建删时，同栈用 `ALIYUN::Eflo::Vpd` 新建 VPD：必填 `Cidr` 与 `VpdName`，`VpdId` 经 `Fn::GetAtt` 输出后供 Cluster 或 Vcc 引用（[ALIYUN::Eflo::Vpd](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eflo-vpd)）；不要期望从 Cluster 输出取回新建 VPD 的 ID（见下文输出边界）。
- 同栈新建 VPD 时先规划网段：`Cidr` 建议使用 RFC 私有网段（如 10.0.0.0/8、172.16.0.0/12、192.168.0.0/16），不能使用 100.64.0.0/10、224.0.0.0/4、127.0.0.0/8、169.254.0.0/16 及其子网；灵骏网段互联或与 VPC 连接时确保地址不冲突（[ALIYUN::Eflo::Vpd](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eflo-vpd)）。
- 其余网络属性均为已有资源标识，由调用方参数提供或引用模板内已声明资源：`VpcId`（既有 VPC）、`VSwitchId` 与 `VSwitchZoneId`（既有 vSwitch 及其所在可用区）、`SecurityGroupId`（既有安全组）、`NimizVSwitches`（既有节点 vSwitch ID 列表，官方拼写即 `NimizVSwitches`，不要按直觉“纠正”）。

## 关键约束

- 必填仅两项：`ClusterName`（字符串，Length.Min=1）与 `InitialNodeGroup`（map）。`InitialNodeGroup` 内部键名未展开，使用前必须查官方 schema，不得凭字段名推断；可整体经 `Type` 为 `Json` 的参数 `Ref` 传入。
- `ClusterType` 当前版本仅支持 `Lite`；枚举可能随版本变化，以官方 schema 为准。
- `HpnZone`：随节点库存分配的灵骏物理集群标识（集群编号，[CreateCluster](https://help.aliyun.com/zh/intelligent-computing-lingjun/api-eflo-controller-2022-12-15-createcluster)）；填写前需确认实际分配，不得臆造取值。
- `IpAllocationPolicy`：集群 bond IP 分配策略（列表，Length.Min=1），当前版本列表项仅支持 `BondPolicy`；其中子网（Subnet）取值是 CIDR 块，不是子网 ID——`SubnetIds` 才是既有灵骏子网 ID 列表，二者不可混淆；列表项完整结构以官方 schema 为准。
- `TailIpVersion`：集群网络的 IP 版本，取值枚举未给出，需查官方 schema。
- `ResourceGroupId` 有继承与恢复语义：省略时继承资源栈的资源组；更新时若未继承到资源组则恢复初始资源组，不是简单可选字符串。
- `OpenEniJumboFrame`：是否为网络接口启用巨帧；`ClusterDescription`：创建时赋予的集群描述。
- `Tags`：创建时最多 21 个标签，列表项含 `Key`、`Value`。
- 其余可选字符串属性填写时须非空（Length.Min=1）。

## 输出与删除边界

- 唯一可用输出为 `ClusterId`，经 `Fn::GetAtt` 获取；官方目录仅列出该输出，不得臆造 `VpdId` 等返回值。若 Vcc 要使用集群经 `NewVpdInfo` 新建的 VPD，先查官方 schema 确认可用输出，或改用参数/独立 `ALIYUN::Eflo::Vpd` 资源提供的 VPD，不得臆造引用目标。
- 控制台删除集群前需先缩容移出集群下所有节点，且删除集群不会删除关联的 CPFS 集群（[管理灵骏集群和节点](https://help.aliyun.com/zh/intelligent-computing-lingjun/manage-lingjun-clusters-and-lingjun-nodes-1)）；ROS 资源的删除行为以资源定义为准，复用 `VpdId` 时不删除该 VPD。
- 待核实项汇总：`InitialNodeGroup` / `NewVpdInfo` 内部键名、`IpAllocationPolicy` 列表项完整结构、`TailIpVersion` 枚举、节点组资源类型名、`NewVpdInfo` 删除回收语义。任务必需时按[编排依赖、条件创建与 schema 查询](knowledge://clouds/aliyun/products/eflo/orchestration.md)的查询顺序核对；无法确认时在交付说明中写明，不得编造子字段或取值。
