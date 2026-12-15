# 灵骏 EFLO 产品参考

智能计算灵骏（EFLO）是面向人工智能场景的高扩展性公共云算力服务，官方介绍其支持十万卡级高性能网络扩展、单任务万卡规模扩展，并提供运维管控、集群任务管理、监控与故障自愈能力，适合大模型与 AIGC、自动驾驶、搜索推荐、科学智能等业务（[智能计算灵骏简介](https://help.aliyun.com/zh/intelligent-computing-lingjun/what-is-lingjun-intelligent-calculation-service)）。在 ROS 中，本参考覆盖 `ALIYUN::Eflo::Cluster` 与 `ALIYUN::Eflo::Vcc`：前者创建空灵骏集群和初始空节点组，后者把既有灵骏 VPD 接入 VPC 或 CEN。本页与专题用于产品选型、模板设计与配置排查，不证明库存、账号权限、云端部署结果或运行时健康。

## 核心选型与专题导航

- 需要灵骏集群承载算力时选 `ALIYUN::Eflo::Cluster`：该资源只创建空集群和初始空节点组，不购买、不导入节点；网络可复用既有 VPD，也可在建集群时新建，两者互斥。详见[创建灵骏集群与网络](knowledge://clouds/aliyun/products/eflo/create-cluster-and-network.md)。
- 需要把既有灵骏 VPD 接入云上网络时选 `ALIYUN::Eflo::Vcc`：直连 VPC 用 `ConnectionType: VPC`，经 CEN 用 `CENTR` 并提供既有 CEN 实例；已购未配置的订阅实例可经 `VccId` 接管配置。详见[配置灵骏云上连接](knowledge://clouds/aliyun/products/eflo/configure-vcc-connection.md)。
- 需要核对字段约束、取值范围或版本差异时，先读[核对 ROS 资源 Schema](knowledge://clouds/aliyun/products/eflo/check-ros-schema.md)，再按官方入口查询。
- 先确定 VPD 来源：复用已有 VPD，还是随集群新建。Cluster 与 Vcc 可共同引用同一个既有 VPD，彼此没有必然创建顺序；属性引用已形成隐式依赖时，不要叠加无实际顺序意义的 `DependsOn`。
- Vcc 只连接既有 VPD，不创建 VPD、VPC、vSwitch 或 CEN；这些资源可由调用方传入，也可在同栈中另行创建后再引用。

## 全局约束与依赖

- 资源类型名与官方目录逐字一致：`ALIYUN::Eflo::Cluster`、`ALIYUN::Eflo::Vcc`；官方拼写 `NimizVSwitches`、`AccessCouldService`，不要按直觉改写。
- 同名属性跨资源约束不同：`VpcId`、`VSwitchId`、`VpdId` 在 Cluster 中可选、在 Vcc 中必填；创建时 `Tags` 上限 Cluster 为 21、Vcc 为 20。
- 可用输出属性仅 Cluster 的 `ClusterId` 与 Vcc 的 `VccId`，`Fn::GetAtt` 不得取未列出的属性，也不要向 Cluster 取 `VpdId`。
- 官方快照未展开或截断的嵌套字段（如 `InitialNodeGroup`、`NewVpdInfo` 内部键名、`TailIpVersion` 枚举、节点组资源类型名）先核对官方 schema，不得凭字段名推断。

## 查询入口

1. 先读本页与对应专题，确认能力、约束与操作判断已覆盖。
2. 专题未覆盖或存疑的字段，用 ROS `GetResourceType`（API 版本 2019-09-10，参数 `ResourceType`）核对目标官方 schema，或查询其对应官方文档；查询失败或结果不完整时如实标注字段未确认，不得当作接口不支持，也不得凭记忆补全 schema。

## 官方资料

- [智能计算灵骏简介](https://help.aliyun.com/zh/intelligent-computing-lingjun/what-is-lingjun-intelligent-calculation-service)：产品定位与能力边界。
- [ROS ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)：资源类型、必填属性、约束与输出的离线快照来源；实时差异经 `GetResourceType` 核对。
