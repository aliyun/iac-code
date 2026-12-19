# 阿里云全球加速 GA 选型指南

全球加速 GA 依托阿里云 BGP 带宽与全球传输网络就近接入、跨地域部署，降低时延、抖动和丢包。标准型支持 EIP、Anycast EIP、CNAME 接入和 TCP/UDP/HTTP/HTTPS；基础型用于三层点到点加速。详见[什么是全球加速](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)。

## 相关知识

- [IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)
- [运行时可用性查询](knowledge://clouds/aliyun/products/ga/availability.md)
- [加速地域配置与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)
- [基础型加速 IP 创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)
- [基础型加速 IP 与终端节点绑定迁移与保护](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)
- [转发规则迁移与保护](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)
- [监听访问控制迁移与保护](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)
- [HTTPS 监听扩展证书配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)
- [终端节点组日志库关联条件与变更](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md)
- [场景接入与安全高可用](knowledge://clouds/aliyun/products/ga/scenario-security-operations.md)
- [基础带宽包绑定与排查](knowledge://clouds/aliyun/products/ga/bandwidth-package-accelerator-binding.md)

## 核心选型与边界

- 先选定 ROS 或 Terraform，按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)核对 Schema、资源链与参数纪律，再查地域、线路、资格与已有资源。
- Anycast、自定义路由、WAF、跨境线路、高防、大规格、特定 ISP 等受限能力先确认地域、账号资格与产品约束，不默认启用；证书、已有资源 ID、源站地址由用户提供或取自真实 API 结果。

### 实例与付费模式

标准型实例用 `ALIYUN::GA::Accelerator` 创建。

| 需求 | 选择 |
|------|------|
| 通用 TCP/UDP/HTTP/HTTPS（默认） | 标准型按量付费 + 智能路由，无需基础带宽包 |
| 流量长期稳定、按固定带宽付费 | 标准型包年包月，创建并绑定基础带宽包 |
| 三层点到点、自定义协议、源站主动访问公网，单加速区域对应单终端节点组 | 基础型 |

付费字段映射见[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)；基础型 Terraform 用 `payment_type`，不得生成 `charge_type`。不得因成本静默降级为基础型；付费模式创建后不得静默切换。

### 基础带宽包与实例绑定

`ALIYUN::GA::BandwidthPackageAcceleratorAddition` 只绑定带宽包与 GA 实例，不创建两者；`BandwidthPackageId`、`AcceleratorId` 必填且不可更新。换任一 ID 按替换评估。见[绑定专题](knowledge://clouds/aliyun/products/ga/bandwidth-package-accelerator-binding.md)。

## 接入、路由与资源关系

### EIP、Anycast 与基础型加速 IP

- `ALIYUN::GA::IpSets` 为已有标准型实例创建 EIP 加速地域，按客户端地域选入口、配带宽，依赖 `AcceleratorId`；数量、带宽、线路资格与不可更新字段见[加速地域专题](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)。
- Anycast 适合海外多地域统一入口 IP，不配置独立加速地域；Schema 未返回 Anycast 属性时说明限制并改用受支持方案，不编造 `ip_set_config`、`access_mode` 等字段。
- **基础型新增加速 IP**：基础型实例与加速地域已存在且只新增加速 IP 时选 `ALIYUN::GA::BasicAccelerateIp`；只创建加速 IP，不创建实例或加速地域，不用标准型 `IpSets` 代替。两类 ID、不可更新、返回与换绑见[基础型加速 IP 专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)。
- **基础型绑定加速 IP 与终端节点**：实例、加速 IP 与终端节点均已存在而需创建或迁移绑定时选 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation`；只建绑定，不创建三者。三项 ID 必填且不可更新；现状、导入与换 ID 评估见[绑定迁移专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)。

### 智能路由与 `ALIYUN::GA::Listener`

`ALIYUN::GA::Listener` 为 GA 实例配置监听协议、端口和路由方式，终端节点组与访问控制依赖监听。智能路由按时延、健康和权重转发；协议须匹配业务，HTTPS 引用真实证书和当前 Schema 支持的 TLS 策略。Terraform 用 `alicloud_ga_listener` 查询，不猜 `Type`、`ListenerType`、`listener_type`。

### 监听访问控制

`ALIYUN::GA::AclsListenerAssociation` 把访问控制策略组关联到监听，只关联，不创建或填充策略组与 IP 条目。三项必填且不可更新，策略组最多两项。空组风险与迁移见[监听访问控制专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)。

### HTTPS 监听扩展证书

`ALIYUN::GA::CertificatesListenerAssociation` 为 HTTPS 监听绑定或调整 SNI 扩展证书，只做关联，不上传证书、不建实例或监听。三项必填；实例与监听 ID 不可更新，证书列表及其项可更新。上限与排查见[HTTPS 监听扩展证书专题](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)。

### 自定义路由

- 仅用于分房游戏、音视频等“监听端口 → 指定后端地址和端口”的确定性映射。
- 同一 GA 实例不能混用智能路由和自定义路由；监听路由类型创建后不能变更，切换时重建监听及关联。
- 终端节点用 VSwitch ID（`vsw-...`），不能填 CIDR；后端 IP、协议、端口和放行策略由目的端口与流量策略资源表达。自定义路由不用智能路由健康检查，不能用智能路由终端节点组代替。

### `ALIYUN::GA::EndpointGroup` 与 `ALIYUN::GA::EndpointGroups`

二者为智能路由配置终端节点组，依赖 GA 实例和监听，地域应与源站一致；单组用 `ALIYUN::GA::EndpointGroup`，协议允许批量时用 `ALIYUN::GA::EndpointGroups`。`EndpointGroups` 的实例与监听 ID 必填，组配置 1–10 项且每项必填地域，属性不可更新，用 `Fn::GetAtt` 取 `EndpointGroupIds`。**HTTP/HTTPS 监听每次仅支持创建一个终端节点组**，多组列表不能作为该协议下的一次批量提交；创建前先核对监听协议与本次目标组数。见[批量创建条件与排查](knowledge://clouds/aliyun/products/ga/batch-endpoint-groups-creation.md)与[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-endpointgroups)。

### 终端节点组日志库关联

`ALIYUN::GA::LogStoreToEndpointGroupAttachment` 把已有 SLS 日志库关联到终端节点组投递访问日志，仅标准型支持；只建关联，不创建 SLS/GA 资源。六项必填且不可更新、无 `Fn::GetAtt`；组数上限与 `SlsRegionId` 归属见[日志库关联专题](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md)。

### `ALIYUN::GA::ForwardingRules` 与策略迁移

`ALIYUN::GA::ForwardingRules` 在 GA 实例、监听下创建转发规则，不自动接管既有规则；三项必填且不可更新，`ForwardGroup` 目标组 ID 须真实。迁移与回退见[转发规则专题](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)。

### `ALIYUN::GA::Domain` 与 CNAME 接入

`ALIYUN::GA::Domain` 配置加速域名与 GA 实例关联，`Domain` 和 `AcceleratorIds` 必填，后者为 1–50 个实例 ID。已有域名先查现有关联，再核验 GA 与权威 DNS；DNS 指向 CNAME 不等于关联正确。字段与返回见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)，查询见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。
