# 阿里云全球加速 GA 选型指南

全球加速 GA 依托阿里云 BGP 带宽与全球传输网络就近接入、跨地域部署，降低时延、抖动和丢包。标准型支持 EIP、Anycast EIP、CNAME 接入和 TCP/UDP/HTTP/HTTPS；基础型用于三层点到点加速。见[什么是全球加速](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)。

## 查阅顺序（命中即止）

1. **定意图与实现**：ROS 或 Terraform；只改表达/补类型、新增、纳管、换所属或仅换绑定。
2. **按意图只读命中专题**：不枚举/glob目录、不全库检索、不预读未命中分支。专题已列全必填与返回属性，不为补齐或确认读校验页。只改表达/补类型或新增且 ID 已确认入口+专题即够。
3. **定依赖 ID**：已确认、上游返回或外部参数的 ID 直接复用，本步不查云端；缺失或冲突才补查，列表沿 `NextToken` 取全分页再判存在性。纳管先盘点现状与授权；仅换绑定不重复实例/地域查询；现状存疑才读迁移与可用性专题。
4. **生成或变更模板前才核对一次 Schema**：有 `GetResourceType` 等元数据接口时查一次复用；无则按专题已核对的官方静态契约生成并标注未确认，不抓文档页补 Schema。仅重试边界、Schema 冲突或跨资源链未决才读[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)。

**参数层**：调用方点名的参数名、命名规则、绑定、启用条件与输出逐项照办，未点名不补；与通用默认冲突以调用方要求与当前 Schema 为准；仅未点名或冲突时读校验页「参数字段与取值限制纪律」。

安全与高可用见[场景专题](knowledge://clouds/aliyun/products/ga/scenario-security-operations.md)。

## 核心选型与边界

- Anycast、自定义路由、WAF、跨境线路、高防、大规格、特定 ISP 等受限能力先确认地域与账号资格，不默认启用；证书、已有资源 ID、源站地址取自用户提供或真实 API。

### 实例与付费模式

标准型实例用 `ALIYUN::GA::Accelerator` 创建，监听与加速地域依赖它。

| 需求 | 选择 |
|------|------|
| 通用 TCP/UDP/HTTP/HTTPS（默认） | 标准型按量付费 + 智能路由，无需基础带宽包 |
| 流量长期稳定、按固定带宽付费 | 标准型包年包月，创建并绑定基础带宽包 |
| 三层点到点、自定义协议、源站主动访问公网，单加速区域对应单终端节点组 | 基础型 |

付费映射见校验专题；基础型 Terraform 用 `payment_type`，不用 `charge_type`。不得因成本静默降级基础型或切换付费模式。

### 基础带宽包与实例绑定

`ALIYUN::GA::BandwidthPackage` 创建带宽包；`ALIYUN::GA::BandwidthPackageAcceleratorAddition` 只绑定包与实例，不创建两者；两项 ID 必填、不可更新，换 ID 评估替换。见[绑定专题](knowledge://clouds/aliyun/products/ga/bandwidth-package-accelerator-binding.md)。

## 接入、路由与资源关系

### EIP、Anycast 与基础型加速 IP

- `ALIYUN::GA::IpSets` 为标准型实例创建或配置 EIP 加速地域，按客户端地域选入口，依赖 `AcceleratorId`；按完整目标规划，非增量追加。接管与预览见[加速地域专题](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)。
- Anycast 适合海外多地域统一入口 IP，不配置独立加速地域；Schema 未返回 Anycast 属性时说明限制并改用受支持方案，不编造 `ip_set_config`、`access_mode`。
- **基础型加速 IP**：`ALIYUN::GA::BasicAccelerateIp` 只创建加速 IP，依赖既有基础型实例与加速地域，不用标准型 `IpSets`；`AcceleratorId`、`IpSetId` 即全部必填属性且不可更新，`Fn::GetAtt` 返回 `AccelerateIpId`。**先判是否需创建 IP**：仅换绑定（两项 ID 不变）→[绑定专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)；纳管→[纳管保护](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-migration-protection.md)；补类型、新增、换所属或只改表达→[配置契约](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)。
- **基础型 IP 与终端节点绑定**：`ALIYUN::GA::BasicAcceleratorIpEndpointRelation` 只建绑定，不创建三者，依赖既有实例、加速 IP 与终端节点；三项 ID 必填且不可更新。现状与换 ID 见[绑定迁移](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)。

### 监听与智能路由

`ALIYUN::GA::Listener` 为 GA 实例配置监听协议、端口和路由方式，终端节点组与访问控制依赖它。智能路由按时延、健康和权重转发；协议须匹配业务，HTTPS 引用真实证书和当前 Schema 支持的 TLS 策略。Terraform 用 `alicloud_ga_listener`，不猜 `Type`/`ListenerType`/`listener_type`。

### 监听访问控制

`ALIYUN::GA::AclsListenerAssociation` 只把策略组关联到监听，不创建或填充策略组与 IP 条目；三项必填不可更新、最多两项。只放行指定 IP 选 `white`、只拦截选 `black`，并写入该 IP。新建/补类型/迁移仅读[创建与迁移](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)，不为补齐预读校验页；放行与意图相反或仍全量转发才读[放行方向排查](knowledge://clouds/aliyun/products/ga/acl-listener-association-troubleshooting.md)：先查空组与类型方向，勿盲目重建。

### HTTPS 监听扩展证书

`ALIYUN::GA::CertificatesListenerAssociation` 为 HTTPS 监听绑定或调整 SNI 扩展证书，只关联，不上传证书、不建实例或监听。三项必填；实例与监听 ID 不可更新，证书列表及其项可更新。上限与排查见[扩展证书专题](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)。

### 自定义路由

- 仅用于分房游戏、音视频等“监听端口 → 指定后端地址和端口”的确定性映射；同一实例不能混用智能路由与自定义路由，路由类型创建后不可变更，切换须重建监听及关联。
- 终端节点用 VSwitch ID（`vsw-...`），不能填 CIDR；后端 IP、协议、端口与放行策略由目的端口和流量策略资源表达，不用智能路由健康检查与终端节点组。

### 终端节点组：单组与批量

为智能路由配置终端节点组，依赖 GA 实例和监听，地域应与源站一致；单组用 `ALIYUN::GA::EndpointGroup`，协议允许批量时用 `ALIYUN::GA::EndpointGroups`。`EndpointGroups` 的实例与监听 ID 必填，组配置 1–10 项且每项必填地域，属性不可更新，用 `Fn::GetAtt` 取 `EndpointGroupIds`。**HTTP/HTTPS 监听每次仅支持创建一个终端节点组**。见[批量创建条件与排查](knowledge://clouds/aliyun/products/ga/batch-endpoint-groups-creation.md)。

### 终端节点组日志库关联

`ALIYUN::GA::LogStoreToEndpointGroupAttachment` 把已有 SLS 日志库关联到终端节点组投递访问日志，仅标准型支持；只建关联，不创建 SLS/GA 资源。六项必填且不可更新、无 `Fn::GetAtt`；上限与 `SlsRegionId` 见[日志库关联专题](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md)。

### 转发规则与策略迁移

`ALIYUN::GA::ForwardingRules` 在 GA 实例、监听下创建转发规则，不自动接管既有规则；三项必填且不可更新，`ForwardGroup` 目标组 ID 须真实。迁移与回退见[转发规则专题](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)。

### 加速域名与 CNAME 接入

`ALIYUN::GA::Domain` 配置加速域名与 GA 实例关联，`Domain` 和 `AcceleratorIds` 必填，后者为 1–50 个实例 ID。已有域名先查现有关联，再核验 GA 与权威 DNS；DNS 指向 CNAME 不等于关联正确。字段见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)，查询见[可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。
