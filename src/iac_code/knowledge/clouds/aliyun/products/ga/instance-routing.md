# 选择 GA 实例、付费与路由

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。

## 何时采用标准型或基础型

[官方实例说明](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)将 GA 分为标准型和基础型：标准型面向多接入地域、多后端地域的端到端加速，支持 TCP、UDP、HTTP、HTTPS；基础型提供接入地域到后端地域的一对一网络，仅支持三层 IP 协议和私网后端连接。

用户未指定时，可按以下顺序评估，而不是把顺序当作服务默认值：

1. **标准型按量付费**：适合大多数通用协议和跨地域加速场景，配合智能路由。
2. **标准型包年包月**：流量长期稳定、希望按固定带宽付费时采用，并配置基础带宽包。
3. **基础型**：明确需要三层点到点、自定义协议或源站主动访问公网，且接受一个加速区域对应一个终端节点组时采用。

不得仅因成本静默改变实例类型。协议层级、接入方式、后端连接类型或拓扑不满足时，应先指出冲突。

## 付费模式与带宽依赖

ROS 与 Terraform 的字段名和枚举不能通过大小写或 `snake_case` 机械转换。下表是常见映射示例，不是完整枚举或校验白名单；生成前仍以当前 Schema 为准：

| 形态 | ROS 常见属性 | Terraform 常见属性 | 资源依赖 |
|------|--------------|----------------------|----------|
| 标准型按量付费 | `InstanceChargeType: POSTPAY`、`BandwidthBillingType: CDT` | `payment_type = "PayAsYouGo"`、`bandwidth_billing_type = "CDT"` | 选择 `CDT` 时无需基础带宽包 |
| 标准型包年包月 | `InstanceChargeType: PREPAY`、`BandwidthBillingType: BandwidthPackage` | `payment_type = "Subscription"`、`bandwidth_billing_type = "BandwidthPackage"` | 创建并绑定基础带宽包 |
| 基础型 | `ChargeType` 按量付费填 `POSTPAY`，包年包月填 `PREPAY` | `payment_type` 分别填 `PayAsYouGo`、`Subscription` | 不生成 Terraform `charge_type` |

标准型 ROS 的 `InstanceChargeType` 默认值为 `PREPAY`，选择按量付费时须显式写 `POSTPAY`。`InstanceChargeType`、`BandwidthBillingType` 和 `Spec` 均不可更新；任何付费模式或规格切换都须按当前 Schema 评估替换及配套资源影响，不要在模板更新中静默切换。价格、可售带宽类型和账期以当前 Schema、询价和售卖能力为准。[标准型 ROS Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-accelerator) · [基础型 ROS Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicaccelerator) · [标准型 Terraform 参数](https://help.aliyun.com/zh/terraform/alicloud-ga-accelerator) · [基础型 Terraform 参数](https://help.aliyun.com/zh/terraform/alicloud-ga-basic-accelerator)

## 选择接入方式

依据[产品概述](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)，标准型支持加速 IP 和 CNAME，基础型仅支持 EIP 类型加速 IP：

| 接入方式 | 何时采用 | 依赖与边界 |
|----------|----------|------------|
| EIP 自定义就近接入 | 需要指定加速地域、按地域控制入口或分配带宽 | 地域和线路须经运行时查询，加速地域写在 `IpSets.AccelerateRegion` 列表内，见[加速地域专题](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md) |
| Anycast 自动就近接入 | 多地域用户需要统一固定入口 IP | 不配置独立加速地域；先查当前覆盖、资格和 IaC Schema |
| CNAME | 标准型业务需要通过自有域名接入 | 另需配置权威 DNS 解析，详见[配置 CNAME 加速域名](knowledge://clouds/aliyun/products/ga/domain-access.md) |

若所选 IaC Schema 未返回 Anycast 接入属性，应说明限制，并请用户确认是否改用受支持的 ROS、Terraform 或 OpenAPI 方案。不得凭经验编造 `ip_set_config`、`access_mode` 等字段。

## 选择监听路由

### 智能路由

智能路由根据时延、健康状态和权重转发，适用于网站、API、企业应用、AI 服务和通用 TCP/UDP 业务。监听协议必须匹配业务；HTTPS 使用真实证书并选择当前 Schema 支持的 TLS 策略。

ROS 分别查询 `ALIYUN::GA::Listener`、`ALIYUN::GA::EndpointGroup` / `EndpointGroups`；Terraform 查询 `alicloud_ga_listener`、`alicloud_ga_endpoint_group`。不要猜测 `Type`、`ListenerType` 或 `listener_type`，端点类型及必填字段以当前 Schema 和可用性结果为准。

### 自定义路由

仅用于分房游戏、音视频等“监听端口 → 指定后端地址和端口”的确定性映射：

- 同一 GA 实例不能混用智能路由和自定义路由；监听路由类型创建后不能变更，切换时重建监听及关联资源。
- 终端节点使用 VSwitch ID（`vsw-...`），不能把 CIDR 填入 VSwitch ID 属性。后端 IP、协议、端口和放行策略由目的端口与流量策略资源表达。
- 自定义路由不使用智能路由的健康检查。生成前分别查询监听、终端节点组、终端节点、目的端口和流量策略的完整资源链。链路不完整时报告限制，不用普通智能路由终端节点组代替。

[自定义路由监听及限制](https://help.aliyun.com/zh/ga/user-guide/add-and-manage-custom-routing-listeners) · [ROS 监听 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-listener)

## 场景复核

| 场景 | 推荐形态与前提 |
|------|----------------|
| 指定 IP、域名、网站或 API | 标准型按量付费 + 智能路由，加速地域靠近客户端，终端节点组地域与源站一致 |
| DSW、模型或镜像下载、Model Studio API | 标准型智能路由，使用真实公网域名。固定调用方时仅放行其 NAT/出口 IP |
| Web 业务接入 WAF | 标准型 HTTP/HTTPS，并确认地域、付费模式和账号资格 |
| SSL-VPN | 监听协议和端口与 VPN 一致；GA 不替代 VPN 加密 |
| 海外多地域统一 IP | 标准型 + Anycast，先核对覆盖、资格与当前 IaC 支持 |
| 分房游戏、确定性端口映射 | 标准型自定义路由，仅在所选 IaC 支持完整资源链时生成 |

源站与地域绑定见[终端节点专题](knowledge://clouds/aliyun/products/ga/endpoint-operations.md)，访问控制和健康检查见[场景接入与安全高可用](knowledge://clouds/aliyun/products/ga/scenario-security-operations.md)。
