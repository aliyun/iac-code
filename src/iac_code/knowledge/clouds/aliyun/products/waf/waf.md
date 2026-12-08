# Web应用防火墙（WAF）

本页适用于阿里云 ROS 原生模板的生成与离线校验，覆盖 WAF 的两个资源类型：`ALIYUN::WAF3::Instance`（WAF 3.0）与 `ALIYUN::WAF::Instance`（旧版 WAF）。字段、类型、枚举与范围依据官方 ROS 资源文档的离线属性摘要整理，属性名、枚举与 URL 保持官方原文（见文末「官方来源」）。本页仅支撑模板编写与离线校验，不表示库存、配额、权限、部署或运行时健康已验证。本页路径：`knowledge://clouds/aliyun/products/waf/waf.md`。

## 导航

- 产品与专题导航：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践（条件部署、嵌套栈等）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（AssociationProperty、Label、分组）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

页内章节：资源选型与版本差异 → ALIYUN::WAF3::Instance → ALIYUN::WAF::Instance → 典型场景 → 通用模板规则 → 查询顺序与重试 → 必要校验与能力边界 → 官方来源。

## 资源选型与版本差异

- `ALIYUN::WAF3::Instance` 对应 WAF 3.0（官方 `WafVersion` 属性描述为「WAF 3.0 的版本」）：必填属性仅 `PayType`、`Region` 两个，计费、地域归属、规格与功能以枚举/数值/布尔属性表达；已确认可用输出为 `InstanceId`。
- WAF 2.0 已停止新购。`ALIYUN::WAF::Instance` 适用于核对旧版模板：必填属性为 10 个 string 型套餐/规格参数（如 `PackageCode`、`SubscriptionType`），属性体系与 WAF3 完全不同；输出包含 `InstanceId`、`EndDate` 等。
- 两类资源不可混用：同一实例需求按用户明确指定选定其中一个资源类型声明，不得互相替代；不得把 `PayType`、`Region`、`WafVersion` 等 WAF3 属性写入 `ALIYUN::WAF::Instance`，也不得把 `PackageCode`、`BigScreen` 等旧版属性写入 `ALIYUN::WAF3::Instance`。
- `SubscriptionType` 在旧版 WAF 中既是必填属性也是可用输出属性；WAF3 无此属性。
- 同名字段跨版本差异（易错）：

| 字段 | ALIYUN::WAF3::Instance | ALIYUN::WAF::Instance |
| --- | --- | --- |
| LogStorage | integer，可选，范围 3–150 | string，必填，摘要未给出取值约束 |
| Period | integer，可选，AllowedValues [1, 2, 3, 6]，合法值随 PeriodUnit 变化 | string，可选，摘要未给出取值约束 |

- 上述资源类型约束只适用于这两种 WAF 资源；编辑既有模板时不得据此删除其他非目标资源。
- 两个资源的已核实属性均位于 `Properties` 顶层，完整属性路径为 `Properties.<属性名>`，为扁平结构，不含嵌套配置对象或列表项。任务涉及嵌套字段时，先查询官方 schema 确认完整属性路径，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## ALIYUN::WAF3::Instance（WAF 3.0 实例）

### 必填属性

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| PayType | string | 计费方式。规范取值 `PayAsYouGo`（按量付费）、`Subscription`（订阅/预付费），生成模板优先使用规范取值。官方 AllowedValues 共 15 个，须逐字取值：PayAsYouGo、PostPaid、PayOnDemand、Postpaid、PostPay、Postpay、POSTPAY、POST、Subscription、PrePaid、Prepaid、PrePay、Prepay、PREPAY、PRE，即两类计费方式的多种拼写与大小写变体均被接受。 |
| Region | string | WAF 服务地域分组。AllowedValues：`ChineseMainland`（中国内地）、`OutsideChineseMainland`（非中国内地）。官方描述列举中国内地地域、中国（HK）、新加坡等可用区域；该属性取上述枚举值，不是 `cn-hangzhou` 这类具体地域 ID，不得填入部署地域 ID，也不得假定地域 ID 类参数的候选值满足该枚举。 |

### 可选属性

仅在用户要求、必填或条件必填时写入，不主动补齐可选默认值；启用条件见各条说明与「条件规则」。

计费与订阅：

| 属性 | 类型 | 约束与适用条件 |
| --- | --- | --- |
| WafVersion | string | WAF 3.0 版本。ROS 枚举为 `Basic`、`Pro`、`Enterprise`、`Ultimate`。自 2026 年 11 月 13 日起，包年包月基础版停止新购，存量实例可继续使用 |
| Period | integer | 订阅时长。AllowedValues [1, 2, 3, 6]；合法子集受 PeriodUnit 约束，见「条件规则」；适用包年包月场景 |
| PeriodUnit | string | 订阅时长单位。AllowedValues：Month、Year；官方默认值 Month（仅为官方说明，生成模板时不主动写入默认值） |
| AutoPay | boolean | 是否自动支付账单，默认 `false` |
| AutoRenew | boolean | 预付费实例是否自动续费，适用 Subscription 场景 |
| ElasticQps | integer | 范围 0–60000。弹性 QPS 配额，以产品版本和计费配置的支持范围为准 |
| TrafficBillingProtectionThreshold | integer | 范围 1000–100000。按量付费 WAF 3.0 的流量计费保护阈值；官方描述该保护功能自动启用，用于防止异常高额账单 |

规格与扩展：

| 属性 | 类型 | 约束与适用条件 |
| --- | --- | --- |
| QpsExtension | integer | 范围 0–30000。扩展 QPS |
| AdditionalProtectionNodes | integer | 范围 0–500。扩展防护节点；官方描述：每个防护集群至少两个防护节点，每节点提供最高 5,000 QPS 的 HTTP 防护能力（完整说明以官方文档为准） |
| DomainsExtension | integer | 范围 0–5000。扩展域名数；当实际接入域名数超出版本内含免费域名额度时使用 |
| ExclusiveIPAddress | integer | 范围 0–100。独享 IP 地址数量 |

防护功能与日志：

| 属性 | 类型 | 约束与适用条件 |
| --- | --- | --- |
| BotWebProtection | boolean | Web 应用防护的 Bot 管理模块 |
| BotAppProtection | boolean | App 防护的 Bot 管理模块 |
| ApiSecurity | boolean | API 安全，检测具有指定特征的响应以判断是否发生数据泄露 |
| FraudDetection | boolean | 欺诈检测；仅在启用 Bot 管理模块后才可启用（条件依赖） |
| IntelligentLoadBalancing | boolean | WAF 实例智能负载均衡 |
| LogService | boolean | 是否启用 WAF 实例日志服务 |
| LogStorage | integer | 范围 3–150。日志存储容量；与布尔开关 LogService 是不同属性，且与旧版资源的同名 string 属性含义不同 |

创建行为：

| 属性 | 类型 | 约束与适用条件 |
| --- | --- | --- |
| IgnoreExisting | boolean | 是否忽略已存在的 WAF3 实例。False：ROS 执行唯一性检查，若已存在 WAF3 实例则报错；True：忽略已有实例 |

### 条件规则

- `Period` × `PeriodUnit`：`PeriodUnit` 为 `Month` 时 `Period` 合法取值为 1、3、6；为 `Year` 时合法取值为 1、2、3。schema 的 AllowedValues 为 [1, 2, 3, 6]，但必须满足与单位对应的子集。
- `FraudDetection` 仅在启用 Bot 管理模块（`BotWebProtection` / `BotAppProtection`）后才能开启。
- `IgnoreExisting` 为 `False` 时，ROS 执行唯一性检查，若已存在 WAF3 实例则报错。
- `Period`、`PeriodUnit`、`AutoRenew` 适用于包年包月（`PayType` 为 `Subscription`）场景；`TrafficBillingProtectionThreshold` 用于按量付费实例的计费保护。包年包月的弹性后付费 QPS 与按量付费计费项分别核对。

### 输出属性

- `InstanceId`：实例 ID，通过 `{"Fn::GetAtt": ["<Waf实例逻辑ID>", "InstanceId"]}` 获取，可供后续防护配置引用。当前已确认的可用输出仅此一项；需要其他输出属性时查询官方 schema 确认。

### 可更新性

离线官方摘要未给出各属性的更新行为（UpdateType），也未给出除 `PeriodUnit` 外可选属性的默认值。需要判断属性更新是否触发替换或中断、或需要确认默认值时，应查询官方资源文档或 ROS `GetResourceType` 确认；无法确认时在交付说明中明示，不得臆断。

## ALIYUN::WAF::Instance（旧版 WAF）

### 必填属性（全部 string，位于 Properties 顶层）

`BigScreen`、`ExclusiveIpPackage`、`ExtBandwidth`、`ExtDomainPackage`、`LogStorage`、`LogTime`、`PackageCode`、`PrefessionalService`、`SubscriptionType`、`WafLog`。

- `SubscriptionType`：实例的订阅类型（与官方属性描述一致）。
- `PrefessionalService` 为官方原文拼写（不是 `ProfessionalService`），属性名必须逐字与 schema 一致，不得自行更正。
- 此处 `LogStorage` 为必填 string，与 WAF3 的可选 integer（3–150）不同，不得跨版本混用。
- 离线摘要未给出上述字段的取值枚举、范围与详细说明；任务需要具体取值时，以官方 ROS 资源文档核实结果或调用方提供为准，任务未给出且必需时查询官方 schema 确认，无法确认则向用户说明，不得猜测取值或虚构默认值。

### 可选属性（string）

`Period`、`RenewPeriod`、`RenewalStatus`。摘要未给出取值约束；需要时查询官方文档确认。

### 输出属性

`EndDate`、`InDebt`、`InstanceId`、`RemainDay`、`SubscriptionType`、`Trial`，均通过 `Fn::GetAtt` 获取。

### 可更新性

同上：摘要未给出 UpdateType，涉及更新/替换行为时查询官方资源文档或 ROS `GetResourceType`，无法确认时明示。

## 典型场景：创建 WAF3 实例并输出 InstanceId

通过 ROS 模板创建 WAF 3.0 实例，并用 `Fn::GetAtt` 输出 `InstanceId`，供后续防护配置引用。以下示例声明按量付费实例，由调用方选择服务地域分组。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "WafRegion": {
      "Type": "String",
      "AllowedValues": [
        "ChineseMainland",
        "OutsideChineseMainland"
      ]
    }
  },
  "Resources": {
    "WafInstance": {
      "Type": "ALIYUN::WAF3::Instance",
      "Properties": {
        "PayType": "PayAsYouGo",
        "Region": {
          "Ref": "WafRegion"
        }
      }
    }
  },
  "Outputs": {
    "WafInstanceId": {
      "Label": "WAF 实例 ID",
      "Value": {
        "Fn::GetAtt": [
          "WafInstance",
          "InstanceId"
        ]
      }
    }
  }
}
```

- `WafRegion` 是服务地域分组，独立于资源栈部署地域。
- 示例仅写入必填属性 `PayType`、`Region`；可选能力（如 `WafVersion`、日志、Bot 管理）仅在用户要求或条件必填时按启用条件补充。预付费场景可将 `PayType` 设为 `Subscription`，并按需配合 `Period`/`PeriodUnit`（注意 `Period` 合法值随 `PeriodUnit` 变化）。
- 输出的 `Fn::GetAtt` 目标必须是已声明资源的逻辑 ID，属性名必须是该资源类型的合法输出。相关防护资源类型不在本页范围内，需要时查询对应官方资源文档。

## 通用模板规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或以示例名称替代。本页不固化任何场景的具体 ID，但这不豁免对当前用户命名要求的保留。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性：第一个元素必须是已声明资源的逻辑 ID，不能把参数或伪参数作为被取属性的资源；属性名必须在该资源类型的可用输出属性列表内。两个运算符的合法目标集合不同，不得合并为同一组规则。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；本页介绍的可选能力按所述启用条件使用。
- 用户以文字明确指定的资源模式、版本、规格及配套云服务选择，必须落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 每个资源显式声明 `Properties`。用条件（`Fn::Equals` + `Conditions`）控制资源与输出时，条件名、参数引用与生效范围均按用户指定执行。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户指定的字段和值填写。
- 用户指定的命名及未授权改动的部分必须保留。

## 查询顺序与重试

1. 先阅读本页与随任务提供的离线官方材料；已提供离线材料时直接使用，来源 URL 仅记录出处，不需要联网抓取。
2. 未覆盖或需精确核对的字段（枚举、默认值、嵌套结构、可更新性）→ `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`。
3. 仍不足 → `aliyun_doc_search`（ROS 传 `category_id=28850`），或查阅文末官方文档 URL。
4. 工具返回 "temporarily unavailable" 类临时错误：短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，退回本页已核实知识与任务给定值继续，不得把临时失败当作资源或 API 不受支持，也不得虚构字段。
5. 出现域名解析失败（如 `Temporary failure in name resolution`）说明网络不可用：不要反复重试网络类工具，直接使用离线知识。
6. 任务必需但经上述途径仍无法确认的字段，在交付说明中明确「未确认」，不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。

## 必要校验与能力边界

离线校验项：

- JSON 可解析；资源类型拼写正确；属性名与官方 schema 逐字一致（含 `PrefessionalService` 拼写）。
- 必填属性齐全；枚举、范围与条件组合合法（`PayType`、`Region`、`WafVersion`、`Period` × `PeriodUnit`、各 integer 范围、`FraudDetection` 依赖 Bot 管理模块）。
- `Ref` / `Fn::GetAtt` 目标合法：被引用的参数与资源均已声明，`Fn::GetAtt` 的属性是该资源类型的合法输出。
- 生成后回读模板文件，逐项核对用户指定的逻辑 ID、参数名、属性引用、条件用法及要求保留的内容未被改名或遗漏。

能力边界：本页知识仅支撑模板生成与离线校验，不证明库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::WAF3::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance
- `ALIYUN::WAF::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063
- [WAF 3.0 计费概述与新购版本](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/overview-7)
- [WAF 2.0 停止新购公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-3-0-released-and-waf-2-0-end-of-sale)
