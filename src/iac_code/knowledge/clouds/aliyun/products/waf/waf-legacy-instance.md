# 旧版 WAF 实例模板维护（ALIYUN::WAF::Instance）

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页仅用于维护或核对存量旧版 WAF 模板。WAF 2.0 已于 2022-10-31 公测结束后停止新购（[官方公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-3-0-released-and-waf-2-0-end-of-sale)），实际新购使用 `ALIYUN::WAF3::Instance`，见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)（下称购买专题）；ROS 资源仍描述创建操作，不代表产品恢复销售。维护或排查旧版模板通常只需本页与产品入口；仅 WAF3 新购、复用或需对照两代时才读购买专题。按入口分诊归因后，模板侧看「属性体系与资源依赖」「存量模板的输入核对」「跨版本同名字段差异」，账号与售卖侧看「与 WAF 3.0 的关系」，地域不符看「存量模板的地域核对」。

## 与 WAF 3.0 的关系

同一阿里云账号 ID 下 WAF 2.0 与 3.0 不能共存；存量 2.0 实例可继续使用、续费或升级规格，并可通过官方自助升级工具升级到 3.0（同上公告）。仍有 2.0 实例的账号要新建 WAF3 实例时，先完成旧实例升级或迁移，再声明 `ALIYUN::WAF3::Instance`；改字段名或重试绕不过该限制。

## 存量预付费套餐代码识别

核对顺序：先以 `Type` 确认为 `ALIYUN::WAF::Instance`，再确认 `SubscriptionType` 为 `Subscription`，最后完整匹配 `PackageCode`，不要按代码中的数字判断代际。依据[旧版实例官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance)，`PackageCode` 为必填 string，代码与档位一一对应：`version_basic_advanced` 基础进阶版、`version_3` 高级版、`version_4` 企业版、`version_5` 旗舰版、`version_exclusive_cluster` 独享版。

`version_3` 中的 `3` 不表示 WAF 3.0，它仍是 WAF 2.0 的高级版套餐代码，不能套用到 `ALIYUN::WAF3::Instance` 的 `WafVersion`。该对照只用于存量套餐识别，不能据代码推断当前可购状态、防护能力、免费额度或各档位 QPS/域名额度，也不据此推衍升级迁移方案。

## 属性体系与资源依赖

完整属性表、约束与官方示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)。共 13 个属性（10 必填 + 3 可选），全部标注不允许更新；类型与参数结论见产品入口「核心选型」。所引 `GetResourceType` 摘要未为这些属性附带 `AllowedValues`/`Range` 元数据，取值约束以官方正文为准。

- 必填 10 个，均位于 `Properties` 顶层：`BigScreen`、`ExclusiveIpPackage`、`ExtBandwidth`、`ExtDomainPackage`、`LogStorage`、`LogTime`、`PackageCode`、`PrefessionalService`、`SubscriptionType`、`WafLog`。`PrefessionalService` 是官方原文拼写（不是 `ProfessionalService`），属性名必须逐字与 schema 一致，不得自行「更正」。
- 可选 3 个 string：`Period`、`RenewPeriod`、`RenewalStatus`。
- 付费与续费：`SubscriptionType` 仅 `Subscription`（预付费），不是 WAF3 的 `PayType`，不能改成 `PayAsYouGo`；`Period`、`RenewPeriod` 单位为月；`RenewalStatus` 取 `AutoRenewal` 或 `ManualRenewal`（默认值），设为 `AutoRenewal` 时必须指定 `RenewPeriod`。
- 日志：`LogStorage` 取 `3`、`5`、`10`、`20`、`50`、`100`，单位 TiB；`LogTime` 取 `180` 或 `360`，单位天。
- 扩展类输入是数量或带宽，不是开关：`ExtDomainPackage` 域名扩展包数量（0~1000）、`ExclusiveIpPackage` 域名独享资源包数量（0~100）、`ExtBandwidth` 带宽扩展包（0~20,000，单位 Mbps），不要按 `PackageCode` 档位反推扩展额度。
- 开关取值语义：`BigScreen` 取 `0`（不开启）、`1`（单屏）、`all`（多屏）；`WafLog`、`PrefessionalService` 取 `true`/`false`。

## 存量模板的地域核对

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance)正文明确支持地域为华东1（杭州）`cn-hangzhou`。这是资源的服务支持地域，不是源站所在地：不要求源站在杭州，源站在其他地域也不构成把旧版实例栈部署到其他地域的理由，不能从实例地域反推源站位置或可接入范围，官方未列出的地域不能据现有资料承诺可部署。

核对顺序：先以 `Type` 确认为 `ALIYUN::WAF::Instance` 而非 `ALIYUN::WAF3::Instance`，再核对栈目标地域是否为 `cn-hangzhou`，并确认模板没有把地域当作本资源属性传入。本资源无 `Region` 属性，不能新增 `Region`/`RegionId` 或改地域参数来扩展支持地域，也不能照搬 WAF3 按源站位置选 `ChineseMainland`/`OutsideChineseMainland` 的分组规则（见购买专题）。地域一致时继续核对套餐、预付费与续费输入；不一致时按下列边界处置，不要直接改地域重新部署，也不要把地域不匹配当作套餐或取值问题排查。

- 不能假定创建后可改地域：全部属性不允许更新且本资源无地域属性，官方资源文档与停售公告均未给出创建后修改地域或跨地域迁移的能力。
- 先以 WAF 控制台实例信息或对应版本的实例查询接口核实存量实例的地域、归属与状态；查询接口返回项按其自身文档核对，不能当作本资源 `Fn::GetAtt` 输出。公告给出的存量路径是继续使用、续费、升级规格或自助升级到 3.0；自助升级是版本升级，不是地域迁移依据。
- 业务确需其他地域防护时属于新版选型问题：先处理同账号 2.0 与 3.0 不能共存的限制，再按购买专题规划 WAF3 栈，不在旧版模板层臆造地域能力。实例实际地域与可用维护方案以官方资源文档、停售公告或官方支持确认为准，跨地域诉求无法确认时标为未核实。

## 存量模板的输入核对

- 保留调用方对旧版实例的参数绑定。`Properties` 中引用外部参数的 `Ref` 指向 `Parameters` 下对应的参数名，不能引用实例自身或误用 `ALIYUN::WAF3::Instance` 的输入。下游 `Fn::GetAtt` 依次指定 `Resources` 下的实例逻辑 ID 和本资源支持的输出名。重命名实例后同步检查下游引用。
- 仅供 `Conditions` 使用的条件/交付开关参数不是业务属性输入，业务属性的 `Ref` 不得指向这类开关；取值是否合法按该属性自身约束判断。
- 套餐对照与取值说明不自动构成 `Parameters` 的 `AllowedValues`：限制 `PackageCode` 时用上述五个完整代码，不是中文档位或 WAF3 的 `WafVersion`；范围、单位和默认值不能转换为离散枚举。参数命名、默认值与元数据按调用方要求及[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)核对。

## 输出属性

可用输出为 `EndDate`、`InDebt`、`InstanceId`、`RemainDay`、`SubscriptionType`、`Trial`，均通过 `Fn::GetAtt` 从已声明的实例逻辑 ID 获取，其中 `SubscriptionType` 既是必填输入也是返回值。需要实例 ID 时读取 `InstanceId`，不要直接 `Ref` 资源。

清单不一致时的核对路径：[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)的「返回值」小节只列 `SubscriptionType`、`InstanceId`、`EndDate`，而同页官方 JSON/YAML 示例的 `Outputs` 与 `GetResourceType` 属性摘要都给出上述 6 项。不要仅因某属性未列入「返回值」小节就判定输出不存在，也不据此虚构其他输出；存疑时以同页官方示例或 `GetResourceType`（`ResourceType` 传完整类型名）的实际返回为准。

语义不要混用：`EndDate` 是实例到期时间，`InDebt` 表示实例是否欠费，`Trial` 表示是否试用版，`RemainDay` 是官方示例所述的 WAF 试用版可用天数，不是包年包月剩余天数；需要到期时间用 `EndDate`。只读查询接口（如 `DescribeInstanceInfo`）的返回项按其自身文档核对，不能当作本资源 `Fn::GetAtt` 输出。

## 跨版本同名字段差异（易错）

- `LogStorage`：本资源为必填 string，按上述离散取值以 TiB 计；WAF3 为可选 integer（3–150，单位 TB）。类型、必填性与取值体系不得跨版本混用。
- `Period`：两代同名，不能据其判断代际；本资源为可选 string，单位为月；WAF3 为可选 integer，合法值随 `PeriodUnit` 变化，见购买专题。
- 不得把 `PackageCode`、`BigScreen`、`SubscriptionType`、`RenewPeriod`、`RenewalStatus` 等旧版属性写入 `ALIYUN::WAF3::Instance`，也不得把 `PayType`、`Region`、`WafVersion`、`AutoRenew` 等 WAF3 属性写入本资源；`RenewalStatus` 与 `AutoRenew` 不是可互换的同义字段。
