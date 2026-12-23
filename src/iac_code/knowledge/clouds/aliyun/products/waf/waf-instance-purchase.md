# WAF 3.0 实例购买与计费选择

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于用 `ALIYUN::WAF3::Instance` 在栈内新建实例、或在已有实例的账号中部署栈时，确定计费、版本、订阅时长、地域分组与复用策略。维护旧版 `ALIYUN::WAF::Instance` 模板（停售、共存升级、套餐代码与跨版本差异）只需[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)，不必读完本页。防护模块与容量扩展见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)。属性依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)。

## 计费方式：PayType（string，必填）

- 官方规范取值为 `Subscription`（包年包月）与 `PayAsYouGo`（按量付费）。业务判断（[WAF 3.0 计费概述](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/overview-7)）：预算制、业务稳定、中长期使用选包年包月，预付费按购买周期结算；短期、临时或用量波动大的业务选按量付费，后付费按实际用量每天结算一次（以 UTC+8 为准），以 SeCU 为统一计量单元（1 SeCU = 0.05 元），可搭配预付费 SeCU 资源包降低成本，无需续费。
- 官方 schema 的 AllowedValues 还接受 `PostPaid`、`PrePaid`、`PayOnDemand` 等历史别名（常见示例，完整列表以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)或 `GetResourceType` 为准）；模板规范写法用 `Subscription`/`PayAsYouGo`。调用方要求入口参数覆盖官方完整枚举时，按 schema 完整 AllowedValues 核对，不能只列两个规范值。

## 版本：WafVersion（string，可选）

- ROS 枚举为 `Basic`、`Pro`、`Enterprise`、`Ultimate`；各版本功能对比见[版本功能对比与选型](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/editions)。
- [Agentic WAF 发布公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-agentic-waf-release-notice)：自 2026-11-13 18:00（UTC+8）起，新购包年包月实例统一为 Agentic WAF，按版本以固定月总价购买、不可拆分；包年包月基础版停止新购、入口下线，存量实例可继续使用或按需升级至对应 Agentic WAF 版本；存量按量付费实例统一升级为 Agentic WAF，新增能力（Agentic 防护规则与 AI Engine）按 Credit 与 SeCU 计量。新购包年包月栈不要把 `WafVersion` 默认写成 `Basic`；schema 仍接受某枚举或属性组合，不代表当前可购，售卖状态以公告与售卖页为准。
- 各版本内含 QPS 与域名额度差异大（常见示例：高级版版本内 2000 QPS、5 个域名；企业版版本内 5000 QPS、10 个域名），扩展容量前先按[版本功能对比](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/editions)核对对应版本额度，不要按 schema 范围上限估算免费额度。

## 订阅时长与支付（包年包月场景）

- `Period`（integer）× `PeriodUnit`（string）必须匹配：`PeriodUnit` 为 `Month` 时 `Period` 取 1、3、6；为 `Year` 时取 1、2、3。schema 对 `Period` 的 AllowedValues [1, 2, 3, 6] 是两种单位的并集，不是任意组合都合法（如 Month × 2 非法）。
- `PeriodUnit` 官方默认值 `Month`（AllowedValues：`Month`、`Year`）；需要订阅时长时显式给出单位与时长，不要依赖默认值省略。
- `AutoPay`（boolean）：是否自动支付订单，官方 schema 默认值 `false`。`AutoRenew`（boolean）：预付费实例是否自动续费，仅适用包年包月场景。

## 地域分组：Region（string，必填）

- AllowedValues：`ChineseMainland`（中国内地）、`OutsideChineseMainland`（非中国内地）。官方判断规则：源站部署在中国内地选 `ChineseMainland`，源站在非中国内地选 `OutsideChineseMainland`；支持智能地域选择。官方描述列举中国内地各地域及中国（香港）、新加坡、马来西亚（吉隆坡）、美国（硅谷）、德国（法兰克福）等可用区域，完整列表以官方资源文档为准。
- 该属性取分组枚举值，不是具体部署地域 ID；不得填入 `cn-hangzhou` 这类地域 ID，也不得假定地域 ID 类参数的候选值满足该枚举。服务地域分组独立于资源栈部署地域，两者不要互相替代。该分组规则只适用 `ALIYUN::WAF3::Instance`，不能套用到旧版 `ALIYUN::WAF::Instance`；旧版支持地域与存量模板地域核对步骤见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。
- 源站位置分组不是地域选择的全部后果：开启 `ApiSecurity` 时，地域选择还涉及内容分析授权与服务部署/数据处理位置，不能只按源站位置分组作合规结论；中国内地条件与非中国内地未核实边界见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)「API 安全的授权与数据处理地域」。

## 复用已有实例还是同栈新建：IgnoreExisting（boolean，可选）

- `false`（官方默认值）：ROS 执行唯一性检查，账号内已存在 WAF3 实例则创建报错。适合要求由本栈唯一新建实例的场景。
- `true`：不检查唯一性；已存在 WAF3 实例时忽略创建过程；若该实例不是由 ROS 创建的，更新和删除阶段也会被忽略，即被复用实例不受栈生命周期管理。
- 设计判断：账号内已有可复用的 WAF3 实例时，优先在 WAF 侧直接接入新的防护对象，不重复购买；确需模板兼容「实例已存在」的环境时显式设 `IgnoreExisting: true`，并确认复用实例不受栈管理。要求栈内唯一新建时保持 `false`。

## 计费功能调整对属性的影响

沙箱触发、解除与「保护阈值还是弹性 QPS」的排查取舍见[WAF 3.0 实例沙箱与流量高峰排查](knowledge://clouds/aliyun/products/waf/waf-instance-sandbox.md)；本页保留计费调整与购买边界。[官方计费功能调整公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/announcement-notice-on-adjustments-to-waf-billing-features)（自 2026-05-28 00:00:00 起逐步对新购与存量用户生效）：

- 包年包月：弹性后付费 QPS 默认开启且不支持手动关闭；实际 QPS 超出已购规格（版本内 QPS 与扩展 QPS 之和）时产生后付费账单，未超出则不受影响。
- 按量付费：流量计费保护阈值功能取消，统一按实际 QPS 生成账单；QPS 超用进入沙箱的机制取消，统一设定最高保障水位（中国内地 100,000 QPS、非中国内地 50,000 QPS）。
- schema 仍保留 `ElasticQps`（integer，范围 0–60000）与 `TrafficBillingProtectionThreshold`（integer，范围 1000–100000）。模板中仍声明这些属性时按 schema 范围核对，但不要假设阈值仍能封顶账单、或弹性 QPS 仍可手动关闭；当前计费行为以公告与官方文档为准。

## 退订与关闭边界

依据[官方退订说明](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/unsubscription-policy)：

- 退订仅针对包年包月实例；按量付费实例可直接关闭，关闭后 T+1 天起不再计费。
- 退订与关闭都会释放实例，操作前必须把全部 Web 流量从 WAF 切回源站，否则请求无法被正常转发、网站无法访问。
- 开启多云/混合云防护、Bot 管理（Web/APP）、重保场景包或 API 安全的包年包月实例，暂不支持控制台自助退订。

## 结构、输出与更新行为

- 已核实属性均位于 `Properties` 顶层（`Properties.<属性名>`），为扁平结构，不含嵌套配置对象或列表项；涉及嵌套字段先查官方 schema，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 属性类型分组（官方 schema 已核实部分，非完整属性表）：string 为 `PayType`、`Region`、`PeriodUnit`、`WafVersion`；integer 为 `Period`、`LogStorage`、`QpsExtension`、`ElasticQps`、`AdditionalProtectionNodes`、`DomainsExtension`、`ExclusiveIPAddress`、`TrafficBillingProtectionThreshold`；boolean 为 `ApiSecurity`、`AutoPay`、`AutoRenew`、`BotWebProtection`、`BotAppProtection`、`FraudDetection`、`IgnoreExisting`、`IntelligentLoadBalancing`、`LogService`。经参数传入时参数 `Type` 与属性类型一致：boolean 用 `Boolean`、integer 用 `Number`、string 用 `String`，不要用 `String` 承载开关或把布尔写成 `Number`（参数语法见[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。未列出的属性按官方资源文档或 `GetResourceType` 核对，不据本分组推断完整属性表。
- 已确认可用输出仅 `InstanceId`，后续防护配置可从本实例资源读取该输出，例如 `{"Fn::GetAtt": ["<WAF3实例资源>", "InstanceId"]}`。实例状态等只读信息按对应查询接口自身支持的返回属性核对，不能当作本创建资源的输出属性。
- 保留调用方对 `ALIYUN::WAF3::Instance` 的参数绑定。`Properties` 中引用外部参数的 `Ref` 指向 `Parameters` 下对应的参数名，例如 `PayType: {Ref: PayType}`，不能引用正在创建的实例本身。下游 `Fn::GetAtt` 的第一个参数是 `Resources` 下的实例逻辑 ID，第二个是 `InstanceId`。不要混用旧版 `ALIYUN::WAF::Instance` 的输入、只读查询返回项或仅供 `Conditions` 使用的交付开关。
- 必填外部输入由省略 `Default` 表达：创建资源栈时未传值且未定义默认值，ROS 即报错；`Required` 仅影响控制台前端必填展示，不参与参数校验，不能替代省略 `Default`（[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。调用方要求「无默认值的必填参数」时，参数定义只写其要求的字段（如 `Type` 与指定的 `AllowedValues`），不要额外添加 `Required` 等未要求字段。该约束仅针对参数定义内部字段与附加的条件、依赖、元数据、策略，不豁免模板格式骨架：顶层 `ROSTemplateFormatVersion`（必选，当前 `2015-09-01`）在调用方要求「仅使用指定字段」时仍须保留（[官方模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)）。「指定的取值限制用 AllowedValues」指调用方逐项列出的限制，不是把官方 schema 约束镜像进参数：调用方未列出具体取值时，不要仅因官方定义存在枚举/范围就补写 `AllowedValues`（官方约束用于核对业务取值合法性，不改写参数定义）；仅当调用方明确要求覆盖官方完整枚举时，才按 schema 完整 AllowedValues 核对。
- 官方属性表对全部属性（含 `PayType`、`Region`、`Period`、`PeriodUnit`、`AutoPay`、`FraudDetection`、`IgnoreExisting`、`LogStorage` 等）均标注「允许更新：否」。不要假设变更配置可通过栈内更新完成；调整配置前查官方属性表或 ROS `GetResourceType` 确认处理方式（如是否触发替换或中断）。

## 易错边界与失败归因

分诊顺序见[产品入口](knowledge://clouds/aliyun/products/waf/waf.md)，本页只列 WAF3 侧归因：

- 模板侧（改模板）：`Region` 填部署地域 ID、`Period` 与 `PeriodUnit` 组合非法、必填 `PayType`/`Region` 缺失、混入旧版属性、输出取非 `InstanceId` 属性或把只读查询返回项当创建输出、假设属性可栈内原地更新，按上文对应小节修正。
- 账号与售卖侧（先处理存量或复用）：`IgnoreExisting` 为 `false` 时账号已有实例触发唯一性报错、新购 `WafVersion: Basic` 被拒、同账号 2.0 与 3.0 共存冲突（见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)）；改字段名或重试无效，唯一性报错是复用信号。`IgnoreExisting: true` 时被忽略的已有实例不随栈更新、删除。
