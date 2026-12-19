# Web应用防火墙（WAF）

阿里云 Web应用防火墙基于云安全大数据能力，防御 OWASP 常见 Web 攻击并过滤恶意 CC 攻击，保护网站业务安全与可用性（[产品官方文档](https://help.aliyun.com/zh/waf/)）。ROS 实例资源负责购买、开通或存量模板维护；域名接入与防护规则在 WAF 侧配置，实例资源不能代替后续配置。

## 查阅顺序（按决策先后）

1. 调用方已指定 `ALIYUN::WAF3::Instance` 且已列全其要求字段：选型已完成，字段、参数、必填、取值限制边界与 `InstanceId` 输出只读本页和[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)。出现 `IgnoreExisting`、`ApiSecurity` 等字段名不等于需要复用或防护决策；未给出存量状态、售卖冲突或业务取值要求时不读其他专题，也不默认调用文档搜索。
2. 部署前已知账号存在 WAF3 实例（含非 ROS 创建）：先读[WAF 3.0 实例复用与栈生命周期](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)。先按存量状态、规格与防护对象决定复用或新购，再核 `IgnoreExisting` 的 false/true 分支与栈后续更新/删除边界；该复用与生命周期判断本身不需要读取购买、防护或沙箱专题；若结论是新购，再进入下一步。
3. 已知账号存在 WAF 2.0 实例：先读[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)「与 WAF 3.0 的关系」，完成升级或迁移后再新建 WAF3；同账号两代不能共存。
4. 新购或本栈新建的业务选择：选择 `ALIYUN::WAF3::Instance`，计费、版本、订阅、付款续费与地域分组读[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)（下称购买专题）。
5. 需要选择防护模块、容量、实例级日志或判断 `ApiSecurity` 授权与数据处理地域：读[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)。排查沙箱、流量高峰与当前计费读[WAF 3.0 实例沙箱与流量高峰排查](knowledge://clouds/aliyun/products/waf/waf-instance-sandbox.md)。按域名开启日志采集读[按域名开启 WAF 日志采集](knowledge://clouds/aliyun/products/waf/waf-domain-logging.md)。
6. 已核实的字段、类型、必填、枚举与输出直接采用；只有未列字段、默认值、冲突或售卖/计费状态未覆盖时，才打开对应官方资源文档或用 ROS `GetResourceType`（传完整类型名）核对。不要做宽泛搜索，不重复读取已读页面；文档搜索或官方 URL 临时不可用时，不反复重试同一查询，也不推断资源不支持，保留未核实边界并继续使用已核实正文。

## 核心选型

- `ALIYUN::WAF3::Instance` 用于创建 Web应用防火墙实例 3.0。必填 `PayType`、`Region`；中长期用 `Subscription`，短期弹性用 `PayAsYouGo`；`Region` 取源站位置分组 `ChineseMainland`/`OutsideChineseMainland`，不是 `cn-hangzhou` 这类部署地域 ID；输出仅 `InstanceId`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)），字段、参数与输出核对见[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)。官方属性表对全部属性标注不允许更新；复用与栈生命周期见[WAF 3.0 实例复用与栈生命周期](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)，退订与售卖状态见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)，防护能力见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)。
- `ALIYUN::WAF::Instance` 仅维护或核对存量 WAF 2.0 模板：WAF 2.0 已停售（[停售公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-3-0-released-and-waf-2-0-end-of-sale)）；仅支持杭州 `cn-hangzhou`，无 `Region` 属性；`SubscriptionType` 仅 `Subscription`；属性均为 string，参数用 `String` 不用 `Number`/`Json`；全部属性不允许更新；实例 ID 用 `Fn::GetAtt` 取 `InstanceId`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)）。`RenewalStatus` 为 `AutoRenewal` 时必须显式给出 `RenewPeriod`；存量模板细节见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。
- `ALIYUN::WAF::LogServiceEnable` 用于对已购实例下已接入的指定域名开启日志采集，不购买实例、不接入域名、非只读查询；实例级 `LogService`/`LogStorage` 不能替代按域名采集，依赖与输入输出见[按域名开启 WAF 日志采集](knowledge://clouds/aliyun/products/waf/waf-domain-logging.md)。
- 两代实例属性体系不互通；以 `Type` 与属性集合定代际，不能靠改字段名、换 `Type` 或重试跨代套用。「由栈新建/配置」只描述 ROS 生命周期，不改变代际选择。

## 校验与失败分诊

先归因再动手：模板侧改模板，账号与售卖侧先处理存量实例或复用；改字段名、换 `Type` 或重试绕不过售卖限制。

1. 判代际与属性体系：按「查阅顺序」定代际，再按该代 schema 核对属性名、类型、必填与引用。混写、自行更正拼写（如 `PrefessionalService`）、套用另一代参数类型、业务 `Ref` 指向仅供 `Conditions` 的开关，到对应专题修正。
2. 核对地域与取值：栈地域、必填、取值、单位、枚举、参数类型与组合依赖逐项核对；不要新增旧版地域属性或把 WAF3 分组改成地域 ID 后重试。
3. 核对售卖与共存：旧版停售拒购、同账号 2.0/3.0 不共存、WAF3 唯一性报错均不是字段错误；唯一性报错是复用信号，先按复用专题或旧版专题处理存量，再回模板。

输入/输出报错逐个资源核对：显式绑定优先于命名规则，`Ref`/`Fn::GetAtt` 不得误用另一资源输入；输出只取该资源创建支持的返回属性，不用只读查询返回项；清单不一致先按同页示例或 `GetResourceType` 核实。

## 按需专题与导航

- 复用已有 WAF3 实例、`IgnoreExisting` 与栈生命周期：[WAF 3.0 实例复用与栈生命周期](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)
- 新购计费、版本、订阅、付款续费与地域：[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)
- WAF3 字段、参数与输出核对：[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)
- 防护模块、容量扩展与 API 安全地域：[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)
- 沙箱、流量高峰与当前计费：[WAF 3.0 实例沙箱与流量高峰排查](knowledge://clouds/aliyun/products/waf/waf-instance-sandbox.md)
- 旧版模板维护：[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)
- 按域名开启日志采集：[按域名开启 WAF 日志采集](knowledge://clouds/aliyun/products/waf/waf-domain-logging.md)
- 产品导航：[产品索引](knowledge://clouds/aliyun/products/index.md)
- 调用方未给全条件函数与操作数顺序，或需嵌套栈、多资源编排等未覆盖模板结构时，读[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；需 `AssociationProperty`、Label、参数分组等控制台元数据时读[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。调用方已给全条件写法、参数 `Type`/取值限制/`NoEcho` 与输出引用，或限定只写指定字段时，以调用方要求为准，不读这两页、不补通用元数据。
