# 智能计算灵骏（EFLO）

智能计算灵骏是专为人工智能场景设计的 AI 计算公共云服务，支持十万卡级高性能网络扩展，单任务可扩展至万卡规模，提供运维管控、集群任务管理以及全面覆盖的监控与故障自愈能力，面向大模型/AIGC、自动驾驶、搜索推荐、科学智能、金融量化等场景提供大规模高密度算力支撑（[智能计算灵骏简介](https://help.aliyun.com/zh/intelligent-computing-lingjun/what-is-lingjun-intelligent-calculation-service)）。在 ROS 原生模板中通过 `ALIYUN::Eflo::*` 资源类型编排灵骏集群与灵骏网络到云上 VPC 的连接。

## 资源与选型

- **灵骏集群** `ALIYUN::Eflo::Cluster`：创建空灵骏集群及其初始空节点组，不购买、不导入节点（[创建灵骏集群](https://help.aliyun.com/zh/intelligent-computing-lingjun/create-lingjun-cluster)）。集群网络二选一：复用既有 VPD（`VpdId`）或经 `NewVpdInfo` 随集群新建，二者互斥。子网指定、字段约束与删除边界见[创建灵骏集群与网络规划](knowledge://clouds/aliyun/products/eflo/cluster.md)。
- **灵骏云上连接** `ALIYUN::Eflo::Vcc`：把已存在的灵骏网段（VPD）接入 VPC，可新购连接，也可接管已购未配置的包年包月实例仅做配置（[CreateVcc](https://help.aliyun.com/zh/intelligent-computing-lingjun/api-eflo-2022-05-30-createvcc)）。连接方式 `ConnectionType` 二选一：`VPC` 直连单个 VPC，或 `CENTR` 经既有 CEN 连通多个 VPC。条件必填、路由与计费、带宽替换边界、前置授权与异步创建见[购买与配置灵骏连接（VCC）](knowledge://clouds/aliyun/products/eflo/vcc.md)。
- **灵骏网段** `ALIYUN::Eflo::Vpd`：新建灵骏网段（VPD），供同栈的集群或连接引用（[ALIYUN::Eflo::Vpd](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eflo-vpd)）。复用已有资源还是同栈创建：`VpdId`、`VpcId`、`VSwitchId`、`ZoneId`、`CenId` 均为已有资源标识，由调用方参数提供或引用模板内已声明资源；需要网络随栈建删时，同栈新建 VPD 再引用。必填字段、网段规划与禁用网段见[创建灵骏集群与网络规划](knowledge://clouds/aliyun/products/eflo/cluster.md)。
- **组合编排**：集群与连接可引用同一个既有 VPD，彼此没有必然创建依赖。资源依赖、`Ref` / `Fn::GetAtt` 引用规则、条件创建与 schema 查询重试见[编排依赖、条件创建与 schema 查询](knowledge://clouds/aliyun/products/eflo/orchestration.md)。

## 关键约束

- 资源类型名区分大小写，逐字使用 `ALIYUN::Eflo::Cluster`、`ALIYUN::Eflo::Vcc`，不得按产品简称改写为 `ALIYUN::EFLO::Cluster` 等变体（[ROS 资源目录](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)）。
- 同名字段跨资源约束不同：`VpcId`、`VSwitchId`、`VpdId` 在 Cluster 中可选、在 Vcc 中必填；`Tags` 创建上限 Cluster 为 21、Vcc 为 20（[GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。必须按所属资源逐一核对，不得凭字段名或 API/SDK 参数推断 ROS 属性层级与必填性。
- `Bandwidth` 变更触发资源替换（[ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)），部署前先规划带宽容量；取值范围与升降配语义见[VCC 专题](knowledge://clouds/aliyun/products/eflo/vcc.md)。
- 可用输出有限，`Ref` / `Fn::GetAtt` 的合法目标与依赖规则见[编排专题](knowledge://clouds/aliyun/products/eflo/orchestration.md)。
- 字段核对顺序：先读本页与对应专题，直接使用已核实的字段与资源关系；未覆盖或存疑的字段（嵌套键名、枚举、输出、版本差异）再查 ROS `GetResourceType` 核对官方 schema（[GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。查询参数、工具选择、错误分类与重试、未确认字段处置见[编排专题](knowledge://clouds/aliyun/products/eflo/orchestration.md)。

## 专题导航

- [创建灵骏集群与网络规划](knowledge://clouds/aliyun/products/eflo/cluster.md)：网络选型、节点组、字段约束与删除边界。
- [购买与配置灵骏连接（VCC）](knowledge://clouds/aliyun/products/eflo/vcc.md)：连接方式、带宽与购买、前置授权与异步创建、条件必填与易错拼写。
- [编排依赖、条件创建与 schema 查询](knowledge://clouds/aliyun/products/eflo/orchestration.md)：引用与依赖、条件创建、命名保留、工具选择与查询重试。
