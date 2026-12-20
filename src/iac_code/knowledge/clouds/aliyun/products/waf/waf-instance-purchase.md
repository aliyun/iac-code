# WAF 3.0 实例购买与计费选择

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于确定新建 `ALIYUN::WAF3::Instance` 后的购买与计费选择，覆盖计费、版本、订阅时长、付款续费、地域与退订。部署前已知存量实例先读[WAF 3.0 实例复用与栈生命周期](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)；模板字段、类型与输出见[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)；旧版模板见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)；防护模块见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)。

## 复用入口

部署前已知账号存在 WAF3 实例（含非 ROS 创建），先按存量状态、规格与防护对象决定复用或新购，再核 `IgnoreExisting` 与非 ROS 实例的更新/删除边界，见[WAF 3.0 实例复用与栈生命周期](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)。本页只处理确定新购后的购买与计费。

## 计费方式：PayType（string，必填）

- 官方规范取值为 `Subscription`（包年包月）与 `PayAsYouGo`（按量付费）。业务判断（[WAF 3.0 计费概述](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/overview-7)）：预算制、业务稳定、中长期选包年包月，按购买周期预付费；短期、临时或用量波动大选按量付费，按实际用量每天（UTC+8）以 SeCU 结算（1 SeCU=0.05 元），可搭配预付费 SeCU 资源包，无需续费。
- 存量实例想改计费方式（含短期活动包年包月↔按量、活动后改回）：`PayType` 不允许更新，不能靠改模板原地切换；先按[WAF 3.0 实例计费迁移与存量保护](knowledge://clouds/aliyun/products/waf/waf-instance-billing-migration.md)核对存量计费、创建方式与售卖状态，再选保留原计费复用或退订/关闭后新购；后者属于释放与重建，不是原地变更。
- 官方资源文档正文与示例只展示规范值 `Subscription`、`PayAsYouGo`；ROS schema（`GetResourceType` 摘要）`AllowedValues` 完整 15 项，大小写敏感、按原顺序：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)）。
- `AllowedValues` 规则：调用方逐项指定取值限制时以其清单为准；明确要求把资源枚举限制写入参数且未逐项列值时，按上述 15 项完整镜像，不筛选别名、不改大小写与顺序；调用方未指定取值限制时，不要因 schema 存在枚举就自动补写，`Region`、`Period`、`PeriodUnit`、`WafVersion` 等枚举同理。

## 版本：WafVersion（string，可选）

- ROS 枚举为 `Basic`、`Pro`、`Enterprise`、`Ultimate`；各版本功能对比见[版本功能对比与选型](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/editions)。
- [Agentic WAF 发布公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-agentic-waf-release-notice)：自 2026-11-13 18:00（UTC+8）起新购包年包月统一为 Agentic WAF，按版本固定月总价购买、不可拆分；基础版停止新购且入口下线，存量实例可继续使用或升级，存量按量实例统一升级，新增 Agentic 防护规则与 AI Engine 按 Credit/SeCU 计量。新购不要默认 `WafVersion: Basic`；schema 接受枚举不代表可购，售卖状态以公告与售卖页为准。
- 各版本内含 QPS 与域名额度差异大（常见示例：高级版版本内 2000 QPS、5 个域名；企业版版本内 5000 QPS、10 个域名），扩展容量前先按[版本功能对比](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/editions)核对对应版本额度，不要按 schema 范围上限估算免费额度。

## 订阅时长：Period 与 PeriodUnit（包年包月场景）

- `Period`（integer）× `PeriodUnit`（string）必须匹配：`PeriodUnit` 为 `Month` 时 `Period` 取 1、3、6；为 `Year` 时取 1、2、3。schema 的 AllowedValues [1, 2, 3, 6] 是两种单位的并集，不是任意组合都合法（如 Month × 2 非法）。
- `PeriodUnit` 官方默认值 `Month`（AllowedValues：`Month`、`Year`）；需要订阅时长时显式给出单位与时长，不依赖默认值。

## 长期订阅的付款与续费选择（AutoPay × AutoRenew）

何时采用：新购 `PayType: Subscription` 且计划跨订阅周期长期使用时，把「是否自动付款」与「是否到期自动续费」作为两个独立决策逐项取值；购买时长组合见上节。官方语义（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)）：

- `AutoPay`（boolean）：是否自动付款。`true` 自动付款，`false` 不自动付款。
- `AutoRenew`（boolean）：是否到期自动续费。`true` 到期自动续费，`false` 到期不续费。
- 两项不可互相替代：付款与到期续费是两个行为，开启 `AutoPay` 不等于到期会续费，开启 `AutoRenew` 也不等于费用自动支付；长期使用分别核对两项取值，不能只设其一并假定另一项随之生效。
- 未核实边界：官方摘录未给出两项默认值、`PayAsYouGo` 场景是否适用及不自动付款/续费时的订单与到期状态；不要推断，需确认时查官方资源文档或 ROS `GetResourceType`。

## 地域分组：Region（string，必填）

- AllowedValues：`ChineseMainland`（中国内地）、`OutsideChineseMainland`（非中国内地）。官方判断规则：源站部署在中国内地选 `ChineseMainland`，源站在非中国内地选 `OutsideChineseMainland`；支持智能地域选择。官方正文按中国内地各地域与非中国内地可用区域描述，完整列表以官方资源文档为准。
- 该属性取分组枚举值，不是具体部署地域 ID；不得填入 `cn-hangzhou` 这类地域 ID，也不得假定地域 ID 类参数的候选值满足该枚举。服务地域分组独立于资源栈部署地域，两者不要互相替代。该分组规则只适用 `ALIYUN::WAF3::Instance`，不能套用到旧版 `ALIYUN::WAF::Instance`；旧版支持地域与存量模板地域核对步骤见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。
- 源站位置分组不是地域选择的全部后果：开启 `ApiSecurity` 时，地域选择还涉及内容分析授权与服务部署/数据处理位置，不能只按源站位置分组作合规结论；中国内地条件与非中国内地未核实边界见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)「API 安全的授权与数据处理地域」。

## 计费功能调整对属性的影响

[官方计费功能调整公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/announcement-notice-on-adjustments-to-waf-billing-features)（自 2026-05-28 起逐步生效）：包年包月弹性后付费 QPS 默认开启且不可手动关闭，超规格用量后付费；按量付费取消流量计费保护阈值与 QPS 超用沙箱，按实际 QPS 出账并设最高保障水位。schema 仍保留 `ElasticQps`（0–60000）与 `TrafficBillingProtectionThreshold`（1000–100000），声明时按范围核对，但不要假设阈值仍能封顶账单或弹性 QPS 可手动关闭；当前口径与沙箱语义见[WAF 3.0 实例沙箱与流量高峰排查](knowledge://clouds/aliyun/products/waf/waf-instance-sandbox.md)「当前计费口径核对」。

## 退订与关闭边界

依据[官方退订说明](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/unsubscription-policy)：

- 退订仅针对包年包月实例；按量付费实例可直接关闭，关闭后 T+1 天起不再计费。
- 退订与关闭都会释放实例，操作前先把全部 Web 流量从 WAF 切回源站，否则请求无法被转发、网站无法访问。
- 开启多云/混合云防护、Bot 管理（Web/APP）、重保场景包或 API 安全的包年包月实例，暂不支持控制台自助退订。
- 把退订或关闭作为计费迁移的一步时，先按[WAF 3.0 实例计费迁移与存量保护](knowledge://clouds/aliyun/products/waf/waf-instance-billing-migration.md)核对存量计费、创建方式、售卖状态与已接入域名的流量切回顺序，再决定是否释放实例。

## 模板核对入口

字段层级、类型分组、必填、参数写法、`InstanceId` 输出与更新影响见[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)。本页不再复述模板字段细节；未列字段或冲突按该页查证顺序核对官方资源文档或 ROS `GetResourceType`。

## 易错边界与失败归因

分诊顺序见[产品入口](knowledge://clouds/aliyun/products/waf/waf.md)，本页只列 WAF3 侧归因：

- 模板侧（改模板）：`Region` 填部署地域 ID、`Period` 与 `PeriodUnit` 组合非法、必填 `PayType`/`Region` 缺失、混入旧版属性、把 `AutoPay` 与 `AutoRenew` 当同一开关、输出取非 `InstanceId` 属性或把只读查询返回项当创建输出、假设属性可栈内原地更新、把 schema 枚举当作调用方指定的取值限制而自动补写 `AllowedValues`，按[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)修正。
- 账号与售卖侧（先处理存量或复用）：`IgnoreExisting` 为 `false` 时账号已有实例触发唯一性报错、新购 `WafVersion: Basic` 被拒、同账号 2.0 与 3.0 共存冲突（复用边界见[WAF 3.0 实例复用与栈生命周期](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)，旧版见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)）；改字段名或重试无效，唯一性报错是复用信号。
