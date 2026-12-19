# 阿里云全球加速 GA 选型指南

全球加速 GA 依托阿里云 BGP 带宽和全球传输网络，实现就近接入和跨地域部署，降低时延、抖动和丢包。标准型支持 EIP、Anycast EIP、CNAME 接入和 TCP/UDP/HTTP/HTTPS；基础型用于三层点到点加速。详见[什么是全球加速](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)。

## 相关知识

- [IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)
- [运行时可用性查询](knowledge://clouds/aliyun/products/ga/availability.md)
- [加速地域配置与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)
- [基础型加速 IP 创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)
- [转发规则迁移与保护](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)
- [监听访问控制迁移与保护](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)
- [HTTPS 监听扩展证书配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)

## 核心选型与边界

- 生成前先选定 ROS 或 Terraform，按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)的顺序核对当前 Schema、资源链、必填属性、可更新性和输出，再查地域、线路、账号资格与已有资源。Schema 只来自会话暴露的元数据接口；未暴露或查询失败按该页区分处理并如实报告，不用文档检索或另一 IaC 字段补缺。
- Anycast、自定义路由、WAF、跨境线路、高防、大规格和特定 ISP 等受限能力，先确认地域、账号资格和产品约束，不默认启用。证书、已有资源 ID、源站地址由用户提供或取自真实 API 结果。

### 实例与付费模式

| 需求 | 选择与依赖 |
|------|------------|
| 通用 TCP/UDP/HTTP/HTTPS，默认 | 标准型按量付费 + 智能路由；ROS `InstanceChargeType:POSTPAY`、`BandwidthBillingType:CDT`，Terraform `payment_type:PayAsYouGo`、`bandwidth_billing_type:CDT`，无需基础带宽包 |
| 流量长期稳定、按固定带宽付费 | 标准型包年包月；ROS 用 `PREPAY`、`BandwidthPackage`，Terraform 用 `Subscription`、`BandwidthPackage`，并创建绑定基础带宽包 |
| 三层点到点、自定义协议、源站主动访问公网，单加速区域对应单终端节点组 | 基础型；ROS 使用 `ChargeType`，Terraform 使用 `payment_type`，不得生成 Terraform `charge_type` |

不得仅因成本静默把标准型降级为基础型；付费模式创建后不得静默切换，`Spec`、价格和可售带宽以当前 Schema 与售卖能力为准。

## 接入、路由与资源关系

### EIP、Anycast 与基础型加速 IP

- `ALIYUN::GA::IpSets` 为已有标准型 GA 实例创建 EIP 加速地域，按客户端地域选择入口并分配带宽；依赖 `AcceleratorId`。数量、带宽、线路资格和不可更新字段见[加速地域专题](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)，属性与示例见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-ipsets)。
- Anycast 适合海外多地域统一入口 IP，不配置独立加速地域；Schema 未返回 Anycast 属性时说明限制并改用受支持方案，不编造 `ip_set_config`、`access_mode` 等字段。
- **基础型新增加速 IP**：确定基础型 GA、实例与加速地域均存在且只新增加速 IP 时，选 `ALIYUN::GA::BasicAccelerateIp`；它只创建加速 IP，不是只读查询，也不创建实例或加速地域，不用标准型 `IpSets` 代替。两类 ID、不可更新、`AccelerateIpId` 返回、换绑与误用见[基础型加速 IP 专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)，属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicaccelerateip)。

### 智能路由与 `ALIYUN::GA::Listener`

`ALIYUN::GA::Listener` 为 GA 实例配置监听协议、端口和路由方式，终端节点组与访问控制依赖监听。智能路由按时延、健康状态和权重转发；协议须匹配业务，HTTPS 引用真实证书和当前 Schema 支持的 TLS 策略。Terraform 用 `alicloud_ga_listener` 查询，不猜 `Type`、`ListenerType`、`listener_type`。

### 监听访问控制与 `ALIYUN::GA::AclsListenerAssociation`

`ALIYUN::GA::AclsListenerAssociation` 把访问控制策略组关联到监听；监听、策略组和 IP 条目由同栈资源或现有配置提供，本资源不创建、不填充，也不是只读查询。先查真实依赖与现有关联，再查当前 Schema，区分新建与迁移。`AclType`、`AclIds`、`ListenerId` 均必填且不可更新，`AclIds` 最多两项；空策略组时白名单和黑名单都会转发全部请求。迁移与变更路径见[监听访问控制专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)，属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-aclslistenerassociation)。

### HTTPS 监听扩展证书与 `ALIYUN::GA::CertificatesListenerAssociation`

`ALIYUN::GA::CertificatesListenerAssociation` 只为已有实例下的 HTTPS 监听绑定或调整 SNI 扩展证书，只做关联，不上传证书、不建实例或监听，也非只读查询。`AcceleratorId`、`ListenerId`、`Certificates` 均必填；实例与监听 ID 不可更新，证书列表及其项可更新。列表上限、输入绑定与故障排查见[HTTPS 监听扩展证书配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)。

### 自定义路由

- 仅用于分房游戏、音视频等“监听端口 → 指定后端地址和端口”的确定性映射。
- 同一 GA 实例不能混用智能路由和自定义路由；监听路由类型创建后不能变更，切换时重建监听及关联。
- 终端节点用 VSwitch ID（`vsw-...`），不能填 CIDR；后端 IP、协议、端口和放行策略由目的端口与流量策略资源表达。自定义路由不用智能路由健康检查，不能用智能路由终端节点组代替。

### `ALIYUN::GA::EndpointGroup` 与 `ALIYUN::GA::EndpointGroups`

二者为智能路由配置终端节点组，依赖 GA 实例和监听，地域应与源站一致；同一监听需多组时用 `ALIYUN::GA::EndpointGroups`，单组用 `ALIYUN::GA::EndpointGroup`，基础型和自定义路由按各自资源链选型。`EndpointGroups` 的 `AcceleratorId`、`ListenerId` 必填，`EndpointGroupConfigurations` 为 1–10 项且每项必填 `EndpointGroupRegion`，`EndpointConfigurations` 项填 `Type`、`Endpoint` 与 0–255 整数 `Weight`；端点类型以当前 Schema、可用性查询为准，用 `Fn::GetAtt` 取 `EndpointGroupIds`。见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-endpointgroups)。

### `ALIYUN::GA::ForwardingRules` 与策略迁移

`ALIYUN::GA::ForwardingRules` 在 GA 实例、监听下创建转发规则，不自动接管既有规则；`AcceleratorId`、`ListenerId`、`ForwardingRules` 均必填且不可更新。迁移前核对真实实例、监听和 `ForwardGroup` 目标组 ID。迁移与回退见[专题](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)，属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-forwardingrules)。

### `ALIYUN::GA::Domain` 与 CNAME 接入

`ALIYUN::GA::Domain` 配置加速域名与 GA 实例的关联，`Domain` 和 `AcceleratorIds` 必填，后者为 1–50 个实例 ID。已有域名先查现有关联，再核验 GA 配置与权威 DNS；DNS 指向 CNAME 不等于关联正确。字段与返回见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)，现有关联查询见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

## 场景、安全与高可用

接入场景、真实客户端 IP、合规与健康检查见[场景接入与安全高可用](knowledge://clouds/aliyun/products/ga/scenario-security-operations.md)。
