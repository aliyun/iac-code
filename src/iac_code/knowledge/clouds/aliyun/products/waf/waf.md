# Web应用防火墙（WAF）

阿里云 Web应用防火墙基于云安全大数据能力，防御 OWASP 常见 Web 攻击并过滤恶意 CC 攻击，保护网站业务安全与可用性（[产品官方文档](https://help.aliyun.com/zh/waf/)）。ROS 实例资源负责购买、开通或存量模板维护；域名接入与防护规则在 WAF 侧配置，实例资源不能代替后续配置。

## 资源用途与核心选型

- `ALIYUN::WAF3::Instance` 用于创建 Web应用防火墙实例 3.0。必填 `PayType`、`Region`；新购时中长期用 `Subscription`（包年包月），短期弹性用 `PayAsYouGo`（按量付费）；`Region` 取源站位置分组 `ChineseMainland`/`OutsideChineseMainland`，不是 `cn-hangzhou` 这类部署地域 ID；输出仅 `InstanceId`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)）。`PayType` 官方标注不允许更新，改模板不能原地切换既有实例计费；存量改计费先保护存量再决定复用或新购，见[WAF 3.0 实例计费迁移与存量保护](knowledge://clouds/aliyun/products/waf/waf-instance-billing-migration.md)（下称计费迁移专题）。字段、参数与输出核对见[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)（下称模板专题）。
- `ALIYUN::WAF::Instance` 仅维护或核对存量 WAF 2.0 模板：WAF 2.0 已停售（[停售公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-3-0-released-and-waf-2-0-end-of-sale)）；仅支持杭州 `cn-hangzhou`，无 `Region` 属性；`SubscriptionType` 仅 `Subscription`；属性均为 string，参数用 `String` 不用 `Number`/`Json`；全部属性不允许更新；`RenewalStatus` 为 `AutoRenewal` 时必须显式给出 `RenewPeriod`；实例 ID 用 `Fn::GetAtt` 取 `InstanceId`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)）。存量套餐、续费与地域核对见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)（下称旧版专题）。旧版 `LogTime` 仅 `180`/`360` 天且不可更新，跨代保留决策见[旧版 WAF 日志保留时长迁移核对](knowledge://clouds/aliyun/products/waf/waf-legacy-log-retention-migration.md)（下称日志保留专题）。
- `ALIYUN::WAF::LogServiceEnable` 开启已购实例上已接入域名的日志采集，不购买实例、不接入域名（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)）；`InstanceId` 与 `Domain` 均必填且不允许更新、输出无采集状态，换实例迁移与旧配置处置见[按域名开启 WAF 日志采集](knowledge://clouds/aliyun/products/waf/waf-domain-logging.md)。
- 两代实例属性体系不互通；以 `Type` 与属性集合定代际，不能靠改字段名、换 `Type` 或重试跨代套用。「由栈新建/配置」只描述 ROS 生命周期，不改变代际选择。

## 按决策顺序查阅专题

专题见上节与本列表，按命中的一条读取，不逐页通读。

1. 调用方已指定 `ALIYUN::WAF3::Instance` 且已列全其要求字段：选型已完成，只读本页与模板专题核字段、参数、必填、取值限制边界与 `InstanceId` 输出。出现 `IgnoreExisting`、`ApiSecurity` 等字段名不等于需要复用或防护决策；未给出存量状态、改计费、售卖冲突或业务取值要求时不读其他专题。
2. 部署前已知账号存在 WAF3 实例（含非 ROS 创建）：先读[WAF 3.0 实例复用与栈生命周期](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)，按存量状态、规格与防护对象决定复用或新购，再核 `IgnoreExisting` 的 false/true 分支与栈更新/删除边界；承载生产域名的栈更新、移除资源或删栈，先按该页「保护生产实例」预览更改集并确认 `DeletionPolicy`；此判断不需购买、防护或沙箱专题；若同时要求改计费，转第 3 条。
3. 存量模板要改计费方式（包年包月↔按量、活动后改回），或想借 `IgnoreExisting`、删栈处置旧实例：读计费迁移专题，按其核对清单先确认存量计费、创建方式与账号售卖状态，再选保留原计费复用或先处理存量再新购；`IgnoreExisting` 不是计费切换或重复新购开关。该页自足，只在需要 `IgnoreExisting` 完整语义、栈处置保护或退订资格时转复用、购买专题。保留原计费即到此为止，新购再进入第 5 条。
4. 已知账号存在 WAF 2.0 实例：先读旧版专题「与 WAF 3.0 的关系」，完成升级或迁移后再新建 WAF3；同账号两代不能共存；延续旧版 `LogTime` 保留要求读日志保留专题；容量或采集开启不等于保留达标，未核实前保留既有实例与防护。
5. 新购或本栈新建的业务选择：计费、版本、订阅、付款续费与地域分组读[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)。
6. 选择防护模块、容量、实例级日志或判断 `ApiSecurity` 授权与数据处理地域：读[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)。排查沙箱、流量高峰与当前计费口径读[WAF 3.0 实例沙箱与流量高峰排查](knowledge://clouds/aliyun/products/waf/waf-instance-sandbox.md)。
7. 查证按问题选入口：ROS 属性/类型/必填/枚举/输出未列或冲突 → 官方资源文档或 ROS `GetResourceType`（传完整类型名）；实例当前计费、到期与运行状态 → WAF 控制台实例信息或账单（本资源输出仅 `InstanceId`，查不到状态）；版本可购与退订/关闭资格 → 第 5 条购买专题所引公告与退订说明；域名是否已接入 → WAF 侧域名配置。已核实结论直接采用，URL 只记录出处；无冲突时不重开已读页面、不另发文档搜索或 `GetResourceType`，不做宽泛搜索。同一 URL 或查询最多重试一次；网络错误不是产品约束证据，仍不可用则标未核实并沿用已核实正文，不判定资源不支持，也不凭 API/SDK 推断 ROS 约束。

## 校验与失败分诊

先归因再动手：模板侧改模板，账号与售卖侧先处理存量实例或复用；改字段名、换 `Type` 或重试绕不过售卖限制。

1. 判代际与属性体系：按上节定代际，再按该代 schema 核对属性名、类型、必填与引用。混写、自行更正拼写（如 `PrefessionalService`）、套用另一代参数类型、业务 `Ref` 指向仅供 `Conditions` 的开关，到对应专题修正。
2. 核对地域与取值：栈地域、必填、取值、单位、枚举、参数类型与组合依赖逐项核对；不要新增旧版地域属性或把 WAF3 分组改成地域 ID 后重试。
3. 核对售卖与共存：旧版停售拒购、同账号 2.0/3.0 不共存、WAF3 唯一性报错均不是字段错误；唯一性报错是复用信号，先按复用或旧版专题处理存量再回模板；切换计费同属账号与售卖侧，按计费迁移专题先保护存量。

输入/输出报错逐个资源核对：显式绑定优先于命名规则，`Fn::GetAtt` 只取目标资源自身创建支持的输出，不用另一资源输入或只读查询返回项；绑定、命名规则与下游引用细则见模板专题「输出与引用」与日志采集专题「输入与输出边界」。

## 其他导航

- [产品索引](knowledge://clouds/aliyun/products/index.md)
- 调用方未给全条件函数与操作数顺序，或需嵌套栈、多资源编排等未覆盖模板结构时，读[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；需 `AssociationProperty`、Label、参数分组等控制台元数据时读[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。已给全条件写法、参数 `Type`/取值限制/`NoEcho` 与输出引用，或限定只写指定字段时，以调用方要求为准，不读这两页、不补通用元数据。
