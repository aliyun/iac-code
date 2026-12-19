# Web应用防火墙（WAF）

阿里云 Web应用防火墙基于云安全大数据能力，防御 OWASP 常见 Web 攻击并过滤恶意 CC 攻击，保护网站业务安全与可用性（[产品官方文档](https://help.aliyun.com/zh/waf/)）。ROS 实例资源负责购买、开通或存量模板维护；域名接入与防护规则在 WAF 侧配置，实例资源不能代替后续配置。

## 查阅顺序

1. 先定代际：旧版 `ALIYUN::WAF::Instance` 用 `SubscriptionType`/`PackageCode`/`RenewalStatus`/`RenewPeriod`；`ALIYUN::WAF3::Instance` 用 `PayType`/`Region`/`WafVersion`/`PeriodUnit`/`AutoRenew`。`Period` 两代同名，`PackageCode` 中的数字不作判据。
2. 代际、参数类型、必填与引用绑定等常见模板侧核对，入口结论已足够；需要完整必填名单、枚举/套餐、订阅时长、付款与续费开关、地域分组、复用、输出、属性类型分组或无默认值参数的 `Required`/`Default` 语义时，按代际只读对应专题：WAF3 见购买专题（属性类型与参数 `Type` 的对应在「结构、输出与更新行为」），防护模块依赖、容量范围与 API 安全授权见防护专题，旧版套餐、取值、输出与输入参数语义见旧版专题。
3. 属性细节、默认值与未覆盖约束以官方资源文档或 ROS `GetResourceType`（传完整类型名）为准；售卖与计费以公告和计费文档为准。临时不可用不表示资源不支持，不凭 API/SDK 推断 ROS 层级、枚举与默认值。

## 核心选型

- 新购选 `ALIYUN::WAF3::Instance`：必填 `PayType`、`Region`；中长期用 `Subscription`，短期弹性用 `PayAsYouGo`；`Region` 取源站位置分组 `ChineseMainland`/`OutsideChineseMainland`，不是 `cn-hangzhou` 这类部署地域 ID；输出仅 `InstanceId`（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)）。售卖状态、订阅组合、复用/退订见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)（下称购买专题）。
- 长期包年包月购买时分别决定 `AutoPay` 与 `AutoRenew`：官方定义前者为是否自动付款，后者为是否到期自动续费，两者是独立开关、不能互相替代，true/false 语义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)；不要只开其中一个并假定另一个也生效，决策与未核实边界见购买专题「长期订阅的付款与续费选择」。
- `ApiSecurity` × `Region` 决策：开启 `ApiSecurity` 即授权 WAF 检测符合指定特征的请求/响应内容以判断数据泄露风险；`Region` 选 `ChineseMainland` 时服务部署与数据处理均在中国内地，非中国内地的处理位置与合规结论未核实。`Region` 不能只按源站位置分组理解，细节见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)「API 安全的授权与数据处理地域」。
- `ALIYUN::WAF::Instance` 仅维护/核对存量 WAF 2.0 模板：已停售（[停售公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-3-0-released-and-waf-2-0-end-of-sale)）；仅支持杭州 `cn-hangzhou`，无 `Region` 属性；`SubscriptionType` 仅 `Subscription` 预付费；13 个属性（10 必填、3 可选）均为 string，开关/数量/带宽/时长类也不例外，参数用 `String` 不用 `Number`/`Json`；全部属性不允许更新；实例 ID 用 `Fn::GetAtt` 取 `InstanceId`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)）。存量预付费模板把 `RenewalStatus` 设为 `AutoRenewal` 时，必须核对续费周期 `RenewPeriod` 是否已显式给出。必填清单、开关/枚举取值、套餐代码、自动续费条件、地域处置、输出与跨版本差异见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)（下称旧版专题）。
- 两代属性体系不互通；以 `Type` 与属性集合定代际，不能靠改字段名、换 `Type` 或重试跨代套用。「由栈新建/配置」只描述 ROS 生命周期，不改变代际选择。

## 校验与创建失败的分诊

先归因再动手：模板侧改模板，账号与售卖侧先处理存量实例或复用；改字段名、换 `Type` 或重试绕不过售卖限制。按序判断：

1. 判代际与属性体系（模板侧）：按「查阅顺序」定代际，再按该代 schema 核对属性名/类型/必填。混写、自行更正拼写（如 `PrefessionalService`）、套用另一代参数类型、业务 `Ref` 指向仅供 `Conditions` 的开关，到对应专题修正。
2. 核对地域与必填取值（模板侧）：栈地域与资源支持地域、必填、取值/单位/枚举、参数类型、条件必填与组合依赖；不要新增地域属性或改地域重试。旧版见旧版专题「存量模板的地域核对」「属性体系与资源依赖」；WAF3 见购买专题「地域分组」「订阅时长」「长期订阅的付款与续费选择」。
3. 核对售卖与共存（账号/售卖侧）：旧版停售拒购、同账号 2.0/3.0 不共存、WAF3 唯一性报错（`IgnoreExisting` 默认 `false` 且已有实例）不是字段错误。先按旧版专题「与 WAF 3.0 的关系」升级/迁移，或按购买专题「复用已有实例还是同栈新建」复用，再回模板；唯一性报错是复用信号。

输入/输出报错逐个资源核对：显式绑定优先于命名规则，`Ref`/`Fn::GetAtt` 不得误用另一资源输入，输出只取该资源创建支持的返回属性、不用只读查询返回项；清单不一致先按同页示例或 `GetResourceType` 核实。「无默认值的必填参数」由省略 `Default` 表达；`Required` 仅影响控制台前端必填展示、不参与参数校验，调用方未要求时不要添加。细节见旧版专题「存量模板的输入核对」「输出属性」或购买专题「结构、输出与更新行为」。

## 按域名开启日志采集

`ALIYUN::WAF::LogServiceEnable` 仅对已购实例下已接入域名开启日志采集，不购买实例、不接入域名、非只读查询，实例级日志开关/容量不能替代；依赖、输入输出与更新边界见[按域名开启 WAF 日志采集](knowledge://clouds/aliyun/products/waf/waf-domain-logging.md)。

## 按需专题与导航

- 排查沙箱、流量高峰与当前计费（弹性 QPS 与流量计费保护语义已调整）：[WAF 3.0 实例沙箱与流量高峰排查](knowledge://clouds/aliyun/products/waf/waf-instance-sandbox.md)
- 选择防护模块、容量与实例级日志，或判断 API 安全授权与数据处理地域：[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)
- 产品与专题导航：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- 需要条件部署、嵌套栈等模板结构时读 [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；需要 `AssociationProperty`、Label、参数分组等参数元数据时读 [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。仅补齐属性与输出引用时不读这两页。
