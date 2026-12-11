# 阿里云服务网格 ASM

阿里云服务网格（Service Mesh，简称 ASM）是全托管、兼容社区 Istio 的服务网格平台，把微服务间的流量路由与拆分、服务间认证安全和网格可观测性从业务代码中剥离，由托管控制面统一下发治理配置，用户负责数据面集群接入与应用部署（[什么是服务网格ASM？](https://help.aliyun.com/zh/asm/product-overview/what-is-asm)、[产品文档](https://help.aliyun.com/zh/asm/)）。

在原生 ROS 模板中，网格实例由 `ALIYUN::ASM::ServiceMesh` 声明；创建成功后经 `Fn::GetAtt` 返回 `ServiceMeshId`，作为后续添加数据面集群、下发治理配置和跨资源引用的实例标识（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh#concept-2021059)）。

## 核心选型

- 规格与版本：`ClusterSpec` 在 `standard`（标准版）、`enterprise`（企业版）、`ultimate`（旗舰版）中选择，决定能力档位；`Edition` 与 `IstioVersion` 的可用取值以官方资源定义为准。规格、控制面 CLB 计费与公网暴露的取舍见[实例规格、版本与计费选择](knowledge://clouds/aliyun/products/asm/instance-spec-and-billing.md)。
- 网络与创建方式：实例必须部署在 VPC 内。复用已有 VPC/vSwitch 还是同栈新建、创建时是否接入数据面集群（`GuestCluster`）、外部注册中心对接与按环境条件创建的判断见[网络规划与实例创建](knowledge://clouds/aliyun/products/asm/network-and-cluster-access.md)。
- 可观测与审计：访问日志、控制面日志、Prometheus 监控、网格拓扑、链路追踪与网格审计均为可选能力，按需开启并先满足云服务开通前置，见[日志、监控、追踪与审计的启用](knowledge://clouds/aliyun/products/asm/observability-and-audit.md)。
- 流量治理与扩展：Sidecar 拦截范围、就近路由、TLS 性能优化、OPA/Gateway API/MSE 等扩展开关与自定义 CA，见[流量治理与安全扩展配置](knowledge://clouds/aliyun/products/asm/traffic-and-security.md)。
- 可选能力只在需求明确时启用并满足其前置条件，不主动补齐可选默认值；用户以文字明确指定的模式、版本、规格或计费取值，须显式写入对应属性，即使等于服务默认值。

## 关键约束与资源依赖

- 无条件必填属性为 `VpcId`（string）与 `VSwitches`（list），其他部署模式的条件必选项依据官方资源定义核对。`VSwitches` 传 vSwitch ID 的 JSON 数组（如 `["vsw-****"]`），不能用单个 ID 字符串替代，且各 vSwitch 必须属于 `VpcId` 指定的 VPC；经参数传入时用能承载数组的参数类型（如 `Json`）整体 `Ref`。
- 最短局部片段（名称为占位符，实际以任务指定为准）：

```json
"Properties": {
  "VpcId": {"Ref": "<VpcId参数或资源>"},
  "VSwitches": {"Ref": "<VSwitches的Json参数>"}
}
```

- `ServiceMeshId` 是输出属性，用 `{"Fn::GetAtt": ["<网格资源逻辑ID>", "ServiceMeshId"]}` 读取，不能写入 `Properties`；官方摘要仅列出该输出，需要其他返回值先核对官方 schema。
- 按条件创建的实例，引用它的输出必须带相同 `Condition`，否则条件为假时会引用未创建的资源；`Period`、`AutoRenewPeriod` 等包年包月属性仅在绑定 CLB 的 `ChargeType` 为 `PrePay` 时生效。
- 网格审计要求已开通日志服务、链路追踪要求已开通链路追踪服务、网格拓扑要求先启用 Prometheus 监控；这些前置是云端开通/配置动作，写模板字段不能替代。

## 易错边界

- 本页与专题只收录影响设计、配置或排查结论的属性；完整枚举、嵌套子字段（如 `OPA`、`Proxy`）与未覆盖字段先查 ROS `GetResourceType` 的 `ALIYUN::ASM::ServiceMesh` [官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh#concept-2021059)，不得凭字段名或 API/SDK 参数推断 ROS 层级与取值，无法确认时明确说明，不得臆造。
- schema 查询遇元数据服务不可用、DNS 解析失败等临时错误时，短暂等待后对同一调用重试一次；仍失败则回退到已核实的离线知识并说明未确认项，不得把临时故障当作字段不支持。
