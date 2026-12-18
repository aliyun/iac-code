# Web应用防火墙（WAF）

阿里云 Web应用防火墙基于云安全大数据能力，防御各类 OWASP 常见 Web 攻击并过滤海量恶意 CC 攻击，避免网站资产数据泄露，保障网站业务的安全性与可用性（[产品官方文档](https://help.aliyun.com/zh/waf/)）。在 ROS 中，`ALIYUN::WAF3::Instance` 与 `ALIYUN::WAF::Instance` 负责实例购买、开通或存量模板维护；域名接入、防护规则和按域名日志采集由 WAF 侧或对应资源完成。先按业务对象选择资源，不要用一个实例资源代替后续配置。

## 核心选型：两个实例资源类型

- 实际新购防护需求选 `ALIYUN::WAF3::Instance`（WAF 3.0）：必填属性仅 `PayType`、`Region`，版本、规格与防护能力用顶层枚举/数值/布尔属性表达，已确认可用输出为 `InstanceId`（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)）。schema 可声明创建不等于产品当前可售，仍须核对售卖与共存限制。
- `ALIYUN::WAF::Instance` 对应旧版 WAF 2.0，仅用于维护或核对存量模板。WAF 2.0 已于 2022-10-31 公测结束后停止新购；同一阿里云账号 ID 下 WAF 2.0 与 3.0 不能共存，存量 2.0 实例可继续使用、续费或升级规格，并可通过自助升级工具升级到 3.0（[停止新购公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-3-0-released-and-waf-2-0-end-of-sale)）。为仍有 2.0 实例的账号规划 WAF3 栈前，先确认旧实例的升级或迁移方案，不能靠模板绕过。`PackageCode` 的 `version_3` 是旧版高级版而非 WAF 3.0，也不能套用 WAF3 的 `WafVersion`；这些代码只用于存量预付费核对，不能据以推断当前可购、防护能力或免费额度。五组档位对照、订阅约束、扩展包数量与带宽单位、地域排查与模板输入核对见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。
- 自 2026-11-13 18:00（UTC+8）起，新购 WAF 3.0 实例统一升级为 Agentic WAF，包年包月基础版（`WafVersion` 为 `Basic`）停止新购，存量实例可继续使用并按需升级（[Agentic WAF 发布公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-agentic-waf-release-notice)）。ROS schema 枚举与售卖状态可能不同步，选型以售卖公告为准，新建包年包月栈不要默认选 `Basic`。
- 两个资源类型的属性体系完全不同，不可互相替代或混写字段；同名属性 `LogStorage`、`Period` 跨版本类型与必填性不同。`PackageCode`、`SubscriptionType`、`RenewPeriod`、`RenewalStatus` 属于旧版资源，WAF3 使用 `PayType`、`AutoRenew` 等不同属性，不能改名、换型或省略来跨版本套用。「由栈新建/配置」描述 ROS 生命周期，不是改选 WAF3 的依据。差异对照见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。以上约束仅适用于这两种 WAF 资源类型，编辑既有模板时不得据此删除其他非目标资源。

## 按域名开启日志采集

已购 WAF 实例且目标域名已添加到该实例、需要由 ROS 栈为指定域名开启日志采集时，使用 `ALIYUN::WAF::LogServiceEnable`。它执行开启操作，不购买实例、不添加域名，也不是只读查询；`InstanceId` 与 `Domain` 均为必填 String 属性且不允许更新，实例 ID 可用 `DescribeInstanceInfo` 核实。WAF3 实例的 `LogService` 是实例级开关，`LogStorage` 是容量，二者不能替代或证明已按域名开启采集。采用条件、依赖与输出边界见[按域名开启 WAF 日志采集](knowledge://clouds/aliyun/products/waf/waf-domain-logging.md)；完整属性定义和官方示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)。

## 关键操作判断

- WAF3 计费方式：业务稳定、中长期使用选包年包月（`PayType: Subscription`）；短期、临时或弹性业务选按量付费（`PayType: PayAsYouGo`）。计费、版本、订阅时长与「复用已有实例还是同栈新建」的取舍见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)。
- `ALIYUN::WAF3::Instance` 的 `Region` 取服务地域分组枚举 `ChineseMainland` / `OutsideChineseMainland`，按源站位置选择，不是 `cn-hangzhou` 这类部署地域 ID，规则见购买专题。
- 旧版 `ALIYUN::WAF::Instance` 官方仅支持华东1（杭州）`cn-hangzhou`，这是资源支持地域而非源站所在地；存量模板地域不符时先核对实例与维护方案，不能照搬 WAF3 地域选项、假定创建后可改地域或承诺迁移，核对步骤见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。
- 计费功能调整（自 2026-05-28 起逐步生效）：包年包月弹性后付费 QPS 默认开启且不可关闭，按量付费的流量计费保护阈值功能取消，QPS 超用进沙箱机制取消并统一最高保障水位（[官方公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/announcement-notice-on-adjustments-to-waf-billing-features)）。schema 仍保留 `ElasticQps`、`TrafficBillingProtectionThreshold` 属性，不要按旧语义设计计费保护，详见购买专题；旧模板与历史事件的沙箱语义、当前口径核对见[WAF 3.0 实例沙箱与流量高峰排查](knowledge://clouds/aliyun/products/waf/waf-instance-sandbox.md)。
- 防护模块与容量扩展按需启用：`FraudDetection` 依赖先启用 Bot 管理模块；订阅时长 `Period` 合法值随 `PeriodUnit` 变化。启用条件与取值见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)。
- 未展开的属性先按准确 `ResourceType` 调用 ROS `GetResourceType`，或查对应官方资源文档（[WAF3](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)、[旧版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)）；售卖与计费现状再查产品公告。文档访问或搜索暂时失败时换用另一官方核对路径，仍无法确认则标为未核实，不凭 API/SDK 参数或代码数字推断 ROS 层级、枚举与默认值。创建资源的 `Fn::GetAtt` 与只读查询的返回属性分别核对，不得互相借用。

## 相关导航

- 产品与专题导航：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践（条件部署、嵌套栈等）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（AssociationProperty、Label、分组）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
