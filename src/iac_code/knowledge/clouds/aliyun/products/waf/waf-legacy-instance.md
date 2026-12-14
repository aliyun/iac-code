# 旧版 WAF 实例模板维护（ALIYUN::WAF::Instance）

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页仅适用于维护或核对存量旧版 WAF 模板。WAF 2.0 已于 2022-10-31 公测结束后停止新购（[官方公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-3-0-released-and-waf-2-0-end-of-sale)），新需求一律使用 `ALIYUN::WAF3::Instance`，见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)。

## 与 WAF 3.0 的关系

同一阿里云账号 ID 下 WAF 2.0 与 3.0 不能共存；存量 2.0 实例可继续使用、续费或升级规格，并可通过官方自助升级工具升级到 3.0（同上公告）。仍有 2.0 实例的账号计划新建 WAF3 实例时，先处理旧实例的升级或迁移，再声明 `ALIYUN::WAF3::Instance`。

## 属性体系与核对要点

依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)：

- 必填属性为 10 个 string 型套餐/规格参数，均位于 `Properties` 顶层：`BigScreen`、`ExclusiveIpPackage`、`ExtBandwidth`、`ExtDomainPackage`、`LogStorage`、`LogTime`、`PackageCode`、`PrefessionalService`、`SubscriptionType`、`WafLog`。
- `PrefessionalService` 是官方原文拼写（不是 `ProfessionalService`），属性名必须逐字与 schema 一致，不得自行「更正」。
- `SubscriptionType` 为实例订阅类型，既是必填属性也是可用输出属性，二者不冲突；WAF3 无此属性。
- 可选属性（string）：`Period`、`RenewPeriod`、`RenewalStatus`。
- 离线属性摘要未给出上述字段的取值枚举、范围与详细说明。需要具体取值时，以官方资源文档或 ROS `GetResourceType`（`ResourceType` 传 `ALIYUN::WAF::Instance`）核实结果、或调用方提供为准；必需且无法确认时向调用方明示，不得猜测取值或虚构默认值。

## 输出属性

`EndDate`、`InDebt`、`InstanceId`、`RemainDay`、`SubscriptionType`、`Trial`，均通过 `Fn::GetAtt` 从已声明的实例逻辑 ID 获取。

## 跨版本同名字段差异（易错）

- `LogStorage`：本资源为必填 string，摘要未给出取值约束；WAF3 为可选 integer（3–150，单位 TB）。不得跨版本混用。
- `Period`：本资源为可选 string，摘要未给出取值约束；WAF3 为可选 integer，合法值随 `PeriodUnit` 变化，见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)。
- 属性体系不可互通：不得把 `PackageCode`、`BigScreen` 等旧版属性写入 `ALIYUN::WAF3::Instance`，也不得把 `PayType`、`Region`、`WafVersion` 等 WAF3 属性写入本资源。
- 摘要未给出本资源各属性的更新行为（UpdateType）；涉及更新/替换判断时查官方资源文档或 `GetResourceType`，无法确认时明示。
