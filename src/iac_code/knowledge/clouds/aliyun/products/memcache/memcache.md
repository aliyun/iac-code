# 云数据库Memcache版 ROS 资源参考

本页适用于为阿里云云数据库Memcache版（ApsaraDB for Memcache）编写与校验原生 ROS JSON/YAML 模板（`ROSTemplateFormatVersion: "2015-09-01"`），覆盖 `ALIYUN::Memcache::Instance` 与 `ALIYUN::Memcache::Whitelist` 两类核心资源的用途、属性、条件约束、输出属性与模板写法。本页地址：`knowledge://clouds/aliyun/products/memcache/memcache.md`。字段以官方资源文档与 `GetResourceType` 属性摘要为准（来源见文末）；摘要未覆盖、被截断或存在版本差异的字段，应查询目标官方 Schema 确认，无法确认时明确说明，不得凭记忆、字段名或 API/SDK 参数推断 ROS 层级与取值。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

- ROS 模板最佳实践（生成模板前必读）：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（`AssociationProperty`、`Label`、分组等）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- 产品知识总导航：[产品导航](knowledge://clouds/aliyun/products/index.md)

## 资源导航

| 资源类型 | 用途 | 可用输出属性（`Fn::GetAtt` 合法目标） |
| --- | --- | --- |
| `ALIYUN::Memcache::Instance` | 创建云数据库Memcache版实例 | `ConnectionDomain`、`InstanceId`、`InstanceName`、`Port`、`QPS` |
| `ALIYUN::Memcache::Whitelist` | 为指定实例配置 IP 访问白名单 | `SecurityIpGroupAttribute`、`SecurityIpGroupName`、`SecurityIps` |

仅可使用上表列出的输出属性，不得凭 API 返回字段推断未列出的属性。

## 资源关系与典型场景

典型场景「创建实例并为其配置访问白名单」：

1. 声明 `ALIYUN::Memcache::Instance` 创建实例。
2. 声明 `ALIYUN::Memcache::Whitelist`：其 `Properties.InstanceId`（必填）指向目标实例的实例 ID（全局唯一），这是白名单对实例的依赖关系。实例在同一模板中声明时，写 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 引用实例的输出属性，ROS 依据引用自动先创建实例、再创建白名单。
3. 实例已存在、不由本模板创建时，`InstanceId` 可用 `Ref` 引用调用方提供的 String 参数。
4. 在 `Outputs` 中用 `Fn::GetAtt` 暴露实例信息（如 `InstanceId`、`ConnectionDomain`、`Port`）或白名单分组名（`SecurityIpGroupName`）；按 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，所有输出变量必须定义 `Label`。输出名由用户指定时逐字保留。

最短局部结构示例（尖括号为占位符，非完整模板；逻辑 ID、参数名、输出名以用户指定为准，保留规则见「模板编写通用规则」）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::Memcache::Instance",
      "Properties": {
        "InstanceClass": "<实例规格>"
      }
    },
    "<白名单逻辑ID>": {
      "Type": "ALIYUN::Memcache::Whitelist",
      "Properties": {
        "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]},
        "SecurityIps": "<逗号分隔的IP列表>"
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Label": "<输出标签>",
      "Value": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
    }
  }
}
```

## ALIYUN::Memcache::Instance（实例）

用途：创建云数据库Memcache版实例。以下属性均位于 `Resources.<逻辑ID>.Properties` 下；官方属性摘要中均标记为可选，但存在下述条件约束。

| 属性 | 类型 | 必填性 | 约束与说明 |
| --- | --- | --- | --- |
| `AutoRenew` | string | 可选 | 是否自动续费，取值 `true`/`false`，默认 `false` |
| `AutoRenewPeriod` | string | 条件必填 | 自动续费时长（月），取值 1、2、3、6、12；`AutoRenew` 为 `true` 时必填 |
| `AutoUseCoupon` | string | 可选 | 是否使用优惠券，取值 `true`/`false`，默认 `false` |
| `BackupPolicy` | map | 可选 | 备份策略配置对象；子字段未在离线摘要中展开，需要时查询官方 Schema 确认 `Properties.BackupPolicy` 下的子字段与完整路径，不得凭 API 参数推断 |
| `Capacity` | integer | 条件必填 | 存储容量，单位 MB；官方说明要求 `Capacity` 与 `InstanceClass` 至少传其一 |
| `ChargeType` | string | 可选 | 付费方式：`PrePaid`（包年包月）、`PostPaid`（按量付费），默认 `PostPaid`；Schema 别名见下方条件规则 |
| `Config` | string | 可选 | 实例参数配置，JSON 字符串格式 |
| `CouponNo` | string | 可选 | 优惠券编码，默认 `default` |
| `InstanceClass` | string | 条件必填 | 实例规格（见官方实例规格表）；与 `Capacity` 至少传其一 |
| `InstanceName` | string | 可选 | 实例名称，2–80 个字符，以大写或小写字母或中文开头（摘要在此截断，完整命名规则以官方文档为准） |
| `NetworkType` | string | 可选 | 网络类型：`CLASSIC`、`VPC`，默认 `CLASSIC` |
| `Password` | string | 可选 | 实例密码，8–32 个字符，至少包含三类字符（摘要截断，完整字符类型集合以官方文档为准） |
| `Period` | string | 条件必填 | 包年包月时长（月），取值 1–9、12、24、36、60；仅当 `ChargeType` 为 `PrePaid` 时可用且必填 |
| `PrivateIpAddress` | string | 可选 | 内网 IP 地址，必须位于所属网段的 CIDR 块内（摘要截断，完整约束以官方文档为准） |
| `ResourceGroupId` | string | 可选 | 资源组 ID |
| `VSwitchId` | string | 可选 | 交换机（VSwitch）ID |
| `VpcId` | string | 可选 | VPC ID |
| `VpcPasswordFree` | boolean | 可选 | 是否开启 VPC 内免密访问，`true` 开启、`false` 关闭；注意类型是 boolean，不是字符串 |
| `ZoneId` | string | 可选 | 主可用区 ID，可调用 `DescribeZones` 查询可用区（摘要截断，其余说明以官方文档为准） |

条件规则与易错点：

- `Capacity` 与 `InstanceClass` 至少提供其一（官方属性说明）；生成模板时按官方说明落实，该约束是否被 ROS 模板校验层强制未验证。
- `Period` 仅在 `ChargeType` 为 `PrePaid` 时可用且必填；`AutoRenewPeriod` 仅在 `AutoRenew` 为 `true` 时必填。按量付费场景不要主动写入这些订阅相关属性。
- `ChargeType` 的 Schema `AllowedValues` 完整原文：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`；文档枚举为 `PrePaid`/`PostPaid`，建议优先使用文档枚举值。
- `NetworkType` 默认 `CLASSIC`；涉及 VPC 网络时取 `VPC`，并以 `VpcId`、`VSwitchId` 指定所属 VPC 与交换机。VPC 相关字段（`VpcId`、`VSwitchId`、`PrivateIpAddress`、`VpcPasswordFree`）在不同 `NetworkType` 下的必填联动未在摘要中完整给出，使用前以官方文档或 `GetResourceType` Schema 核对。
- 类型差异：`VpcPasswordFree` 是 boolean；`AutoRenew`、`AutoUseCoupon`、`Period`、`AutoRenewPeriod` 是 string（取值如 `"true"`、`"false"`、`"1"`），不要写成布尔或整数。`Config` 是 JSON 字符串格式的 string，不是 map；`BackupPolicy` 才是 map 配置对象。

## ALIYUN::Memcache::Whitelist（白名单）

用途：为实例配置 IP 白名单分组；`InstanceId` 必填，同模板创建时白名单依赖实例先创建。以下属性均位于 `Resources.<逻辑ID>.Properties` 下。

| 属性 | 类型 | 必填性 | 约束与说明 |
| --- | --- | --- | --- |
| `InstanceId` | string | 必填 | 目标实例 ID（全局唯一）；同模板创建时引用实例资源（如 `Fn::GetAtt` 取实例的 `InstanceId`），形成依赖 |
| `SecurityIps` | string | 必填 | 白名单 IP 列表，最多 1000 个，多个 IP 用英文逗号 `,` 分隔 |
| `SecurityIpGroupAttribute` | string | 可选 | 默认空；用于区分白名单分组属性，标记为隐藏的分组控制台不展示（摘要截断，细节以官方文档为准） |
| `SecurityIpGroupName` | string | 可选 | 白名单分组名称，长度 2–32；`AllowedPattern` 为 `[a-z][a-zA-Z0-9_]*[a-zA-Z0-9]`；官方警告：系统生成的白名单分组不可修改 |

- `SecurityIps` 是逗号分隔的字符串，不是数组。
- `SecurityIpGroupName` 的模式要求以小写字母开头、以字母或数字结尾，中间可含字母、数字、下划线；大写字母开头不匹配；未指定时的默认行为以官方文档为准。
- 白名单资源没有 `InstanceId` 输出属性，取实例 ID 应引用实例资源。

## 模板编写通用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的占位符不代表默认命名。
- `Ref` 的合法目标：已声明的资源（返回资源主标识）、已声明的参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：只能获取已声明资源的合法输出属性（第一个元素为资源逻辑 ID，第二个为属性名，见「资源导航」表）；不能把参数或伪参数作为被取属性的资源。两个运算符的目标集合不同，不得合并为同一组合法目标或混用。
- 属性最小化：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如自动续费、备份策略、免密访问）可按用户要求启用，并满足其启用条件。每个资源应显式声明 `Properties`。
- 用户以文字指定的资源模式、版本或规格，要落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户未授权改动的部分必须保留。
- 修改既有模板时，产品资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；场景选择不能推广为产品的全局限制。
- 条件控制：环境选择类条件常用 `{"Fn::Equals": [{"Ref": "<参数名>"}, "<环境值>"]}`；资源绑定 `Condition` 时，依赖该资源的输出也应绑定同一条件，避免条件不成立时引用未创建的资源。
- 参数元数据：`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写；要求参数由调用方提供时不设置 `Default`。
- 嵌套字段：写明所属资源与完整属性路径（如 `ALIYUN::Memcache::Instance` 的 `Properties.BackupPolicy`），区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 未确认字段：任务必需但本页未覆盖或约束不完整的字段，应查询目标资源的官方文档或 Schema（如 ROS `GetResourceType`）；无法确认时在交付中明确说明，不得臆测取值。

## 查询顺序与临时失败重试

1. 先读本页与 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，再按用户约束生成模板。
2. 本页未覆盖、被截断或疑似版本差异的字段：查询官方 Schema，入口为 `aliyun_api`（product 为 ros，action 为 `GetResourceType`，params 指定 `ResourceType`，如 `ALIYUN::Memcache::Instance`）；环境仅提供 `aliyun_api_doc` 时可查询 API 元数据；文档检索用 `aliyun_doc_search`（ROS 类目 `category_id=28850`）。
3. 遇到临时性失败（如 DNS 解析失败、API 元数据暂时不可用）：短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，回退到本页离线摘要继续工作，不得把 API 判定为不支持，也不得凭记忆编造字段或属性。
4. 重试与回退后仍无法确认的必需字段：在交付说明中明确标注未确认及查询目标，不写入未核实的值。

## 校验与边界

- 交付前回读模板文件：确认 JSON 可解析；资源类型、属性名、类型、枚举与嵌套关系与官方 Schema 一致；`Ref` / `Fn::GetAtt` 表达式与用户指定的逻辑 ID 和目标逐项一致。
- 按用户要求逐项复核：参数名与 `AllowedValues`（含顺序）、条件名与 `Fn::Equals` 表达式、资源与输出的 `Condition` 绑定、明确指定的属性与参数元数据；用户要求仅使用指定资源和输出时，无多余资源或输出。
- 可验证验收标准：示例模板通过 ROS 模板校验（离线，如环境提供的 `aliyun_api` `ValidateTemplate`）；校验入口不可用时如实说明，仅完成 JSON 解析与逐项核对，不得宣称已通过 ROS 校验。
- 校验失败时：分析错误原因，必要时查询 `GetResourceType` Schema，修复后重新校验并重试（最多 5 轮）。
- 模板生成与离线校验通过不代表部署成功；本页不宣称库存、权限、部署或云端执行结果已验证。

## 官方来源

- `ALIYUN::Memcache::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-instance#concept-2487539
- `ALIYUN::Memcache::Whitelist`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-whitelist#concept-2473472
- 本页字段以上述文档及 `GetResourceType` 属性摘要为准；摘要中截断或未给出的约束（如 `BackupPolicy` 子字段、`Password` 完整字符类型清单、`InstanceName` 后续命名规则、`PrivateIpAddress` 完整约束、`SecurityIpGroupName` 未指定时的默认行为、VPC 字段必填联动），使用前应查询上述官方文档或目标资源 Schema。
