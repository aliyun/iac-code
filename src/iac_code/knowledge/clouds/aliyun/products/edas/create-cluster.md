# 创建 EDAS 集群

[返回 EDAS 主入口](knowledge://clouds/aliyun/products/edas/edas.md)

`ALIYUN::EDAS::Cluster` 用于在 ROS 中创建 EDAS 集群（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-cluster#concept-2454976)）。需要当前栈管理集群生命周期、没有可复用的集群 ID，或后续应用需要明确的同栈集群标识时采用；如果只需要已有集群信息，改用 `DATASOURCE::EDAS::Clusters`，不要为了查询而创建集群。

## 何时采用

- 新建集群：由当前栈创建并管理集群，后续资源通过该资源输出获取 `ClusterId`。
- 复用集群：已知目标集群 ID 时，由调用方传入该 ID；只有集群尚不存在或生命周期确需同栈管理时才新建。
- 承载 ECS 应用：`ALIYUN::EDAS::Application` 和 `ALIYUN::EDAS::DeployGroup` 适用于 ECS 集群应用，配套集群应选择 `ClusterType=2`。
- Kubernetes 或 Swarm 目标：先按 `ClusterType` 的官方口径确认资源能力，不把 ECS 应用与分组规则外推到其他集群类型。

## 关键条件

- `ClusterName` 必填，string。官方约束为长度 1～64 个字符，可包含英文字母、数字、下划线（`_`）和英文句点（`.`）。
- `ClusterType` 必填，integer。官方取值口径为 `1` Swarm 集群、`2` ECS 集群、`3` Kubernetes 集群；不要按字段名猜测业务含义。
- `NetworkMode` 必填，integer。官方取值口径为 `1` 经典网络、`2` VPC。选择 `2` 时必须提供 `VpcId`；选择 `1` 时不需要。
- `VpcId` 为 string。官方属性表将其标为可选，但在 `NetworkMode=2` 时条件必填；复用已有 VPC 时由调用方提供 ID。
- `LogicalRegionId` 为可选自定义命名空间 RegionId，格式为 `物理地域:自定义命名空间标识`。后续应用若填写 `LogicalRegionId`，须与集群所在命名空间一致；不要与数据源侧同名属性混淆。
- `OversoldFactor` 为可选 integer，官方 `AllowedValues` 为 `2`、`4`、`8`，分别对应 1:2、1:4、1:8，仅适用于 Docker CPU 集群超卖。其他集群形态是否适用未在来源中确认，不要外推。
- `ResourceGroupId` 为可选资源组 ID；没有明确资源组决策时，不要主动补齐。
- 可用 `Fn::GetAtt` 输出为 `ClusterId`、`ClusterName`、`ClusterType`、`IaasProvider`；不要使用官方输出列表之外的自造属性名。

## 组合与复用

- 同栈创建应用时，把集群资源的 `ClusterId` 传给 `ALIYUN::EDAS::Application`；复用已有集群时，由调用方提供集群 ID。
- 获取同栈新建集群的确定 ID，直接对该集群资源使用 `Fn::GetAtt`，不要用数据源返回的集群 ID 列表替代。
- 不要把应用 `AppId`、部署分组 `Id` 或数据源 `ClusterIds` 列表填入需要单个 `ClusterId` 的字段。
- 参数化时，`ClusterType`、`NetworkMode`、`OversoldFactor` 对应 `Number` 参数；`ClusterName`、`VpcId`、`LogicalRegionId`、`ResourceGroupId` 对应 `String` 参数。

## 易错边界

- `ClusterType`、`NetworkMode`、`OversoldFactor` 是 integer，JSON 值不要加引号，也不要用 `String` 参数传递。
- VPC 模式漏写 `VpcId` 是常见错误；经典网络模式下不要按默认思维补写。
- `LogicalRegionId` 在集群侧是自定义命名空间 RegionId，在数据源侧是命名空间过滤条件，按所属资源分别核对。
- `OversoldFactor` 只按官方口径用于 Docker CPU 集群超卖；填写 `2`、`4`、`8` 之外的值会被拒绝。
- 模板校验只能核对结构与引用，不能证明集群存在、权限可用或创建成功。
