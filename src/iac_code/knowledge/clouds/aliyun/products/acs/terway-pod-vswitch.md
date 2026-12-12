# 为 Terway 集群规划 Pod 交换机

返回[容器计算服务 ACS 产品入口](knowledge://clouds/aliyun/products/acs/acs.md)。本页给出 `ALIYUN::ACS::Cluster` 选用 Terway 网络插件时的 Pod 交换机（vSwitch）规划决策，规则出自[官方 ALIYUN::ACS::Cluster 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-cluster)的 `PodVSwitchIds` 说明。

## 何时适用

为集群选择 Terway 网络插件时，Pod 的 IP 从专门的 Pod 交换机分配，`PodVSwitchIds` 从 schema 标注的可选属性变为条件必填。是否选用 Terway 直接决定要不要在创建集群前单独规划一批 Pod 交换机。未选用 Terway 时无此条件要求；网络插件的完整选择方式与取值以官方集群网络文档为准，不据摘录推断完整枚举。

## 官方条件规则

1. 条件必填：选择 Terway 网络插件时必须提供 `PodVSwitchIds`。
2. 交换机隔离：Pod 交换机不能与节点交换机（分配给节点的 vSwitch，对应 ROS 属性 `VSwitchIds`）相同。Pod 交换机用于节点内 Pod 的网络连接，与承担节点间或外部通信的节点交换机分离，实现网络隔离与分层管理。
3. 按可用区对应：分配给节点的每个交换机，都必须在同一可用区内至少指定一个 Pod 交换机。节点交换机覆盖多个可用区时须逐区配齐，不能只凑一个非空列表或集中在一个可用区。
4. 掩码建议：建议 Pod 交换机 CIDR 的子网掩码长度不超过 19（即 /19 或更短前缀、更大地址空间）。这是官方建议值而非硬性校验；掩码越短，网段内可分配给 Pod 的 IP 越多，应按预期 Pod 规模预留。

## 配套约束

- 使用 Terway 的集群需要企业级安全组。`IsEnterpriseSecurityGroup` 仅在未指定既有安全组时生效；当前 ROS 属性列表未提供既有安全组 ID 入参，不能靠填入既有安全组来满足该要求。
- 节点交换机的复用/自动创建（`VpcId`/`VSwitchIds` 成对提供）与服务网段冲突判断见产品入口的 Cluster 章节。

## 易错边界

- 把节点交换机 ID 直接复制进 `PodVSwitchIds`，违反隔离规则。
- 只关注列表非空、忽略可用区对应：某个节点交换机所在可用区没有 Pod 交换机即不满足条件。
- Pod 网段掩码过长导致 IP 容量不足；“掩码不超过 19”仅针对 Pod 交换机的规划建议，不要外推到 `ServiceCidr` 等其他网段，完整约束以官方资源文档为准。
