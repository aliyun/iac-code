# 阿里云全球加速 GA 选型指南

全球加速 GA 依托阿里云 BGP 带宽与全球传输网络就近接入、跨地域部署，降低时延、抖动和丢包。标准型支持 EIP、Anycast EIP、CNAME 接入和 TCP/UDP/HTTP/HTTPS；基础型用于三层点到点加速。详见[什么是全球加速](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)。

## 配置与排查

- [IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)
- [实例、付费模式与路由选择](knowledge://clouds/aliyun/products/ga/instance-routing.md)
- [终端节点组与源站参数](knowledge://clouds/aliyun/products/ga/endpoint-operations.md)
- [CNAME 加速域名与 DNS](knowledge://clouds/aliyun/products/ga/domain-access.md)
- [运行时可用性查询](knowledge://clouds/aliyun/products/ga/availability.md)
- [加速地域配置与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)
- [基础型加速 IP 创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)
- [转发规则迁移与保护](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)
- [监听访问控制迁移与保护](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)
- [HTTPS 监听扩展证书配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)
- [终端节点组日志库关联条件与变更](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md)

## 生成前校验

地域覆盖、账号资格和资源字段可能变化，**每次生成前必须查询当前 Schema 和可用性 API**。按交付要求选择对应的资源定义查询方式。

- ROS 使用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})`，例如 `ALIYUN::GA::Listener`。
- Terraform 使用 `aliyun_api(product="IaCService", version="2021-08-06", action="GetResourceType", params={"resourceType": "<类型>"})`，例如 `alicloud_ga_listener`。通过 `params.resourceType` 传入类型名，由 API 元数据确定请求方式和路径编码。

按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)核对完整资源链、必填属性、可更新性、输出与参数绑定，再查地域、线路、资格与已有资源。无法实时核验时，标明未确认项，官方文档只作静态参考。

- Anycast、自定义路由、WAF、跨境线路、高防、大规格、特定 ISP 等受限能力先确认地域、账号资格与产品约束，不默认启用；证书、已有资源 ID、源站地址由用户提供或取自真实 API 结果。

### 实例与付费模式

| 需求 | 选择 |
|------|------|
| 通用 TCP/UDP/HTTP/HTTPS（默认） | 标准型按量付费 + 智能路由，无需基础带宽包 |
| 流量长期稳定、按固定带宽付费 | 标准型包年包月，创建并绑定基础带宽包 |
| 三层点到点、自定义协议、源站主动访问公网，单加速区域对应单终端节点组 | 基础型 |

付费字段映射见[实例、付费模式与路由选择](knowledge://clouds/aliyun/products/ga/instance-routing.md)。基础型 Terraform 用 `payment_type`，不得生成 `charge_type`。不得仅因成本静默降级为基础型；付费模式创建后不得静默切换。

## 接入、路由与资源关系

### EIP、Anycast 与基础型加速 IP

- `ALIYUN::GA::IpSets` 为已有标准型实例创建 EIP 加速地域，按客户端地域选入口、配带宽，依赖 `AcceleratorId`；数量、带宽、线路资格与不可更新字段见[加速地域专题](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)，属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-ipsets)。
- Anycast 适合海外多地域统一入口 IP，不配置独立加速地域；Schema 未返回 Anycast 属性时说明限制并请用户确认替代方案，不编造 `ip_set_config`、`access_mode` 等字段。
- **基础型新增加速 IP**：基础型实例与加速地域已存在且只新增加速 IP 时选 `ALIYUN::GA::BasicAccelerateIp`；只创建加速 IP，非只读查询，不创建实例或加速地域，不用标准型 `IpSets` 代替。两类 ID、不可更新、`AccelerateIpId` 返回与换绑见[基础型加速 IP 专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)，属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicaccelerateip)。

### 智能路由与 `ALIYUN::GA::Listener`

`ALIYUN::GA::Listener` 为 GA 实例配置监听协议、端口和路由方式，终端节点组与访问控制依赖监听。智能路由按时延、健康和权重转发；协议须匹配业务，HTTPS 引用真实证书和当前 Schema 支持的 TLS 策略。Terraform 用 `alicloud_ga_listener` 查询，不得根据经验猜测 `Type`、`ListenerType` 或 `listener_type`。

### 监听访问控制与 `ALIYUN::GA::AclsListenerAssociation`

`ALIYUN::GA::AclsListenerAssociation` 把访问控制策略组关联到监听，只关联，不创建或填充策略组与 IP 条目，非只读查询。`AclType`、`AclIds`、`ListenerId` 均必填且不可更新，`AclIds` 最多两项。空组风险与迁移变更见[监听访问控制专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)，属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-aclslistenerassociation)。

### HTTPS 监听扩展证书与 `ALIYUN::GA::CertificatesListenerAssociation`

`ALIYUN::GA::CertificatesListenerAssociation` 为已有实例的 HTTPS 监听绑定或调整 SNI 扩展证书，只做关联，不上传证书、不建实例或监听，非只读查询。`AcceleratorId`、`ListenerId`、`Certificates` 均必填；实例与监听 ID 不可更新，证书列表及其项可更新。上限、输入绑定与排查见[HTTPS 监听扩展证书专题](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)。

### 自定义路由

- 仅用于分房游戏、音视频等“监听端口 → 指定后端地址和端口”的确定性映射。
- 同一 GA 实例不能混用智能路由和自定义路由；监听路由类型创建后不能变更，切换时重建监听及关联。
- 终端节点用 VSwitch ID（`vsw-...`），不能填 CIDR；后端 IP、协议、端口和放行策略由目的端口与流量策略资源表达。自定义路由不用智能路由健康检查，不能用智能路由终端节点组代替。

### `ALIYUN::GA::EndpointGroup` 与 `ALIYUN::GA::EndpointGroups`

二者为智能路由配置终端节点组，依赖 GA 实例和监听，地域应与源站一致；同一监听需多组时用 `ALIYUN::GA::EndpointGroups`，单组用 `ALIYUN::GA::EndpointGroup`。`EndpointGroups` 的 `AcceleratorId`、`ListenerId` 必填，`EndpointGroupConfigurations` 为 1–10 项且每项必填 `EndpointGroupRegion`，`EndpointConfigurations` 项填 `Type`、`Endpoint` 与 0–255 整数 `Weight`；端点类型以当前 Schema、可用性查询为准，用 `Fn::GetAtt` 取 `EndpointGroupIds`。参数和安全要求见[终端节点专题](knowledge://clouds/aliyun/products/ga/endpoint-operations.md)，属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-endpointgroups)。

### 终端节点组日志库关联与 `ALIYUN::GA::LogStoreToEndpointGroupAttachment`

`ALIYUN::GA::LogStoreToEndpointGroupAttachment` 把已有 SLS 日志库关联到终端节点组投递访问日志，仅标准型支持；只建关联，不创建 SLS/GA 资源，非只读查询。实例、监听、组列表及 SLS 项目、日志库、地域均必填，`EndpointGroupIds` 最多 10 组，六项均不可更新，无 `Fn::GetAtt`，自身引用用 `Ref`；`SlsRegionId` 取 SLS 项目实际地域，非加速地域。改既有关联按替换评估；依赖与变更见[日志库关联条件与变更](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md)。

### `ALIYUN::GA::ForwardingRules` 与策略迁移

`ALIYUN::GA::ForwardingRules` 在 GA 实例、监听下创建转发规则，不自动接管既有规则；`AcceleratorId`、`ListenerId`、`ForwardingRules` 必填且不可更新，`ForwardGroup` 目标组 ID 须真实。迁移与回退见[专题](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)，属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-forwardingrules)。

### `ALIYUN::GA::Domain` 与 CNAME 接入

`ALIYUN::GA::Domain` 配置加速域名与 GA 实例关联，`Domain` 和 `AcceleratorIds` 必填，后者为 1–50 个实例 ID。已有域名先查现有关联，再核验 GA 与权威 DNS；DNS 指向 CNAME 不等于关联正确。字段与返回见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)，域名复用与 DNS 变更见[CNAME 加速域名专题](knowledge://clouds/aliyun/products/ga/domain-access.md)。

## 场景、安全与高可用

生产环境的标准型智能路由默认开启健康检查。源 IP 保留、访问控制、合规与容灾见[场景接入与安全高可用](knowledge://clouds/aliyun/products/ga/scenario-security-operations.md)。
