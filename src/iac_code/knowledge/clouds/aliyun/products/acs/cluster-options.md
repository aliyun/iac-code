# 集群扩展配置与治理开关

返回[容器计算服务 ACS 产品入口](knowledge://clouds/aliyun/products/acs/acs.md)。本页整理 `ALIYUN::ACS::Cluster` 在核心选型之外的治理开关、负载均衡规格与嵌套结构约束；属性全集与完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-cluster)。

## 治理与运维开关

- `DeletionProtection`：默认 `false`，允许更新；开启后无法通过 ACK 控制台或调用 API 删除集群，需要频繁重建的环境慎开。
- `LoggingType`：默认不使用日志服务；设为 `SLS` 时联动 `SlsProjectName`，后者为空则自动创建新 Project，复用已有 Project 则显式填名。
- `ServiceDiscoveryTypes`：集群内服务发现，长度 1–2，可配置 `CoreDNS` 或 `PrivateZone`（后者要求先开通 PrivateZone），默认关闭。

## 负载均衡与其余可选属性

- `LoadBalancerSpec`：API Server 负载均衡实例规格，官方文档取值 `slb.s1.small`、`slb.s2.small`、`slb.s2.medium`、`slb.s3.small`、`slb.s3.medium`、`slb.s3.large`。
- `Addons`（集群组件）、`KubernetesVersion`、`IpStack`、`MaintenanceWindow`、`Tags`、`TimeZone`、`ResourceGroupId`、`DeleteOptions`、`PodPostpaidSpec`（询价用后付费 Pod 规格）按需启用，取值与结构以官方资源文档为准。

## 嵌套结构约束

- `Addons[i]` 为对象：`Name` 必填，`Config`、`Version`（字符串）与 `Disabled`（布尔值）按需填写。
- `Tags[i]`：`Key` 必填，`Value` 可选。
- `MaintenanceWindow`、`PodPostpaidSpec` 为对象；`DeleteOptions` 为对象列表，仅在删除资源时生效。
- 写入未列出的嵌套字段前，先查官方 schema 确认字段所属对象与取值。

Terway 场景的 Pod 交换机规划见[为 Terway 集群规划 Pod 交换机](knowledge://clouds/aliyun/products/acs/terway-pod-vswitch.md)。
