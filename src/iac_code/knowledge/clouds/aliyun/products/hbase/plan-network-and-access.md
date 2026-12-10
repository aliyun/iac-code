# 规划 HBase 网络与访问控制

适用于 `ALIYUN::HBase::Cluster` 与 `ALIYUN::HBase::MultiZoneCluster` 的网络依赖、复用已有网络与同栈创建选择、白名单和连接输出判断。

## 资源依赖

- `ALIYUN::HBase::Cluster` 使用必填 `ZoneId`，可选 `VpcId` 与 `VSwitchId`。官方描述称 `VpcId` 与 `VSwitchId` 均留空时使用经典网络；使用 VPC 时，核对交换机位于 `ZoneId` 对应可用区，并与 `VpcId` 归属一致。
- `ALIYUN::HBase::MultiZoneCluster` 必须提供三组 `Primary`、`Standby`、`Arbiter` 的可用区与交换机，并设置 `MultiZoneCombination`。每组交换机必须位于对应可用区；`VpcId` 可选，但不能用它替代三个交换机字段。
- 交换机与可用区不匹配、VPC 归属不一致，或多可用区组合不在当前地域支持范围内时，模板语法可能正确但创建失败。

## 复用已有资源还是同栈创建

- **复用已有 VPC/交换机**：适合已有网络边界、多产品共享网络或网络由其他流程管理。调用方提供 ID，模板只引用；删除本次栈不会清理共享网络。
- **同栈创建 VPC/交换机**：适合独立环境或希望网络与集群一起回收。需要声明对应 ROS 网络资源并引用其结果；具体资源类型与属性以 ROS 官方资源目录为准。
- 两种方式都必须先确认交换机可用区；多可用区场景还需确认三组交换机分别匹配对应角色，并与 `MultiZoneCombination` 一致。
- `VpcId` 留空不会自动创建 VPC；单可用区资源的经典网络条件不能推广到多可用区资源。

## 访问控制与连接输出

- `SecurityIPList` 可选，多个 IP 使用英文逗号分隔。官方摘录对以 `127.` 开头的特殊地址行为描述不完整；设置特殊地址或网段前查目标资源 schema，不要把示例地址当作通用安全配置。
- 白名单只约束来源地址，不替代 VPC 隔离、账号权限或其他网络控制策略；需要更强边界时组合使用。
- 两类资源可用输出属性相同：`ClusterId`、`ServiceConnAddrs`、`SlbConnAddrs`、`ThriftConn`、`UiProxyConnAddrInfo`、`ZkConnAddrs`。`ClusterId` 是集群 ID；连接地址类输出为复合结构，内部字段未在离线摘要中完整给出，引用子字段前查 [Cluster schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster) 或 [MultiZoneCluster schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)。

## 容易踩的坑

- 把 `Cluster` 的 `VSwitchId` 写入 `MultiZoneCluster`，或把三组 `*VSwitchId` 中的一个当作通用交换机。
- 只检查三个交换机是否同地域，忽略每组交换机必须位于对应角色可用区，且整体组合满足 `MultiZoneCombination`。
- 未核对官方语义就把特殊地址或开放网段写入白名单。
- 未核对复合输出的子字段路径就直接引用。
- 若网络由其他栈管理，删除 HBase 栈前确认不会误删共享网络；若同栈创建，确认业务没有共享依赖后再回收。

## 官方依据

- [`ALIYUN::HBase::Cluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)
- [`ALIYUN::HBase::MultiZoneCluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)
