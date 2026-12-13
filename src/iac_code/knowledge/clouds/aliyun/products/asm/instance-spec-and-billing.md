# 实例规格、版本与计费选择

本页说明创建 `ALIYUN::ASM::ServiceMesh` 时影响档位、版本与控制面负载均衡成本的决策，属性依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh#concept-2021059)。

## 规格与版本怎么定

- `ClusterSpec` 决定实例档位：`standard` 标准版、`enterprise` 企业版、`ultimate` 旗舰版，只能取这三个值；档位对应的产品能力划分见[什么是服务网格ASM？](https://help.aliyun.com/zh/asm/product-overview/what-is-asm)。
- `Edition` 表示实例版本，`IstioVersion` 指定网格的 Istio 版本；可用取值须在选择前核对官方 schema，不要凭印象填版本号。
- 部分能力有版本门槛（如数据面集群 Kubernetes API 聚合要求实例版本不低于 v1.9.7.93，见[网络规划与实例创建](knowledge://clouds/aliyun/products/asm/network-and-cluster-access.md)），选版本时一并核对。
- `PlaygroundScene` 指定后会创建 ASM playground 体验实例（文档可见值 `ewmaLb`，完整取值查官方 schema），属特殊场景开关，不要当作常规生产创建方式使用。

## 控制面 CLB 计费怎么配

以下计费属性作用于控制面绑定的 CLB 负载均衡实例，规划的是 CLB 的成本：

- `ChargeType`：`PayOnDemand` 按量付费、`PrePay` 包年包月。schema 还接受 `PostPaid`、`PrePaid` 等大量等价别名，按官方枚举原文取值即可，不要写入枚举之外的值。
- `Period`：包年包月时长（月），范围 1–36，仅在 `ChargeType` 为 `PrePay` 时有效。
- `AutoRenew`：包年包月 CLB 是否自动续费；`AutoRenewPeriod` 为续费周期，只能取 1、2、3、6，同样仅 `PrePay` 时有效。
- 按量付费时不要携带 `Period`/`AutoRenewPeriod` 之类仅包年包月生效的属性，避免无效配置掩盖真实意图；排查计费问题先核对 `ChargeType`。

## 控制面规格与公网暴露

- `ApiServerLoadBalancerSpec`：APIServer 绑定 CLB 的规格，允许 `slb.s1.small`、`slb.s2.small`、`slb.s2.medium`、`slb.s3.small`、`slb.s3.medium`、`slb.s3.large`，按控制面访问规模选择。
- `PilotLoadBalancerSpec`：Istio Pilot 绑定 SLB 的规格；此处仅核实 `slb.s1.small`、`slb.s2.small`，完整枚举以官方 schema 为准。
- `ApiServerPublicEip`、`PilotPublicEip`：是否把 APIServer / Istio Pilot 暴露到公网，默认均为 `false`。开启公网暴露会扩大控制面访问面，仅在确有公网运维接入需求时显式开启；保持默认私网时无须主动写入 `false`。
