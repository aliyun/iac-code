# WAF 3.0 实例沙箱与流量高峰排查

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于 `ALIYUN::WAF3::Instance` 按量付费实例（`PayType: PayAsYouGo`）在 CC 攻击或大促等流量高峰后进入沙箱、正常业务受影响时的排查：先判别属于哪类沙箱，再决定调整 `TrafficBillingProtectionThreshold` 还是容量与弹性 QPS。两类沙箱的触发与解除语义依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)；当前计费与沙箱行为还受[官方计费功能调整公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/announcement-notice-on-adjustments-to-waf-billing-features)约束，见文末「当前计费口径核对」。计费方式与版本选型见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)，容量扩展取值见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)。

## 两类沙箱的判别

| 判别点 | 流量计费保护沙箱 | QPS 超用沙箱 |
| --- | --- | --- |
| 触发条件 | 某小时实际峰值流量超过 `TrafficBillingProtectionThreshold`（1000–100000） | 短期或突发流量超过版本内 QPS 峰值与 `QpsExtension` 之和 |
| 当小时账单 | 不产生账单费用（按量付费默认开启该保护，用于缓解 CC 攻击等非预期因素造成的账单过高） | 未开启弹性后付费时实例因超用进入沙箱；开启 `ElasticQps` 后超出部分后付费 |
| 解除条件 | 下一小时实际峰值流量低于阈值时自动解除 | 官方资源文档未给出解除时限，不得套用「次小时自动解除」 |

判别思路：事件与攻击或异常流量相关、且按资源文档语义当小时未出账，优先按流量计费保护沙箱处理；事件与可预期业务上涨（大促、活动）相关且峰值接近容量上限，优先按 QPS 超用处理。判别不清时，同时核对当小时峰值流量、保护阈值、版本内 QPS 峰值与扩展 QPS，再决定调整项。

## 阈值与弹性 QPS 的取舍

- **调高保护阈值的后果**：阈值不是容量配置。只有峰值流量超过阈值时才触发「不出账 + 沙箱」；调高阈值只会让保护更晚触发，更多攻击或突发流量落在阈值内并正常计费，账单风险放大，触发后实例仍进入沙箱。不要用调高阈值来「避免」沙箱。
- **真实业务突发**：按容量路径处理。核对 `WafVersion` 版本内 QPS 峰值与 `QpsExtension`（0–30000），短期或突发上涨评估开启 `ElasticQps`（0–60000），对超出部分后付费，避免实例因超用进入沙箱影响正常业务；持续上涨时评估版本升级或更高规格（见购买专题的版本与售卖状态约束）。
- **攻击流量**：流量计费保护的价值是封顶异常账单（触发小时不出账），代价是实例沙箱；攻击治理应在 WAF 防护规则侧进行。实例资源属性只负责购买与容量开通，不能代替 CC 防护规则。
- **付费模式边界**：`TrafficBillingProtectionThreshold` 的保护语义仅针对按量付费；包年包月实例没有该阈值语义，其弹性后付费 QPS 按公告默认开启且不可手动关闭，超规格用量产生后付费账单（见购买专题）。

## 资源依赖与更新边界

- 判别与调整涉及 `PayType`、`WafVersion`、`QpsExtension`、`ElasticQps`、`TrafficBillingProtectionThreshold`；版本内 QPS 额度以[版本功能对比](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/editions)为准，不要用 schema 范围上限估算版本额度。
- 官方属性表对上述属性均标注「允许更新：否」。沙箱事件后调整阈值或容量，不要假设能通过栈内原地更新完成；先查官方属性表或 ROS `GetResourceType` 确认替换/中断影响。
- 精确取值与未覆盖字段用 ROS `GetResourceType`（`ResourceType` 传 `ALIYUN::WAF3::Instance`）或[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)核对，不凭字段名或 API/SDK 参数推断。

## 当前计费口径核对

[官方计费功能调整公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/announcement-notice-on-adjustments-to-waf-billing-features)（自 2026-05-28 00:00:00 起逐步对新购与存量用户生效）声明：

- 按量付费的流量计费保护阈值功能取消，账单统一按实际 QPS 用量结算；
- WAF 实例 QPS 超用进入沙箱的机制取消，统一设定最高保障水位：中国内地 100,000 QPS、非中国内地 50,000 QPS；官方公告说明超出最高保障水位后 WAF 不再保障 SLA，防护对象可能出现丢包、限速等访问异常，预估接近水位先评估容量、弹性后付费或商务扩容；
- 包年包月弹性后付费 QPS 默认开启且不支持手动关闭。

ROS schema 与官方资源文档仍保留并按上文语义描述 `ElasticQps`、`TrafficBillingProtectionThreshold`，两处官方口径存在时间线差异：

- 上文两类沙箱语义用于理解 schema 属性、核对模板与解读历史事件；
- 判断当前实例的实际计费与沙箱行为时，以计费公告与最新官方文档为准，冲突时向官方渠道确认；不要单凭 schema 语义断言当前账单结果，也不要反向断言属性必须无效；
- 模板中仍声明这些属性时按 schema 范围核对，但当前计费行为以公告与官方文档为准（见购买专题）。

排查当前实例时，先确认计费模式、实际峰值与调整生效时间：按量付费当前应按实际 QPS 出账并受最高保障水位约束，出现「沙箱」现象先按最新官方文档核对当前口径；包年包月重点核对弹性后付费账单与容量。调高阈值不能替代容量规划，也不要用阈值控制当前账单。

## 易错边界

- 把两类沙箱混为一谈：用「次小时自动解除」解释 QPS 超用沙箱，或用调高阈值处理真实业务高峰。
- 把 `TrafficBillingProtectionThreshold` 当容量或折扣配置：它不提升处理能力，触发后的代价是实例沙箱。
- 忽略计费后果：调高阈值会让更多异常或突发流量在阈值内正常计费。
- 对包年包月实例套用按量付费阈值语义，或以为弹性 QPS 免费——超出部分是后付费。
- 假设阈值或容量属性可栈内原地更新（官方属性表标注不允许更新）。
- 只依据 schema 或单一公告判断当前行为；两份官方资料口径不一致时先核对最新状态。
