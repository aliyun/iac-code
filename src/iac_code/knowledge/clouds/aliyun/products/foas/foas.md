# 实时计算（FOAS）ROS 资源参考

实时计算（Alibaba Cloud Realtime Compute，FOAS）是阿里云的流式大数据计算服务，用于实时处理与分析流式数据。在 ROS 原生模板中涉及两类资源：`ALIYUN::FOAS::Cluster` 为独享模式订单创建集群，`ALIYUN::FOAS::Project` 创建实时计算项目并关联共享或独享集群。本页保留选型结论、关键约束与导航，下单决策与字段细节见同目录专题。

## 核心选型：是否建集群、如何下单

在 ROS 模板中规划实时计算项目时，按以下顺序判断：

1. **先判断共享还是独享。** `ALIYUN::FOAS::Cluster` 仅为独享模式订单创建集群；共享场景（项目 `DeployType` 为 `public`）不应新建集群，改用项目的 `OrderId`（共享集群订单 ID）关联已有共享集群。只有独享场景（`DeployType` 为 `cell`）才需要集群；已有可用独享集群时优先复用，把已有 `ClusterId` 传给项目即可，同样无需声明集群资源。
2. **确定独享后，决定复用订单还是新购。** 集群的 `OrderId`（复用已有订单 ID）与 `Order`（新购订单详情）互斥，只能指定其一；官方建议优先 `OrderId`；复用已有订单可避免重复下单产生费用。
3. **新购前确认前置条件。** 经 `Order` 新购要求服务角色 `StreamDefaultRole` 已被授予 `AliyunBSSFullAccess` 策略，且订单创建后不能取消；下单前须确认授权到位并已评估不可取消的费用风险。
4. **再定付费模式。** `Order.PayModel` 默认 `post`（按量付费）；选 `pre`（预付费）时才需配套购买时长 `Order.Period`，取值 1~12 个月，默认 1。预付费叠加不可取消是费用风险最高的组合，下单前先确认规格、时长与预算。

条件分支清单、新购前置检查、容量子字段与写法要点见[集群下单与复用选型](knowledge://clouds/aliyun/products/foas/cluster-order-selection.md)；漏读分支的典型失误与后果见下方易错边界。

## ALIYUN::FOAS::Cluster

为独享模式订单创建集群。关键约束概括（完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-cluster#concept-2363380)）：

- 必填 `ClusterName`、`Description`、`OssBucket`、`VSwitchId`；`ClusterName` 须匹配 `^[a-z][a-z0-9_]{2,63}$`，即小写英文字母开头，仅含小写字母、数字、下划线，长度 3~64；大写字母、连字符或数字开头均不合法。
- 外部依赖：`OssBucket` 填调用方已有的 OSS Bucket 名称，`VSwitchId` 填已有 VPC 交换机 ID，均由调用方提供，本资源不创建这些配套资源，建栈前先确认存在。
- 订单来源在 `OrderId` 与 `Order` 中二选一（见上方核心选型）；顶层允许更新的仅 `VSwitchId` 与 `Order`，`ClusterName`、`Description`、`OssBucket`、`OrderId` 不允许更新，命名与订单来源要在建栈前定稿。
- `OrderId` 既是可选属性也是合法输出；完整输出列表、`Order` 子字段边界与排查用法见[集群下单与复用选型](knowledge://clouds/aliyun/products/foas/cluster-order-selection.md)。

## ALIYUN::FOAS::Project

创建实时计算项目。关键约束概括（完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-project#concept-2363542)）：

- 必填 `DeployType`（`AllowedValues`：`cell` 独享 / `public` 共享）、`ManagerIds`（逗号分隔的管理员账号 ID 字符串，不是 JSON 列表）、`Name`（与 `ClusterName` 同一命名正则）。
- 独享项目通过可选 `ClusterId` 绑定集群：同模板声明集群时用 `Fn::GetAtt` 取其 `ClusterId` 输出建立依赖，复用已有集群时直接写入集群 ID；共享项目用可选 `OrderId` 关联共享集群订单；官方资料未对项目侧声明类似集群 `Order`/`OrderId` 的互斥约束，需要确认时查官方 schema。
- `ClusterId`/`OrderId` 与 `DeployType` 的条件配套关系现有官方资料未完整给出，不得臆断为硬性条件必填；配套边界与查询入口见[项目与集群的关联及字段边界](knowledge://clouds/aliyun/products/foas/project-cluster-binding.md)。
- 可用输出仅 `State`，不得对项目用 `Fn::GetAtt` 取 `OrderId`；需要订单 ID 输出时取集群资源的 `OrderId` 输出。`ManagerIds` 类型、两个 `OrderId` 语义差异等跨资源字段边界见[项目与集群的关联及字段边界](knowledge://clouds/aliyun/products/foas/project-cluster-binding.md)。

## 易错边界

- 三类最常见的选型失误：共享场景误建 `Cluster`；同时填写 `Order` 与 `OrderId`；未确认 `StreamDefaultRole` 授权、未评估订单不可取消风险就直接下预付费订单。判断细节见[集群下单与复用选型](knowledge://clouds/aliyun/products/foas/cluster-order-selection.md)。
- `Description` 集群必填、项目可选；`Name` 与 `ClusterName` 分属不同资源不可互换；两类资源的字段与输出边界差异见[项目与集群的关联及字段边界](knowledge://clouds/aliyun/products/foas/project-cluster-binding.md)。

## 官方资料

- `ALIYUN::FOAS::Cluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-cluster#concept-2363380
- `ALIYUN::FOAS::Project`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-project#concept-2363542

`Order` 子字段完整定义、条件必填性或版本差异未在本页与上述文档覆盖时，查 ROS `GetResourceType` 对应资源类型的官方 schema；仍无法确认时如实说明，不臆造约束。
