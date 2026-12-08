# 云数据传输 CDT（Cloud Data Transfer）ROS 资源参考

本页覆盖云数据传输 CDT 核心资源 `ALIYUN::CDT::ResourcePackage`（CDT 资源包）的用途、属性约束、输出与模板写法。本页地址：`knowledge://clouds/aliyun/products/cdt/cdt.md`。内容依据随任务提供的离线官方 schema 摘要（ROS 资源目录 / GetResourceType 属性摘要）整理，出处见文末；适用于原生 ROS 模板（JSON/YAML）的生成与离线校验，不代表库存、购买权限、部署或运行时健康已验证。

## 导航

- 产品知识与专题导航：[index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（AssociationProperty、Label、分组）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 产品用途与适用范围

- CDT（云数据传输）在 ROS 资源目录中提供资源包资源 `ALIYUN::CDT::ResourcePackage`，用于在模板中声明并创建 CDT 资源包；创建成功后可通过输出属性获得订单与资源包实例标识。
- 套餐价格与售卖情况以官方询价和文档为准，本页不记录实时数据。

## 资源关系

- 官方属性摘要未列出该资源对其他 ROS 资源类型的依赖，也未列出属性间的条件联动；可在模板中独立声明。必填属性 `Capacity`、`Pack`、`Region` 须同时提供，取值可由调用方通过 `Parameters` 提供（`Ref` 或字面量）。
- 该资源的属性均直接位于 `Resources.<逻辑ID>.Properties` 下（扁平结构），摘要中没有嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数名推断 ROS 层级。涉及嵌套字段时必须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项，并以官方 schema 为准。
- 资源与其输出可各自声明 `Condition` 实现条件创建与条件输出（ROS 通用编排能力，不是 CDT 产品限制）；条件名必须已在 `Conditions` 中定义，例如用 `Fn::Equals` 比较模式参数与指定取值。

## 属性与约束（Properties）

`ALIYUN::CDT::ResourcePackage` 的 `Properties` 直属属性（依据官方 GetResourceType 摘要）：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Capacity` | integer | 是 | 资源包容量。官方 Range：Min 50、Max 102400（50–102400）；经 Number 参数传入时须为范围内的整数。摘要未注明计量单位，单位以官方文档为准。 |
| `Pack` | string | 是 | 资源包规格。官方说明取值可从询价（`getPrice`）请求 payload 的 `components` 字段获取；摘要未记录固定枚举，不得凭记忆或猜测填写。 |
| `Region` | string | 是 | 资源包生效地域，取值为区域组枚举，AllowedValues：`chinese-mainland`、`asia-pacific`、`europe`、`north-america`、`south-america`、`middleeast`、`finance-cloud`。 |
| `ISP` | string | 否 | 运营商属性，可选。摘要未记录取值约束与启用条件；仅在用户明确要求时填写，取值须先查询官方 schema 核实。 |

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `ISP`）；可选能力可以介绍，但须说明启用条件，且仅在经官方文档确认、用户需要时使用。
- 用户以文字指定的模式、版本、规格或配套服务选择要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 任务必需但取值或约束未确认的字段，应查询目标官方 schema（见「查询顺序与瞬时故障」）；无法确认时在交付说明中明示，不得臆造。

## 输出属性（Fn::GetAtt）

schema 摘要确认的可用输出属性仅两个：

- `InstanceId`：资源包实例标识。
- `OrderId`：创建资源包产生的订单标识。

写法：`{"Fn::GetAtt": ["<资源逻辑ID>", "OrderId"]}`。第一个元素必须是本模板中已声明的资源逻辑 ID；按用户要求选择输出，不得使用摘要未列出的其他属性名，确需其他属性时应先查询官方 schema。

## 模板写法与典型场景

典型场景：通过 ROS 模板创建一个 CDT 资源包，容量、规格、地域由调用方参数提供，按环境模式条件创建并输出订单标识。`Capacity` 对应 `Number` 参数，`Pack`、`Region` 对应 `String` 参数，参数类型须与属性类型匹配。以下为最短局部示例，`<...>` 为占位符，须替换为实际声明的参数名与用户明确指定的逻辑 ID、条件名、输出名并逐字保留，不得照抄占位符；被 `Ref` 引用的参数必须已在 `Parameters` 中声明：

```json
{
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::CDT::ResourcePackage",
      "Condition": "<条件名>",
      "Properties": {
        "Capacity": { "Ref": "<Number参数名>" },
        "Pack": { "Ref": "<String参数名>" },
        "Region": { "Ref": "<String参数名>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "OrderId"] }
    }
  }
}
```

要点：

- 明示每个资源的 `Properties`；字面量取值必须满足上表约束（如 `Region` 只能取枚举区域组值，`Capacity` 为 50–102400 的整数）。
- 需要条件创建时，在 `Conditions` 中用 `Fn::Equals` 比较模式参数与对应环境值，并在资源及引用它的输出上声明同名 `Condition`；不需要条件时省略 `Condition` 字段。条件开关是可选编排，不是产品限制。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。
- 参数级元数据与约束（`Default`、`AllowedValues`、`MinValue`/`MaxValue` 等）仅在用户明确指定或任务必需时写入，不主动添加未要求的参数约束；用户指定的 `AllowedValues` 须按给定取值与顺序依序保留。资源属性自身的约束（如 `Capacity` 的 Range 50–102400、`Region` 的区域组枚举）始终须满足，不因参数未重复声明而放宽。
- 示例仅说明结构，不是完整模板答案。

## 通用命名与引用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、输出名同样逐字保留；示例占位名仅用于说明结构。
- `Ref` 的合法目标（单独规则）：已声明的资源、已声明的参数，或支持的 ROS 伪参数（伪参数清单以 ROS 官方文档为准）。
- `Fn::GetAtt` 的合法目标（单独规则）：只能获取已声明资源的合法属性（本资源为 `InstanceId`、`OrderId`）；不得把参数或伪参数作为被取属性的资源。
- 上述两个运算符的合法目标集合不同，规则分别适用，不得合并为同一组合法目标。
- 用户指定的命名及未授权改动的部分必须保留；单次任务的资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；场景中的选择（如某个地域取值）不能推广为产品的全局限制。

## 易错差异

- `Region` 是 CDT 区域组枚举（如 `chinese-mainland`），不是 `cn-hangzhou` 之类的常规地域 ID；`cn-*` 形式的标识不在 AllowedValues 内，直接填入会校验失败，二者不得混用。
- `Capacity` 为 integer 且受 Range 约束（50–102400）；字符串、非整数或越界取值不合法。
- `Pack` 与 `ISP` 在摘要中没有枚举，不能凭字段名或记忆编造取值；`Pack` 的官方获取途径是询价 `getPrice` 请求 payload 的 `components` 字段。`components` 是询价 API 载荷字段，不是本资源的 ROS 属性。
- `Fn::GetAtt` 对本资源只能取摘要确认的 `InstanceId` / `OrderId`，不要发明其他属性名。
- `ISP` 为可选属性，用户未要求时不写入。

## 查询顺序与瞬时故障

1. 字段、类型与约束先查本页与上方共享 Wiki 导航（离线可用）。
2. 未覆盖、怀疑版本差异或需要确认属性时，查询官方 schema：`aliyun_api`（`product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "ALIYUN::CDT::ResourcePackage"}`）。若环境将 API 元数据/文档工具暴露为 `aliyun_api_doc`，可用 `product="ros"`、`action="GetResourceType"`、`detail="summary"` 调用，并按该工具的参数 schema 指明目标资源类型；以环境实际可用的工具名为准，查询始终针对 `ALIYUN::CDT::ResourcePackage`，不要发出不带资源类型的泛查询。产品说明与套餐取值用 `aliyun_doc_search`（ROS 传 `category_id=28850`），`Pack` 取值可结合 `getPrice` 询价载荷的 `components` 字段确认；摘要不足时用 `web_fetch` 获取完整官方文档。
3. 元数据临时不可用（如提示 API metadata temporarily unavailable）等瞬时错误：短暂等待后将同一调用原样重试一次；仍失败则如实报告临时故障，并依据已核实的离线官方摘要继续，不得据此判定 API 不受支持或改写字段结论。
4. 网络/DNS 不可用（如 name resolution 失败）：回退到本页已核实的离线知识；未覆盖字段（如 `Pack` 的具体枚举）应说明需查询目标官方 schema，不得凭记忆编造取值。

## 必要校验（离线）

- 写入模板后回读：JSON 可解析；`ROSTemplateFormatVersion` 为 `2015-09-01`；`Type` 精确为 `ALIYUN::CDT::ResourcePackage`。
- 必填属性齐全且类型匹配：`Capacity`（integer，50–102400）、`Pack`（string）、`Region`（string，七个 AllowedValues 内），均位于该资源 `Properties` 下。
- 参数元数据（`Default`、`AllowedValues`、`MinValue`/`MaxValue` 等）仅含用户明确指定或任务必需项；若已设置，须与资源属性约束一致。
- `Ref` 目标均已声明且合法；`Fn::GetAtt` 目标为已声明资源且属性合法；用户明确指定的逻辑 ID、参数名、输出名与引用表达式逐字一致。
- 条件创建时，资源与输出的 `Condition` 名均已在 `Conditions` 中定义；引用条件创建资源的输出须声明同一 `Condition`。
- 未添加用户未要求的资源、输出或可选属性。
- 网络不可用时 `ValidateTemplate` 等在线校验无法执行，应如实说明，不宣称已通过在线校验；本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源与未覆盖字段

- `ALIYUN::CDT::ResourcePackage` 属性、约束与输出（ROS 开发者参考，离线官方摘要）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdt-resourcepackage
- 本页字段与约束依据上述官方文档整理；来源 URL 记录出处，离线编写时不需要网络访问。摘要未覆盖的字段、计量单位、枚举或版本差异，使用前查询上述官方页面或 ROS GetResourceType；无法确认时明确说明。
