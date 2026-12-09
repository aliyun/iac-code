# 阿里云费用中心

- [优惠券查询与预算判断](knowledge://clouds/aliyun/products/bss/coupons.md)

阿里云交易和账单管理API（BSS，OpenAPI 产品名 `BssOpenApi`）管理交易订单、账单、优惠券与资源包：查询优惠券及其适用商品、查询产品与资源包商品定义，以及通过 ROS 订购预付费资源包。优惠券查询与抵扣预算判断按上方链接页操作；本页说明 BSS 相关 ROS 资源的字段、依赖、条件约束、输出与模板生成规则，两类操作不要混用。

## 通用模板规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的其他命名及未授权改动的部分同样保留；本页示例中的名称只在对应示例内有效。
- 两个引用函数的合法目标不同，不得合并或混用：`Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::StackId`、`ALIYUN::Region`）；`Fn::GetAtt` 只能获取已声明资源的合法输出属性，不能把参数或伪参数作为被取属性的资源。
- 生成或修改业务模板时，仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选默认值；自动续费、指定生效日期等可选能力可以介绍，仅在用户要求且满足启用条件时写入模板。
- 用户以文字明确选择的模式、版本或规格要落实到对应 ROS 属性，即使取值等于服务默认值也显式写入；参数的类型、`AllowedValues` 等元数据按用户要求逐项核对。
- `AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅在用户明确指定时按指定字段和值填写。
- 仅在用户明确要求条件分支时声明 `Conditions`，并逐项核对指定函数与操作数顺序；不要为未被要求的场景添加条件。
- 任务必需但类型、枚举或嵌套层级未确认的字段，应查询目标官方 schema（ROS `GetResourceType` 或对应资源官方文档）；仍无法确认时在交付说明中写明待确认，不填猜测值，也不得凭 API/SDK 参数名推断 ROS 属性层级。
- 资源类型约束只适用于本次涉及的资源，不据此删除既有其他资源。
- 本页知识仅覆盖模板生成与离线校验（JSON 可解析、结构、参数类型与引用表达式核对），不代表商品库存、价格、账号权限、部署或运行时健康已验证；实际订购、抵扣与生效以订单和账单为准。

## ALIYUN::BSS::ResourcePackage（预付费资源包）

该资源订购指定云产品的预付费资源包（抵扣包），用于抵扣后续用量；创建会产生真实购买订单，实际扣费与生效以订单和账单为准，创建后可通过输出获取资源包实例 ID 与订单 ID。部署前先确认目标产品、规格、时长与费用。

资源包商品由 `ProductCode` + `PackageType` + `Specification` + `Duration` 组合定义，四个取值必须构成目标产品实际售卖的有效组合，并与商品查询接口返回一致，不能凭产品名称或常识推断：

- `ProductCode` 等于 `QueryProductList` 返回的 `ProductType`。
- `PackageType` 等于 `DescribeResourcePackageProduct` 返回的 `ResourcePackage` 对象的 `Code`。
- `Specification` 等于 `DescribeResourcePackageProduct` 返回的 `Specification` 的 `Value`。
- `Duration` 属于该接口 `AvailableDuration` 返回的 `Value` 集合，并与 `PricingCycle` 的周期单位配套。

以上接口用于核对商品组合的存在性与合法取值；本页不保证任何具体组合当前可购。

### Properties 字段约束

下列字段均直接位于该资源的 `Resources.<逻辑ID>.Properties.<属性名>`，没有嵌套配置对象或列表项；不要按 BSS OpenAPI/SDK 的参数名推断 ROS 属性层级。

必填属性：

| 属性 | 类型 | 约束与取值来源 |
|---|---|---|
| `ProductCode` | String | 取 `QueryProductList` 返回的 `ProductType` |
| `PackageType` | String | 取 `DescribeResourcePackageProduct` 返回 `ResourcePackage` 对象的 `Code` |
| `Specification` | String | 取 `DescribeResourcePackageProduct` 返回 `Specification` 的 `Value` |
| `Duration` | Integer（模板参数用 `Number` 类型承接） | 取 `AvailableDuration` 返回的 `Value`，与 `PricingCycle` 单位配套 |

可选属性（按需启用，生成业务模板时不主动补齐其默认值）：

| 属性 | 类型 | 约束与适用条件 |
|---|---|---|
| `PricingCycle` | String | `AllowedValues: ["Month", "Year"]`，默认 `Month` |
| `AutoRenew` | Boolean | `true` / `false`，默认 `false`（不自动续费） |
| `AutoRenewPeriodUnit` | String | `AllowedValues: ["Month", "Year"]`，默认 `Month`；仅在启用自动续费时配置 |
| `AutoRenewPeriod` | Integer | 自动续费时长，schema 整体 `AllowedValues: [1, 2, 3, 6]`；`AutoRenewPeriodUnit` 为 `Year` 时取 1、2、3，为 `Month` 时取 1、2、3、6，默认时长为 1；仅在启用自动续费时配置 |
| `EffectiveDate` | String | 资源包生效日期，采用 UTC 的 ISO 8601 格式 `yyyy-MM-ddTHH:mm:ssZ`；不指定时立即生效 |

条件约束与易错点：

- `AutoRenewPeriod` 与 `AutoRenewPeriodUnit` 属于自动续费配置，仅在 `AutoRenew` 为 `true` 时有意义，两者须成对核对；`AutoRenew` 为 `false` 或未启用自动续费时不要填写。启用自动续费并指定续费时长时，时长取值必须与 `AutoRenewPeriodUnit` 的单位匹配。
- `PricingCycle` 虽有默认值 `Month`，用户明确指定月付或年付时仍须显式写入。
- `Duration` 为 Integer，用 ROS `Number` 参数引用；`AutoRenew` 为 Boolean，用 `Boolean` 参数引用；不要用 String 参数替代。
- 其他部署模式的条件必选项依据对应资源的官方定义逐项核对；本表约束仅适用于 `ALIYUN::BSS::ResourcePackage`。

### 输出属性（Fn::GetAtt）

- `InstanceId`：资源包实例 ID。
- `OrderId`：购买资源包产生的订单 ID。

写法为 `{"Fn::GetAtt": ["<已声明资源逻辑ID>", "InstanceId"]}` 或 `{"Fn::GetAtt": ["<已声明资源逻辑ID>", "OrderId"]}`；被取属性的目标必须是已声明的该资源，不能是参数或伪参数。

### 条件控制与输出引用（最小模式）

仅在用户明确要求用调用方参数在多个环境或方案间切换时使用以下最小模式，不主动引入未被要求的条件。下列均为语法片段而非完整模板，占位符须替换为业务模板中已声明的名称，并逐字保留用户指定的命名；完整模板见下文唯一的 JSON 示例。

1. 模式参数：在 `Parameters` 下声明 String 型参数，`AllowedValues` 按用户指定顺序列出各环境值，由调用方提供、不设 `Default`。
2. 逐环境值声明条件：`"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<模式参数名>"}, "<环境值>"]}}`。第一个操作数引用模式参数，第二个为对应环境字面值，顺序按用户要求，两值相等时条件成立；条件名逐字采用用户指定的名称。用户要求为每个环境值声明条件时，即使某条件暂未被资源或输出引用，也要逐项写入并核对。
3. 挂接条件：资源与输出通过 `"Condition": "<条件名>"` 挂接对应条件；引用受条件控制资源的输出（如 `{"Fn::GetAtt": ["<资源逻辑ID>", "InstanceId"]}`）必须与该资源挂接同一条件，避免条件为假时资源未创建而输出无取属性目标。
4. 属性或输出按条件取值：属性写作 `"<属性名>": {"Fn::If": ["<条件名>", <条件成立时的值>, <条件不成立时的值>]}`，输出写作 `"<输出名>": {"Value": {"Fn::If": ["<条件名>", <条件成立时的值>, <条件不成立时的值>]}}`。第一个元素必须是已声明的条件名，第二、三个元素按顺序对应成立/不成立分支；分支值类型须满足目标属性约束（如 `AutoRenew` 为 Boolean），分支内被 `Fn::GetAtt` 取属性的目标仍必须是已声明资源。
5. 核对输入：条件与 `Fn::If` 引用的参数、条件名必须已在 `Parameters` / `Conditions` 中声明且类型匹配；资源逻辑 ID 与输出属性名逐一与声明核对，不得引用未声明目标。函数与操作数顺序以用户要求和官方 ROS 函数文档为准，不确定时先查询再落笔。

条件挂接位置固定：资源的 `"Condition"` 写在资源定义对象内，与 `"Type"`、`"Properties"` 同级；输出的 `"Condition"` 写在输出定义对象内，与 `"Value"` 同级，不得写进 `Value` 或 `Fn::GetAtt` 表达式内部。最小结构示意如下（仍为语法片段而非完整模板，占位符须替换为业务模板中已声明的名称，并逐字保留用户指定的命名）：

- 资源：`"<资源逻辑ID>": {"Type": "<资源类型>", "Condition": "<条件名>", "Properties": {"<属性名>": <值或引用>}}`
- 输出：`"<输出名>": {"Condition": "<条件名>", "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "<合法输出属性>"]}}`

两处的 `"<条件名>"` 均须已在 `Conditions` 中声明，输出 `Value` 中被取属性的资源须挂接同一条件；该结构以官方 ROS 模板结构为准，不确定时先查询官方文档再落笔。

### 完整示例：按月计费、关闭自动续费的资源包

适用场景：订购单个资源包、按月计费（计费周期仅允许 `"Month"`）、明确关闭自动续费（自动续费开关仅允许 `false`）。模板仅声明一个 `ALIYUN::BSS::ResourcePackage` 资源，显式写出其 `Properties`，只声明一个输出，不含其他资源、条件或默认值；六个参数全部由调用方在部署时提供（不设 `Default`），模板不预置商品取值，取值须先按上文接口核对商品组合。

输入说明（按资源属性对应）：

- `AutoRenew` 绑定 Boolean 参数，`AllowedValues` 为 `[false]`，即本例强制关闭自动续费，因此不声明 `AutoRenewPeriod` / `AutoRenewPeriodUnit`。
- `Duration` 绑定 Number 参数，取 `AvailableDuration` 中的合法值，单位与计费周期一致（月）。
- `PackageType` 绑定 String 参数，取 `DescribeResourcePackageProduct` 返回 `ResourcePackage` 对象的 `Code`。
- `PricingCycle` 绑定 String 参数，`AllowedValues` 为 `["Month"]`，即本例限定月付。
- `ProductCode` 绑定 String 参数，取 `QueryProductList` 返回的 `ProductType`。
- `Specification` 绑定 String 参数，取 `DescribeResourcePackageProduct` 返回 `Specification` 的 `Value`。

输出通过 `Fn::GetAtt` 返回资源包实例 ID（`InstanceId`）；如需订单号可另行输出 `OrderId`，本例按要求只保留一个输出。

本例以两处 `AllowedValues` 做最小输入条件控制（`[false]` 与 `["Month"]` 在模板校验阶段即锁定输入），以 `Fn::GetAtt` 做输出引用。这两处 `AllowedValues` 只是本示例的约束，不是产品全局限制：产品层面 `PricingCycle` 还支持 `Year`，`AutoRenew` 可为 `true`。需要环境切换时按上节最小模式扩展，且仍逐字保留用户指定的逻辑 ID 与名称。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryAutoRenew": {
      "Type": "Boolean",
      "AllowedValues": [
        false
      ]
    },
    "PrimaryDuration": {
      "Type": "Number"
    },
    "PrimaryPackageType": {
      "Type": "String"
    },
    "PrimaryPricingCycle": {
      "Type": "String",
      "AllowedValues": [
        "Month"
      ]
    },
    "PrimaryProductCode": {
      "Type": "String"
    },
    "PrimarySpecification": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::BSS::ResourcePackage",
      "Properties": {
        "AutoRenew": {
          "Ref": "PrimaryAutoRenew"
        },
        "Duration": {
          "Ref": "PrimaryDuration"
        },
        "PackageType": {
          "Ref": "PrimaryPackageType"
        },
        "PricingCycle": {
          "Ref": "PrimaryPricingCycle"
        },
        "ProductCode": {
          "Ref": "PrimaryProductCode"
        },
        "Specification": {
          "Ref": "PrimarySpecification"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {
        "Fn::GetAtt": [
          "Primary",
          "InstanceId"
        ]
      }
    }
  }
}
```

## 查询顺序与重试

1. ROS 属性名、类型、必填性、`AllowedValues` 与输出以目标官方 ROS 资源 schema（`GetResourceType` 或官方资源文档）为准；任务必需但未确认的字段先查该 schema，无法确认时明确说明，不编造。已有离线官方资料时优先采用并注明来源。
2. 取值组合的核对用 BSS OpenAPI（`QueryProductList`、`DescribeResourcePackageProduct`）；这些 API 的返回是取值来源，不是 ROS 属性层级的依据。
3. 元数据或文档服务瞬时失败（如提示 `temporarily unavailable`、域名解析报 `Temporary failure in name resolution`）时，短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障或将相关字段标为待确认，不据此判定 API 或资源不受支持，也不改用猜测值。
4. 查询失败、权限不足或分页未读完不能解释为“没有数据”；保留未知项并明确说明，不编造结果。

## 官方来源

- [ALIYUN::BSS::ResourcePackage（ROS 资源定义：属性类型、约束与输出）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)
- 续费时长与单位组合：[阿里云 ROS CDK ResourcePackageProps](https://cdk.alibabacloud.com/csharp/ROS-CDK-bss/Structs/ResourcePackageProps/)。
- 取值组合核对：[QueryProductList](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-queryproductlist)、[DescribeResourcePackageProduct](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-describeresourcepackageproduct)。
