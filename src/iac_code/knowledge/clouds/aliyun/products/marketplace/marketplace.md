# 云市场（Alibaba Cloud Marketplace）ROS 资源参考

本页路径：`knowledge://clouds/aliyun/products/marketplace/marketplace.md`。适用于在阿里云 ROS 原生模板中下单购买云市场商品，当前覆盖 `ALIYUN::MarketPlace::Order`。属性、必填性、枚举、范围与输出依据官方资源文档及随任务提供的 GetResourceType 离线属性摘要核对（见文末来源）；本页未覆盖的字段或版本差异，使用前应查询目标官方 schema。本页仅支持模板编写与离线校验，不验证商品库存、可购性、账号权限、订单支付或云端部署与运行时结果。

## 导航

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 模板结构与最佳实践（条件部署、常用函数、嵌套栈）。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：模板参数规范（AssociationProperty、Label、分组）。
- [index.md](knowledge://clouds/aliyun/products/index.md)：产品知识与专题导航。

## 资源用途与典型场景

- `ALIYUN::MarketPlace::Order`：在 ROS 模板中声明一笔云市场商品订单，创建资源即发起下单。以 `ProductCode`（商品编码）与 `SkuCode`（规格编码）定位所购商品及规格，二者必填、须对应同一商品，取值由调用方提供，通常做成 String 模板参数并用 `Ref` 引用；模板不固化具体商品编码。
- 该资源可独立声明，不强制依赖其他云资源；订单创建后用 `Fn::GetAtt` 获取输出属性 `OrderId`（订单标识），供 `Outputs` 或其他已声明资源使用。
- 条件下单：需要按环境或开关决定是否下单时，用 `Fn::Equals` 比较模式参数引用（`{"Ref": "<模式参数名>"}`）与期望值定义条件（Condition），并把同一 `Condition` 同时挂到订单资源和引用该资源的输出上，使资源与输出一致地创建或跳过，避免输出引用未创建的资源。条件部署详见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 属性与约束（Properties）

属性均位于资源的 `Properties` 下，表中给出完整属性路径。必填属性仅 `ProductCode` 与 `SkuCode`，其余均为可选。

| 属性路径 | 类型 | 必填 | 默认值 | 约束 |
| --- | --- | --- | --- | --- |
| `Properties.ProductCode` | string | 是 | 无 | 云市场商品编码 |
| `Properties.SkuCode` | string | 是 | 无 | 商品规格（SKU）编码 |
| `Properties.ChargeType` | string | 否 | `Prepaid` | 付费类型，取值限下方 AllowedValues 枚举 |
| `Properties.Duration` | number | 否 | 无 | 购买时长，Range：Min 1、Max 100；`ChargeType` 为 `Postpaid` 时忽略 |
| `Properties.PricingCycle` | string | 否 | 无默认值 | 计价周期，AllowedValues：`Month`、`Year`；`ChargeType` 为 `Postpaid` 时忽略 |
| `Properties.Quantity` | number | 否 | `1` | 购买数量 |
| `Properties.Preference` | map | 否 | 无 | 自定义参数；官方摘要未给出内部键结构，需要时查询官方 schema，不得臆测 |

`ChargeType` 完整 AllowedValues（区分大小写，按原文使用）：
`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`。

## 条件规则与易错点

- 官方“忽略 `Duration` 与 `PricingCycle`”的约束原文仅针对 `Postpaid`，此时写入这两个属性不生效，不应主动添加；枚举中其他后付费拼写是否同样适用该忽略规则，以官方 schema/文档核对为准，不做无证据推广。
- 预付费购买时长与周期由 `Duration` 与 `PricingCycle` 共同表达；`PricingCycle` 无默认值，不得默认为 `Month`；`Duration` 的计量单位及其与 `PricingCycle` 的对应关系未在离线摘要中给出，任务需要时查询官方 schema 确认。
- 不得凭记忆或类比其他产品臆测属性名：本资源官方摘要未列出 `PayPeriod`、`PayPeriodUnit`、`RenewPeriod`、`ExtraParams` 等字段；时长/周期仅用 `Duration`/`PricingCycle`，自定义参数仅用 `Preference`。`Preference` 的键值不得凭字段名或 API/SDK 参数推断 ROS 层级，未确认时查询目标官方 schema。
- 非法取值：`Duration` 超出 1–100、`PricingCycle` 不在 `Month`/`Year` 内、`ChargeType` 不在枚举内，均不符合属性约束。
- 可选属性（`ChargeType`、`Duration`、`PricingCycle`、`Preference`、`Quantity`）只在用户要求、必填或条件必填时写入，不主动补齐可选默认值；用户明确指定的取值即使等于服务默认值，也应显式写入对应属性。

## 输出（Fn::GetAtt）

- 官方摘要列出的可用输出属性仅 `OrderId`（订单标识），写法 `{"Fn::GetAtt": ["<资源逻辑ID>", "OrderId"]}`，可用于模板 `Outputs` 或其他已声明资源。
- `OrderId` 是输出属性，不是可写入 `Properties` 的输入属性；如需其他输出属性，先查 `GetResourceType` 确认，无法确认则明确说明。
- 输出引用的资源必须已在模板 `Resources` 中声明；资源带条件时，相关输出应使用同一条件，避免引用被跳过的资源。

## 最短局部示例（占位符）

尖括号内容均为占位符，须替换为用户实际指定的名称；逻辑 ID、参数名、输出名以用户指定为准，不得照抄占位符或示例名：

```json
{
  "Resources": {
    "<用户指定的资源逻辑ID>": {
      "Type": "ALIYUN::MarketPlace::Order",
      "Properties": {
        "ProductCode": {"Ref": "<商品编码参数名>"},
        "SkuCode": {"Ref": "<规格编码参数名>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {"Value": {"Fn::GetAtt": ["<用户指定的资源逻辑ID>", "OrderId"]}}
  }
}
```

## 通用引用与命名规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页占位符不构成对用户命名的替换授权。
- `Ref` 可以引用：已声明资源、已声明参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性（如本资源的 `OrderId`），不得把参数或伪参数作为被取属性的目标资源。两个运算符的合法目标集合不同，不得合并或混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性；可选能力（如 `Preference`、预付费时长）可以介绍并说明启用条件，是否写入由用户要求决定。
- 参数值由调用方提供时，属性内使用 `{"Ref": "<参数名>"}`，不要为此类参数添加 `Default`；参数元数据（如 `Description`、`AssociationProperty`、`AssociationPropertyMetadata`）位于 `Parameters` 下对应参数定义内，输出元数据（如 `Label`）位于 `Outputs` 下对应输出定义内；两类元数据都只按用户明确指定的字段和值填写，不主动添加未指定的元数据。
- 共享最佳实践建议为输出定义 `Label`（见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)），该建议仅适用于用户未限定元数据范围的场景；用户明确限定模板只含指定字段与元数据时，输出仅写用户给定的名称与 `Value`，共享页的 Label 建议不构成突破用户限定范围的理由。
- 用户限定资源与输出范围时，严格按该范围生成，不额外添加资源、参数或输出。
- 任务必需但本页未确认的字段，应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；无法确认时明确说明，不臆测参数取值、产品范围或云端结果。

## 查询顺序与故障处置

1. 先读本页与导航中的共享 Wiki 页，确认资源用途、必填属性与模板结构。
2. 需要字段级确认时（含 `Preference` 子字段与版本差异），先确认相应工具在当前环境可用：ROS schema 用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::MarketPlace::Order"})` 查询；可用 `aliyun_doc_search`（ROS 传 `category_id=28850`，关键词可用资源类型）补充检索，摘要不够时按环境指引（如 `web_fetch`）获取完整官方文档。
3. 工具不在当前环境可用工具列表中（离线模板生成环境常见）不属于临时故障：不要重试或等待恢复，直接依据本页已核实知识与题面明确给定的字段完成模板，用 python3 的 json 模块做离线校验；任务必需但未确认的字段注明需查询目标官方 schema。
4. 工具可用但调用临时失败（如 API 元数据临时不可用、文档搜索 DNS 临时失败）属于环境故障：按错误提示短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，不得据此认定 API 不受支持，也不得臆测字段取值，未确认部分按第 3 步离线处理。

## 必要校验与适用边界

- 模板写入后用 python3 的 json 模块校验可解析性，并回读逐项核对：资源类型正确且 `Properties` 显式声明；`Properties.ProductCode`、`Properties.SkuCode` 已提供；枚举与范围取值合法（`ChargeType`、`Duration` 1–100、`PricingCycle`）；`Ref` / `Fn::GetAtt` 目标均已声明且属性合法；资源带条件时相关输出使用同一条件；用户限定字段与元数据范围时，确认没有添加未指定的资源、参数、输出或元数据字段（如输出的 `Label`）。
- 上述校验仅证明模板结构与 JSON 合法性（离线校验），不代表已验证商品库存、可购性、账号权限、实际下单/支付/部署结果或运行时健康；商品与 SKU 的有效性、实际计费与订单结果以云端为准。

## 官方来源

- `ALIYUN::MarketPlace::Order` 资源定义（属性、枚举、范围与输出）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh
- 本页字段约束依据随任务提供的离线官方知识摘要（ROS 资源目录与 GetResourceType 属性摘要）核对；摘要未覆盖的嵌套结构（如 `Preference` 内部键）与版本差异，使用前查询上述官方文档或 ROS `GetResourceType`。
