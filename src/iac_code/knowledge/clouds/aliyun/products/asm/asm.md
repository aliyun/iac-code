# 阿里云服务网格 ASM（ROS 资源参考）

本页地址：`knowledge://clouds/aliyun/products/asm/asm.md`。适用于在原生 ROS JSON 模板中生成、修改与离线校验阿里云服务网格 ASM 的核心资源 `ALIYUN::ASM::ServiceMesh`。字段、类型、枚举与范围依据离线官方资源定义（ROS 资源目录与 `GetResourceType` 属性摘要）整理，来源见文末。本页只覆盖模板生成与语法、资源定义校验，不宣称云端实际创建、库存、权限、部署或运行时健康已验证。

## 导航

- 查询顺序与临时失败处理：字段级问题的官方 schema 查询时机与临时故障回退。
- 资源关系与依赖：必填属性 `VpcId`、`VSwitches` 与 VPC/vSwitch 依赖。
- 常用可选属性：规格版本、计费与负载均衡、日志、可观测与审计、流量治理、功能开关、自定义 CA、嵌套配置对象。
- 易错差异：易混淆开关与服务开通类前置。
- 返回值与引用规则：`ServiceMeshId` 输出与 `Ref` / `Fn::GetAtt` 的合法目标。
- 命名与生成纪律：逻辑 ID 逐字保留、最小补充与显式落实用户指定取值。
- 最短局部示例（占位符）：基本创建与条件创建的最小结构。
- 必要校验（离线验收）：语法与资源定义校验清单。
- 官方来源：出处与截断说明。

## 查询顺序与临时失败处理

1. 先查本页与随附离线官方知识，确认资源关系、必填属性与引用规则。
2. 字段级问题（完整枚举、嵌套子字段、未覆盖属性）查询 ROS `GetResourceType` 的 `ALIYUN::ASM::ServiceMesh` 官方 schema，官方文档搜索作辅助。
3. 离线摘要中部分描述被截断；完整取值与描述以官方 schema 为准，无法确认时明确说明，不得臆造字段或取值。
4. 遇到元数据服务不可用、DNS 解析失败等临时错误：短暂等待后对同一调用重试一次；仍失败则按临时故障报告并回退到已核实的离线知识，在交付中说明未确认项，不得把接口当作不支持。

## 资源关系与依赖

- `ALIYUN::ASM::ServiceMesh` 创建服务网格实例，网络依赖为已有 VPC 与 vSwitch，必填属性：
  - `Properties.VpcId`（string，必填）：实例所属专有网络 VPC 的 ID。
  - `Properties.VSwitches`（list，必填）：vSwitch ID 列表，列表项为字符串，形如 `["vsw-****"]`；按 JSON 数组传值，不要用单 ID 字符串替代；所传 vSwitch 须属于 `VpcId` 对应的 VPC。
- 依赖 ID 由调用方参数提供，或在同一模板中声明对应 VPC/vSwitch 资源并通过 `Ref` 引用（依赖资源的类型与属性以官方 ROS 资源目录为准，本页不展开）；引用已声明资源即建立依赖，引用目标必须可在模板内解析。
- 列表属性经参数传入时，参数类型须能承载列表结构（如 `Json` 类型参数整体 `Ref`）；`NoEcho` 等参数属性按用户要求设置，不默认添加。
- `GuestCluster`（string，可选）：创建实例时可同时添加集群；不指定则不添加集群，添加数据面集群不是创建实例的前置条件。

## 常用可选属性

以下属性均位于 `ALIYUN::ASM::ServiceMesh` 的 `Properties` 下，按能力分组，启用条件与取值约束见各表，补充范围遵循「命名与生成纪律」。未列出的可选属性与截断描述按查询顺序核对官方 schema。

### 规格与版本

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `Name` | string | 实例名称 |
| `ClusterSpec` | string | 实例规格；AllowedValues：`standard`、`enterprise`、`ultimate` |
| `Edition` | string | 实例版本；摘要未给出取值，使用前查官方 schema |
| `IstioVersion` | string | 实例的 Istio 版本；可用版本以官方定义为准 |

### 计费与负载均衡

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `ChargeType` | string | 绑定 CLB 的付费类型：`PayOnDemand` 按量付费、`PrePay` 包年包月；AllowedValues：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`；按原文取值，不得写入枚举之外的值 |
| `Period` | number | 包年包月时长（月），范围 1–36；仅 `ChargeType` 为 `PrePay` 时有效 |
| `AutoRenew` | boolean | 包年包月 CLB 是否自动续费 |
| `AutoRenewPeriod` | integer | 自动续费周期；AllowedValues：1、2、3、6；仅 `ChargeType` 为 `PrePay` 时有效 |
| `ApiServerLoadBalancerSpec` | string | APIServer 绑定 CLB 规格；AllowedValues：`slb.s1.small`、`slb.s2.small`、`slb.s2.medium`、`slb.s3.small`、`slb.s3.medium`、`slb.s3.large` |
| `ApiServerPublicEip` | boolean | 是否将 APIServer 暴露到公网；默认 `false` |
| `PilotLoadBalancerSpec` | string | 控制面 Istio Pilot 绑定 SLB 规格；摘要可见 `slb.s1.small`、`slb.s2.small`，完整枚举须查官方 schema |
| `PilotPublicEip` | boolean | 是否将 Istio Pilot 暴露到公网；默认 `false` |

### 访问日志与控制面日志

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `AccessLogEnabled` | boolean | 是否启用访问日志；默认 `false` |
| `AccessLogFile` | string | `""` 关闭访问日志；`/dev/stdout` 启用访问日志 |
| `AccessLogFormat` | string | 自定义访问日志格式，须为 JSON 字符串；仅在启用访问日志时可用 |
| `AccessLogProject` | string | 访问日志的日志服务 SLS Project |
| `AccessLogServiceEnabled` | boolean | 是否启用 Envoy gRPC 日志服务（ALS） |
| `AccessLogServiceHost` | string | ALS 服务地址 |
| `AccessLogServicePort` | integer | ALS 端口；范围 0–65535 |
| `ControlPlaneLogEnabled` | boolean | 是否启用控制面日志采集 |
| `ControlPlaneLogProject` | string | 控制面日志的 SLS Project |

### 可观测与审计

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `Telemetry` | boolean | 是否启用 Prometheus 监控；推荐使用托管 Prometheus |
| `CustomizedPrometheus` | boolean | 是否使用自建 Prometheus；配合 `PrometheusUrl`（string） |
| `Tracing` | boolean | 是否启用链路追踪；须先开通阿里云链路追踪服务 |
| `TraceSampling` | number | 链路追踪采样百分比 |
| `CustomizedZipkin` | boolean | 是否使用自建 Zipkin |
| `KialiEnabled` | boolean | 网格拓扑；须先启用 Prometheus 监控 |
| `EnableAudit` | boolean | 网格审计；须先开通阿里云日志服务 |
| `AuditProject` | string | 审计用 SLS Project；默认 `mesh-log-{meshId}` |

### 流量治理

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `IncludeIPRanges` | string | 允许访问代理的 IP 地址范围 |
| `ExcludeIPRanges` | string | 排除在流量管理之外的 IP 范围 |
| `ExcludeInboundPorts` | string | 排除在流量管理之外的入站端口 |
| `ExcludeOutboundPorts` | string | 排除在流量管理之外的出站端口 |
| `DNSProxyingEnabled` | boolean | DNS 代理；默认 `false` |
| `LocalityLoadBalancing` | boolean | 是否就近路由流量；默认 `false`；配置见 `LocalityLBConf`（string） |
| `OutboundTrafficPolicy` | string | 实例出站流量策略 |

### 扩展能力与功能开关

- `OpaEnabled`（boolean，默认 `false`）：启用 OPA，配合 `Properties.OPA` 配置对象。
- `MSEEnabled`（boolean，默认 `false`）：启用微服务引擎 MSE。
- `GatewayAPIEnabled`（boolean）：启用 Gateway API；`FilterGatewayClusterConfig`（boolean）：启用网关配置过滤。
- `ConfigSourceEnabled`（boolean）配合 `ConfigSourceNacosID`（string）：外部服务注册中心（Nacos）配置源。
- `CRAggregationEnabled`（boolean）：数据面集群经 Kubernetes API 访问 Istio 资源；要求 ASM 实例版本不低于 v1.9.7.93。
- `EnableCRHistory`（boolean）：Istio 资源历史版本管理。
- `MultiBufferEnabled`（boolean）：基于 MultiBuffer 的 TLS 性能优化；`MultiBufferPollDelay`（string）为启用状态同步周期，默认 `30s`。
- 其他 boolean 开关：`EnableAmbient`（ambient 模式）、`EnableACMG`、`EnableSDSServer`（SDS）、`DubboFilterEnabled`、`MysqlFilterEnabled`、`WebAssemblyFilterEnabled`；默认值与细节摘要不全，使用前核对官方定义。
- `PlaygroundScene`（string）：指定后创建 ASM playground 实例，属特殊场景，不能推广为常规创建方式；摘要可见值 `ewmaLb`，完整枚举须查官方 schema。

### 自定义 CA

- `UseExistingCA`（boolean）：是否使用已有 CA。
- `ExistingCaType`（string）：值 `1` 表示 Istiod 自签证书；其余取值摘要截断，使用前查官方 schema。
- `ExistingCaCert`、`ExistingCaKey`、`ExistingRootCaCert`、`ExistingRootCaKey`（均为 string）：已有 CA 证书与私钥。
- `CertChain`（string）：从 CaCert 到 RootCert 的证书链，至少包含两张证书。

### 嵌套配置对象

- `Properties.OPA`（map）：OPA 设置；`Properties.Proxy`（map）：Proxy 设置。
- 摘要未提供这两个配置对象的子字段；需要时查询官方 schema 获取完整属性路径。嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。

## 易错差异

- `AccessLogEnabled`（boolean）与 `AccessLogFile`（string）是不同开关，不得混用。
- `Telemetry` 是 Prometheus 监控开关；`CustomizedPrometheus` 仅选择自建系统（配合 `PrometheusUrl`），二者职责不同。
- 服务开通类前置（如 `EnableAudit` 所需日志服务、`Tracing` 所需链路追踪服务）不是模板属性，不能靠写字段替代。

## 返回值与引用规则

- 可用输出属性：`ServiceMeshId`（服务网格实例 ID），通过 `{"Fn::GetAtt": ["<资源逻辑ID>", "ServiceMeshId"]}` 获取；它是返回值，不是可写入 `Properties` 的属性。官方摘要仅列出该返回属性，需要其他属性时先查询官方 schema 确认。
- `Ref` 可以引用：已声明的资源、已声明的参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，形式为 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得混用或合并为同一组目标。
- 资源带 `Condition` 时，引用该资源的输出应带相同条件，避免条件为假时引用未创建的资源；条件在 `Conditions` 中用 `Fn::Equals` 等函数定义。

## 命名与生成纪律

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `ApiServerPublicEip`、`PilotPublicEip` 默认 `false`，无需主动写入）；可选能力可按用户要求启用并满足其前置条件。
- 用户以文字明确指定的资源模式、版本、规格或计费模式，须显式落实到对应 ROS 属性（如 `ClusterSpec`、`IstioVersion`、`ChargeType`）并写入，即使取值等于服务默认值。
- ServiceMesh 资源须显式声明 `Properties`，必填 `VpcId`、`VSwitches` 不可省略。
- 修改既有模板时只调整目标资源与用户授权部分，保留用户指定命名与未授权改动的内容；本资源的类型约束只适用于本资源，不据此删除既有非目标资源。
- 任务必需但未确认的字段应查询目标官方 schema，无法确认则说明。

## 最短局部示例（占位符）

以下逻辑 ID、参数名与输出名均为占位符，实际模板须逐字使用用户指定的名称；示例仅含必填属性，可选属性按用户要求补充。

```json
{
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::ASM::ServiceMesh",
      "Properties": {
        "VpcId": {"Ref": "<VpcId参数或资源逻辑ID>"},
        "VSwitches": {"Ref": "<VSwitches参数或资源逻辑ID>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "ServiceMeshId"]}
    }
  }
}
```

- `VpcId` 可经 String 参数 `Ref` 传入；`VSwitches` 为 list，可经 Json 参数（vSwitch ID 的 JSON 数组）整体 `Ref` 传入。
- 参数可按需声明 `AssociationProperty` 辅助控制台选择资源，属可选增强，具体取值以官方 ROS 文档为准。

需要按条件创建时，在 `Conditions` 中用 `Fn::Equals` 等函数定义条件，并给资源及其输出附加同一 `Condition`。最短局部结构如下（条件名、参数名与取值均为占位符，实际名称以用户指定为准）：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<选择参数名>"}, "<允许取值>"]}
  }
}
```

- 资源级 `"Condition": "<条件名>"` 与 `Type`、`Properties` 同级；输出级 `"Condition": "<条件名>"` 与 `Value` 同级。
- 选择参数可声明 `AllowedValues` 限定取值；`Fn::Equals` 的两个操作数分别为参数引用与对应字面取值。

## 必要校验（离线验收）

- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
- 属性名与类型同 `ALIYUN::ASM::ServiceMesh` 资源定义一致（`VpcId` 为 string、`VSwitches` 为 list、布尔字段为 boolean 等）；必填 `VpcId`、`VSwitches` 齐备；枚举、范围与条件必填规则满足。
- 依赖引用可在模板内解析：`Ref` 目标为已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源及其合法输出属性；`Outputs` 正确引用资源返回值（如 `ServiceMeshId`）。
- 条件资源所用条件已在 `Conditions` 中定义，相关输出带匹配条件。
- 验收以模板通过语法与资源定义校验为准，不断言云端实际创建结果。

## 官方来源

- 官方 ROS 资源文档（`ALIYUN::ASM::ServiceMesh` 属性与返回值，离线提供）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh#concept-2021059
- 本页依据随附离线官方知识（ROS 资源目录与 `GetResourceType` 属性摘要）整理；摘要中截断的描述与未覆盖字段以官方页面和实时 schema 为准。
