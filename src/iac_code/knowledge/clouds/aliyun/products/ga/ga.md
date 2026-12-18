# 阿里云全球加速 GA 选型指南

全球加速 GA 依托阿里云 BGP 带宽和全球传输网络，让用户就近接入并跨地域访问后端服务，用于降低时延、抖动和丢包。标准型支持 EIP、Anycast EIP、CNAME 接入及 TCP、UDP、HTTP、HTTPS；基础型用于三层点到点加速。详见[什么是全球加速](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)。

## 相关知识

- [IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)
- [运行时可用性查询](knowledge://clouds/aliyun/products/ga/availability.md)
- [加速地域配置与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)
- [基础型加速 IP 创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)
- [转发规则迁移与保护](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)

## 核心选型与边界

- 生成前查询所选 IaC 的当前 Schema，核对完整资源链、必填属性、嵌套类型、可更新性和输出；再查地域、线路、账号资格与已有资源，不能用另一 IaC 的字段补缺。
- Anycast、自定义路由、WAF、跨境线路、高防、大规格和特定 ISP 等受限能力，先确认当前地域、账号资格和产品约束，不得默认启用。证书、已有资源 ID 和源站地址由用户提供或取自真实 API 结果。
- Schema 缺失或查询失败时如实报告，不编造字段，不把临时故障当作资源不受支持。

### 实例与付费模式

| 需求 | 选择与依赖 |
|------|------------|
| 通用 TCP/UDP/HTTP/HTTPS，默认 | 标准型按量付费 + 智能路由；ROS `InstanceChargeType: POSTPAY`、`BandwidthBillingType: CDT`，Terraform `payment_type = "PayAsYouGo"`、`bandwidth_billing_type = "CDT"`，无需基础带宽包 |
| 流量长期稳定、按固定带宽付费 | 标准型包年包月；ROS 用 `PREPAY`、`BandwidthPackage`，Terraform 用 `Subscription`、`BandwidthPackage`，并创建、绑定基础带宽包 |
| 三层点到点、自定义协议、源站主动访问公网，且一个加速区域对应一个终端节点组 | 基础型；ROS 使用 `ChargeType`，Terraform 使用 `payment_type`，不得生成 Terraform `charge_type` |

不得仅因成本把标准型静默降级为基础型；付费模式创建后不得静默切换，`Spec`、价格和可售带宽以当前 Schema 与售卖能力为准。

## 接入、路由与资源关系

### EIP、Anycast 与基础型加速 IP

- `ALIYUN::GA::IpSets` 为已有标准型 GA 实例创建 EIP 加速地域，按客户端地域选择入口并分配带宽；依赖 `AcceleratorId`。数量、带宽、线路资格和不可更新字段见[加速地域专题](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)，属性与示例见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-ipsets)。
- Anycast 自动就近接入适合海外多地域统一入口 IP，不配置独立加速地域；Schema 未返回 Anycast 属性时说明限制并改用受支持方案，不得编造 `ip_set_config`、`access_mode` 等字段。
- **基础型新增加速 IP**：已确定基础型 GA，实例与所属加速地域均已存在，且只新增加速 IP 时，选 `ALIYUN::GA::BasicAccelerateIp`；它创建加速 IP，不是只读查询，也不创建实例或加速地域，不用标准型 `IpSets` 代替。
  - `AcceleratorId` 与 `IpSetId` 分别绑定基础型实例 ID 和同一实例的加速地域实例 ID；两类 ID 的来源核对、必填与不可更新、`AccelerateIpId` 返回、换绑与误用见[基础型加速 IP 专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)，属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicaccelerateip)。

### 智能路由与 `ALIYUN::GA::Listener`

- `ALIYUN::GA::Listener` 为 GA 实例配置监听协议、端口和路由方式，终端节点组依赖其监听。智能路由根据时延、健康状态和权重转发，适用于多数标准协议场景；协议须匹配业务，HTTPS 引用真实证书和当前 Schema 支持的 TLS 策略。Terraform 从 `alicloud_ga_listener` 查询，不猜测 `Type`、`ListenerType` 或 `listener_type`。
- ROS 智能路由终端节点组以 `ALIYUN::GA::EndpointGroup` / `EndpointGroups` 为查询锚点；Terraform 以 `alicloud_ga_endpoint_group` 为查询锚点。根据 Schema 返回的终端节点类型和必填字段选择资源，不固化当前类型清单。

### 自定义路由

- 仅用于分房游戏、音视频等“监听端口 → 指定后端地址和端口”的确定性映射场景。
- 同一 GA 实例不能混用智能路由和自定义路由；监听路由类型创建后不能变更，切换时重建监听及关联资源。
- 终端节点使用 VSwitch ID（`vsw-...`），不能把 CIDR 填入该属性；后端 IP、协议、端口和放行策略由目的端口与流量策略资源表达。自定义路由不使用智能路由健康检查；生成前查询完整资源链，链路不完整时报告限制，不能用普通智能路由终端节点组代替。

### `ALIYUN::GA::EndpointGroup` 与 `ALIYUN::GA::EndpointGroups`

二者配置智能路由终端节点组，依赖 GA 实例和监听，终端节点组地域应与源站一致。同一监听需要多组时可用 `ALIYUN::GA::EndpointGroups`；单组查询 `ALIYUN::GA::EndpointGroup`，基础型和自定义路由按各自资源链选型。`EndpointGroups` 的 `AcceleratorId`、`ListenerId` 必填；`EndpointGroupConfigurations` 为 1–10 项且每项必填 `EndpointGroupRegion`，其 `EndpointConfigurations` 项填写 `Type`、`Endpoint` 与整数 `Weight`（0–255）。端点类型以当前 Schema 和可用性查询为准，用 `Fn::GetAtt` 取 `EndpointGroupIds`。详见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-endpointgroups)。

### `ALIYUN::GA::ForwardingRules` 与策略迁移

`ALIYUN::GA::ForwardingRules` 用于在 GA 实例和监听下创建转发规则，不自动接管既有规则。`AcceleratorId`、`ListenerId`、`ForwardingRules` 均必填且不可更新；条件、动作或优先级变更须评估替换影响。迁移前核对真实实例、监听和 `ForwardGroup` 目标组 ID，不静默改动既有监听、终端节点组、域名或加速地域。编排、迁移与回退见[专题](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)，属性与示例见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-forwardingrules)。

### `ALIYUN::GA::Domain` 与 CNAME 接入

`ALIYUN::GA::Domain` 用于配置加速域名与 GA 实例的关联，`Domain` 和 `AcceleratorIds` 必填，后者为 1–50 个实例 ID。已有域名先查询现有关联，再核验 GA 配置和权威 DNS 记录；DNS 解析指向 CNAME 不等于实例关联已正确。字段与返回以[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)为准，现有关联查询见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

## 场景、安全与高可用

- DSW、模型或镜像下载、Model Studio API 等使用真实公网域名，固定调用方仅放行其 NAT/出口 IP；Web 接入 WAF 前确认地域、付费模式和资格。SSL-VPN 的协议、端口须与 VPN 一致，GA 不替代 VPN 加密。
- HTTP/HTTPS 通过 `X-Forwarded-For` 获取真实客户端 IP，后端正确解析代理链。TCP 仅在后端支持时启用 Proxy Protocol 或 Schema 返回的源 IP 保留能力；IPv6 客户端访问 IPv4 源站时，UDP 不保证保留 IPv6 源 IP。
- 监听只开放业务端口，固定客户端使用 ACL 白名单，HTTPS 证书作为外部输入。涉及中国内地 Web 服务时检查 ICP 备案，跨境线路按用户资质和当前可用性选择。
- 健康检查、终端节点权重和流量比例仅用于标准型智能路由；生产环境默认开启健康检查，HTTP(S) 用专用健康路径，TCP 用 TCP 探测。基础型和自定义路由不套用，应独立设计业务探测与容灾。
