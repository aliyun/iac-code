# 旧版 WAF 实例模板维护（ALIYUN::WAF::Instance）

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页仅适用于维护或核对存量旧版 WAF 模板。WAF 2.0 已于 2022-10-31 公测结束后停止新购（[官方公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-3-0-released-and-waf-2-0-end-of-sale)），实际新购需求使用 `ALIYUN::WAF3::Instance`，见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)。ROS 资源仍描述创建操作，不代表旧版产品恢复销售。

## 与 WAF 3.0 的关系

同一阿里云账号 ID 下 WAF 2.0 与 3.0 不能共存；存量 2.0 实例可继续使用、续费或升级规格，并可通过官方自助升级工具升级到 3.0（同上公告）。仍有 2.0 实例的账号计划新建 WAF3 实例时，先处理旧实例的升级或迁移，再声明 `ALIYUN::WAF3::Instance`。

## 存量预付费套餐代码识别

仅在处理存量 WAF 2.0 预付费模板时识别套餐，核对顺序是：先以资源的 `Type` 确认为 `ALIYUN::WAF::Instance`，再确认 `SubscriptionType` 为 `Subscription`，最后完整匹配 `PackageCode`；不要先按代码中的数字判断产品代际。依据[旧版实例官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance)，`PackageCode` 是必填 string，代码与档位的对应关系为：

- `version_basic_advanced` → 基础进阶版。
- `version_3` → 高级版。
- `version_4` → 企业版。
- `version_5` → 旗舰版。
- `version_exclusive_cluster` → 独享版。

必须匹配完整代码。`version_3` 中的 `3` 不表示 WAF 3.0，它仍是 WAF 2.0 的高级版套餐代码，不能套用到 `ALIYUN::WAF3::Instance` 的 `WafVersion`。上述对照只服务于存量旧版预付费模板的套餐识别与核对，不能据代码推断当前可购状态、防护能力或免费额度，也不据此推衍各档位的 QPS、域名等额度或新的升级、迁移方案。

旧版的 `SubscriptionType` 仅支持 `Subscription`（预付费），不是 WAF3 的 `PayType`，不能改成 `PayAsYouGo`。`Period` 与 `RenewPeriod` 均为 string，单位为月；`RenewalStatus` 取 `AutoRenewal` 或 `ManualRenewal`（默认值），设为 `AutoRenewal` 时必须指定 `RenewPeriod`。

## 属性体系与资源依赖

属性类型、完整约束与官方示例见同一[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)；本页只保留会影响存量选型、配置和核对的条件：

- 必填属性为 10 个 string 型套餐/规格参数，均位于 `Properties` 顶层：`BigScreen`、`ExclusiveIpPackage`、`ExtBandwidth`、`ExtDomainPackage`、`LogStorage`、`LogTime`、`PackageCode`、`PrefessionalService`、`SubscriptionType`、`WafLog`。
- `PrefessionalService` 是官方原文拼写（不是 `ProfessionalService`），属性名必须逐字与 schema 一致，不得自行「更正」。
- 可选属性为 string 型的 `Period`、`RenewPeriod`、`RenewalStatus`。官方属性表将本资源全部属性（含必填与可选）均标为不允许更新，维护既有栈时不要假设可以原地修改。
- `LogStorage` 的取值为 `3`、`5`、`10`、`20`、`50`、`100`，单位 TiB；`LogTime` 取 `180` 或 `360`，单位天。其余未列出的规格细节按官方资源文档核对。
- 扩展类输入是数量或带宽，不是开关：`ExtDomainPackage` 为域名扩展包数量（官方取值范围 0~1000）、`ExclusiveIpPackage` 为域名独享资源包数量（0~100）、`ExtBandwidth` 为带宽扩展包（0~20,000，单位 Mbps），三者均为必填 string。排查存量模板时不要写成 `true`/`false` 或布尔类型，也不要按 `PackageCode` 档位反推扩展额度；范围与单位以官方资源文档为准。
- 取值易错点：`BigScreen` 取 `0`（不开启）、`1`（单屏）、`all`（多屏），是三态字符串开关而非布尔；`WafLog`、`PrefessionalService` 取字符串 `true`/`false`，不是 ROS 布尔类型。

## 存量模板的地域核对与不匹配决策

维护或核对存量 `ALIYUN::WAF::Instance` 模板，尤其准备按业务或源站所在地选择实例栈地域时，先做地域核对。[旧版实例官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance)正文明确：支持的地域为华东1（杭州）`cn-hangzhou`。这是该资源类型的服务支持地域，不是源站所在地；官方未列出的地域不能据现有资料承诺可部署。

核对顺序：

1. 以资源 `Type` 确认为 `ALIYUN::WAF::Instance`（旧版 WAF 2.0），而非 `ALIYUN::WAF3::Instance`。
2. 核对该资源所在栈的目标地域是否为 `cn-hangzhou`，并确认模板没有把地域当作本资源属性传入。本资源没有 `Region` 属性，官方支持地域仅 `cn-hangzhou`，不能通过新增 `Region`、`RegionId` 之类属性或改地域参数把支持地域扩展到其他地域。
3. 区分资源支持地域与源站所在地：前者是 WAF 实例资源可创建的地域，后者是被防护业务服务器的位置。该支持地域不要求源站在杭州；源站在其他地域不构成把旧版实例栈部署到其他地域的理由，也不能从实例地域反推源站位置或可接入范围。WAF3 的 `Region` 取 `ChineseMainland` / `OutsideChineseMainland` 分组并按源站位置选择，那是 WAF3 的规则，不能照搬到旧版（见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)）。
4. 地域一致时继续按本页其他小节核对套餐、预付费与续费输入；不一致时按下列边界处置，不要直接改地域重新部署，也不要把地域不匹配当作套餐或参数取值问题排查。

地域不匹配时的决策边界：

- 不能照搬 WAF3 的地域选项或分组枚举，也不能给本资源添加 `Region` 属性来「修复」地域。
- 不能假定创建后可改地域：上文属性体系已说明官方属性表将全部属性标为不允许更新，且本资源无地域属性；官方资源文档与停止新购公告均未给出创建后修改地域或跨地域迁移的能力，不得据此承诺。
- 先核对存量实例实际所在地域与可用维护方案：以 WAF 控制台实例信息或对应版本的实例查询接口核实实例地域、归属与状态，查询接口支持的返回项按其自身文档核对，不能当作本资源的 `Fn::GetAtt` 输出。停止新购公告给出的存量路径是继续使用、续费、升级规格或自助升级到 3.0（见上文「与 WAF 3.0 的关系」）；自助升级是版本升级，不是地域迁移依据。
- 业务确需其他地域的防护时属于新版选型问题：先处理同账号 2.0 与 3.0 不能共存的限制，再按购买专题规划 WAF3 栈，不在旧版模板层臆造地域能力。
- 实例实际地域与可用维护方案以官方资源文档、停止新购公告或官方支持确认为准；仍有跨地域诉求时先向官方支持核实，无法确认则标为未核实，不推断其他地域可部署或可迁移。

## 存量模板的输入核对

- 外部输入先遵循调用方对 `ALIYUN::WAF::Instance` 的显式绑定：已指定资源逻辑 ID 时，按“逻辑 ID + 属性原名”派生的参数名、`Properties` 中的 `Ref` 和下游 `Fn::GetAtt` 都必须以这个实际逻辑 ID 为基准；不要按产品名或类型短名自造另一个 ID，也不要只改 `Resources` 键而遗漏参数或输出引用。未显式指定参数名时，再按调用方命名规则从本资源属性原名派生。逐项核对参数类型和下游引用均对应该资源的属性，不得复用 `ALIYUN::WAF3::Instance` 的输入。仅供 `Conditions` 使用的条件/交付开关参数不是业务属性输入，业务属性的 `Ref` 不得指向这类开关；取值是否合法按该属性自身约束判断。无法确认的取值、默认值或更新行为，以官方资源文档或 ROS `GetResourceType`（`ResourceType` 传完整类型名）为准，不猜测。
- 上述套餐对照和取值说明用于存量识别与产品输入核对，不自动构成模板 `Parameters` 中的 `AllowedValues`。仅当调用方明确要求声明该项离散约束时才添加，值应来自其明确要求或所选资源 schema 的实际定义；例如明确要求限制 `PackageCode` 时，使用上述五个完整代码，而不是中文档位或 WAF3 的 `WafVersion`。调用方要求仅使用指定字段时，不得以文档存在取值说明为由自行增加 `AllowedValues`；范围、单位和默认值也不能转换为离散枚举。
- “无默认值的必填参数”通过不声明 `Default` 实现：调用方未传值且无默认值时，ROS 会报错。`Required` 仅控制前端是否显示必填，不参与参数验证（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），不能用它代替无 `Default` 的约束。调用方要求仅使用指定字段时，不额外添加 `Required` 等界面提示字段；逐参数核对 `Type`、命名以及明确要求的 `AllowedValues`、`NoEcho`，避免把界面效果误当作输入校验。

## 输出属性

`EndDate`、`InDebt`、`InstanceId`、`RemainDay`、`SubscriptionType`、`Trial` 均通过 `Fn::GetAtt` 从已声明的实例逻辑 ID 获取，其中 `SubscriptionType` 既是必填输入也是返回值。需要实例 ID 时读取 `InstanceId`，不要直接 `Ref` 资源，也不要把只读查询接口支持的其他返回项当成本资源输出。

## 跨版本同名字段差异（易错）

- `LogStorage`：本资源为必填 string，按上述离散取值以 TiB 计；WAF3 为可选 integer（3–150，单位 TB）。类型、必填性及取值体系均不得跨版本混用。
- `Period`：本资源为可选 string，单位为月；WAF3 为可选 integer，合法值随 `PeriodUnit` 变化，见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)。
- 属性体系不可互通：不得把 `PackageCode`、`BigScreen`、`SubscriptionType`、`RenewPeriod`、`RenewalStatus` 等旧版属性写入 `ALIYUN::WAF3::Instance`，也不得把 `PayType`、`Region`、`WafVersion`、`AutoRenew` 等 WAF3 属性写入本资源。`RenewalStatus` 与 `AutoRenew` 不是可互换的同义字段。
