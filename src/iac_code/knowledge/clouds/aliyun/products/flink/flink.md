# 实时计算Flink版 ROS 资源参考

本页面向阿里云原生 ROS 模板（JSON/YAML）中实时计算Flink版（Realtime Compute for Apache Flink）的资源编排，覆盖 `ALIYUN::Flink::Instance`（实例）与 `ALIYUN::Flink::Namespace`（命名空间/项目空间）两类核心资源的必填/可选属性、取值约束、资源依赖与输出属性。本页读取地址为 `knowledge://clouds/aliyun/products/flink/flink.md`。字段约束依据 ROS 资源目录与 `GetResourceType` 属性摘要及官方文档（见文末「官方来源」）；本页是离线摘要，不替代实时 schema 查询。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

本页同时覆盖 `ALIYUN::Flink::Member`（工作空间成员）：用于在既有 Flink 工作空间的项目空间中新增成员并授予角色；字段约束、依赖前提与完整 ROS JSON 示例见下文「ALIYUN::Flink::Member 字段与约束」小节。

## 导航

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 模板最佳实践——常用资源（`ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等）、条件部署、资源引用与 `DependsOn`、常用函数、Outputs 规范。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：模板参数规范——`AssociationProperty`、`Label`、`NoEcho`、参数分组。
- [oss.md](knowledge://clouds/aliyun/products/oss/oss.md)：OSS Bucket 资源（`ALIYUN::OSS::Bucket`），对应 Instance 的 `Bucket` 输入。
- [ALIYUN::Flink::Member 字段与约束](#aliyunflinkmember-字段与约束)（本页小节）：在既有 Flink 工作空间中新增成员——必填属性约束、角色枚举、长度约束、环境前提、输出属性 `MemberInfo` 与完整 JSON 示例。
- [ALIYUN::Flink::Instance 字段与约束](#aliyunflinkinstance-字段与约束)（本页小节）：新建实例/工作空间——必填网络与存储输入、`ChargeType` 枚举、`PRE` 的条件必填项、输出 `InstanceId`/`OrderId`/`WorkspaceId`。
- [ALIYUN::Flink::Namespace 字段与约束](#aliyunflinknamespace-字段与约束)（本页小节）：在实例内新建项目空间——`InstanceId` 依赖写法、命名 `AllowedPattern`、输出 `InstanceId`/`Namespace`。
- [资源关系与典型场景](#资源关系与典型场景)（本页小节）：按任务目标选资源、Instance → Namespace → Member 的依赖方向、引用写法与条件创建。
- [通用模板规则](#通用模板规则)（本页小节）：逻辑 ID 逐字保留、属性补齐范围、`Ref` 与 `Fn::GetAtt` 各自的合法目标、参数元数据位置、修改边界。
- [易错点](#易错点)与[必要校验（离线）](#必要校验离线)（本页小节）：跨资源属性误用清单与交付前自检清单。
- [官方来源](#官方来源)（本页小节）：schema 出处与未覆盖字段的查询时机。

## 查询顺序与临时故障

1. 先查本页与随任务提供的离线产品资料，确认资源类型、必填属性、取值约束与输出属性。
2. 本页未覆盖的字段、嵌套子字段或疑似版本差异，用 `aliyun_api_doc` 调用 ROS `GetResourceType` 查询目标资源 schema；需要补充使用说明或示例时，用 `aliyun_doc_search` 检索官方文档。
3. 临时故障处理：`GetResourceType` 返回 “temporarily unavailable” 属临时故障，短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，不得据此判定该资源类型或 API 不受支持。文档搜索遇到 DNS 名称解析失败等临时网络错误，同样不得直接得出文档不存在的结论；在确认无网络的离线环境中，改用离线知识与资源 schema，不要反复重试，也不要因此阻塞模板生成。官方来源 URL 是出处记录，可直接引用，不需要联网抓取。
4. 工具选择按问题类型分流：字段级问题（必填性、类型、枚举、长度与 `AllowedPattern`、嵌套子字段、可用输出属性名）用 `aliyun_api_doc` 查 ROS `GetResourceType`，查询目标是资源类型全名（如 `ALIYUN::Flink::Member`），一次只查当前需要的那个类型；用法、适用场景、限制说明与官方示例用 `aliyun_doc_search`。两者都需要时，先用 schema 定字段与取值，再用文档补用法，不要用文档叙述替代 schema 给出的约束值，也不要用同产品其他资源的 schema 或 API/SDK 响应字段推断本资源字段；查询结论与本页摘要有差异时，把差异如实记录在交付说明中。
5. 重试与止损：只有临时故障（如 “temporarily unavailable”、DNS 名称解析失败）才按第 3 条短暂等待后重试一次；明确的参数错误、资源类型全名写错或权限类错误不属于临时故障，应先修正查询目标再调用，不要重复重试。本页与随任务离线资料已覆盖的字段不必重复查询；schema 未返回某字段时，先核对资源类型全名与调用是否成功，仍无法确认就在交付中说明该字段未确认，不得据此断言字段不存在或该资源类型不受支持。

页面内定位顺序：按资源类型进入对应小节（Instance / Namespace / Member）核对字段与约束 → 到「资源关系与典型场景」确认依赖方向与引用写法 → 用「易错点」排除跨资源属性误用 → 交付前按「必要校验（离线）」逐项自检。

## 资源关系与典型场景

按任务目标选资源（三者层级不同，不能互相替代）：

- 需要新的 Flink 工作空间/实例：声明 `ALIYUN::Flink::Instance`，并由调用方备好 `VpcId`、`VSwitchIds`、`ZoneId`、`Bucket` 等环境输入。
- 工作空间已存在、只缺项目空间：声明 `ALIYUN::Flink::Namespace`，`InstanceId` 由 String 参数经 `Ref` 传入；若同模板也创建实例，则取该已声明 Instance 的输出属性 `InstanceId`。
- 工作空间与项目空间均已存在、只需新增成员授权：只声明 `ALIYUN::Flink::Member`，四个必填属性由调用方提供；不要为了凑出依赖而额外创建 Instance 或 Namespace。
- 用户只要求某一层资源时，不主动追加其他层级资源或输出（与「通用模板规则」第 2 条一致）；确需多层时才按下文依赖顺序组合。

资源依赖与依赖写法：

- `ALIYUN::Flink::Instance` 是 Flink 实例/工作空间载体；`ALIYUN::Flink::Namespace` 是实例内的项目空间。依赖方向：Namespace 依赖 Instance，其必填属性 `Properties.InstanceId` 指向所属 Flink 实例；典型顺序为先创建 Instance，再在其中创建 Namespace。
- 依赖体现方式：推荐 `InstanceId` 写 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`——`InstanceId` 是 Instance 已核实的输出属性，该引用同时建立隐式依赖。也可用 `Ref` 引用已声明的实例资源（引用即建立依赖；`Ref` 对该资源类型的返回值语义未在离线材料中核实，以官方 schema 为准）；必要时用 `DependsOn` 显式声明顺序。
- 实例已存在时：`InstanceId` 可由 String 参数经 `Ref` 传入，无需在同模板声明 Instance。
- Instance 的网络与存储输入：`VpcId`、`VSwitchIds` 由调用方通过参数或显式值提供；如同模板创建网络资源，可引用已声明的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 资源或参数（常用资源与引用最佳实践见 ros-template.md），`Ref` 对具体资源类型的返回值以官方 schema 为准。`ZoneId` 为可用区 ID 字符串。`Bucket` 为 OSS bucket 名称（字符串）；对应的 OSS Bucket 资源类型为 `ALIYUN::OSS::Bucket`（见 oss.md），其属性约束与使用条件以该页和官方 schema 为准。
- 条件创建（可选能力）：需要按环境差异化创建时，在 `Conditions` 中用 `Fn::Equals` 比较 `Ref` 参数与常量，并给资源及其对应 Outputs 挂同一 `Condition`（条件部署见 ros-template.md）。场景选择不得推广为产品的全局限制。
- `ALIYUN::Flink::Member` 是工作空间成员授权资源，依赖既有 Instance（工作空间）与 Namespace（项目空间），典型顺序为先有 Instance、再有 Namespace、最后新增 Member；本资源不创建实例或项目空间。`Properties.Workspace` 填工作空间 ID，`Properties.Namespace` 填项目空间名称，`Properties.Member` 填成员的用户 ID，`Properties.Role` 填角色。工作空间与项目空间已存在时，四个属性均可由 String 参数经 `Ref` 传入，无需在同模板声明 Instance/Namespace；同模板创建时，`Workspace` 可写 `{"Fn::GetAtt": ["<实例逻辑ID>", "WorkspaceId"]}`，`Namespace` 可写 `{"Fn::GetAtt": ["<命名空间逻辑ID>", "Namespace"]}`（`WorkspaceId`、`Namespace` 分别是 Instance、Namespace 已核实的输出属性，引用同时建立隐式依赖）。

最短局部示例（占位符，非完整模板答案；逻辑 ID 以用户指定为准并逐字保留；参数与输出的元数据规范见导航页）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::Flink::Instance",
      "Properties": {
        "Bucket": "<OSS Bucket 名称>",
        "ChargeType": "<付费类型合法取值>",
        "InstanceName": "<实例名称>",
        "VSwitchIds": ["<交换机ID>"],
        "VpcId": "<VPC ID>",
        "ZoneId": "<可用区ID>"
      }
    },
    "<命名空间逻辑ID>": {
      "Type": "ALIYUN::Flink::Namespace",
      "Properties": {
        "InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] },
        "Namespace": "<命名空间名称>"
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<实例逻辑ID>", "OrderId"] }
    }
  }
}
```

Outputs 可引用实例或命名空间标识：Instance 可取 `InstanceId`、`OrderId`、`WorkspaceId`；Namespace 可取 `InstanceId`、`Namespace`，如 `{"Fn::GetAtt": ["<命名空间逻辑ID>", "Namespace"]}`；被取属性必须在该资源的可用输出属性列表内。

Member 的输出属性为 `MemberInfo`；`OrderId`、`WorkspaceId` 等不属于 Member（见下文 Member 小节）。

## ALIYUN::Flink::Instance 字段与约束

### 必填属性

| 属性路径 | 类型 | 说明与约束 |
| --- | --- | --- |
| `Properties.Bucket` | string | OSS bucket 名称 |
| `Properties.ChargeType` | string | 付费类型；`POST`=按量付费，`PRE`=包年包月（订阅）；完整合法值见下方枚举 |
| `Properties.InstanceName` | string | 实例名称；`AllowedPattern`: `^[a-z][a-z0-9-]{1,60}` |
| `Properties.VSwitchIds` | list | 虚拟交换机 ID 列表（`Properties` 下的列表项为单个交换机 ID）；可整体绑定 Json 类型参数经 `Ref` 传入，或写为列表字面量 |
| `Properties.VpcId` | string | VPC ID |
| `Properties.ZoneId` | string | 实例可用区 ID |

`ChargeType` 的 `AllowedValues`（原文逐字，区分大小写）：
`["PayAsYouGo", "PostPaid", "PayOnDemand", "Postpaid", "PostPay", "Postpay", "POSTPAY", "POST", "Subscription", "PrePaid", "Prepaid", "PrePay", "Prepay", "PREPAY", "PRE"]`
官方语义：`POST` 为按量付费，`PRE` 为包年包月；列表中其余取值为 schema 接受的这两类付费方式的等价别名（如 `PostPaid`/`PayAsYouGo` 属按量付费，`PrePaid`/`Subscription` 属包年包月），不要自造列表外写法。

### 可选属性与条件约束

生成模板时不主动补齐默认值；满足启用条件后按需使用。

| 属性路径 | 类型 | 启用条件与约束 |
| --- | --- | --- |
| `Properties.AutoRenew` | boolean | 包年包月（`PRE` 类）场景生效：`true` 自动续费，`false` 手动续费 |
| `Properties.Duration` | integer | 订购周期数；`ChargeType=PRE` 时条件必填；`AllowedValues`: `[1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 24, 36]`（离散集合，非连续区间）；官方描述按 `PricingCycle` 区分合法范围且在 “If PricingCycle is Month” 处截断，`Month`/`Year` 的组合取值以目标官方 schema 为准，不猜测区间 |
| `Properties.PricingCycle` | string | 订购周期，仅支持按年、按月；`AllowedValues`: `["Month", "Year", "month", "year"]` |
| `Properties.PromotionCode` | string | 优惠码 |
| `Properties.ResourceSpec` | map | 资源规格（`Properties` 下的配置对象）；`ChargeType=PRE` 时条件必填；子字段未在离线摘要中展开，使用前查询官方 schema，不得凭 API/SDK 参数推断 ROS 层级 |
| `Properties.UsePromotionCode` | boolean | 是否使用优惠券：`true` 使用，`false` 不使用；与 `PromotionCode` 的联动必填关系未在离线摘要中覆盖，以官方 schema 为准 |

### 输出属性（供 `Fn::GetAtt` 使用）

`InstanceId`、`OrderId`、`WorkspaceId`。

来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770>

## ALIYUN::Flink::Namespace 字段与约束

### 必填属性

| 属性路径 | 类型 | 说明与约束 |
| --- | --- | --- |
| `Properties.InstanceId` | string | 所属 Flink 实例 ID（依赖 Instance；写法见「资源关系与典型场景」） |
| `Properties.Namespace` | string | 项目空间名称；`AllowedPattern`: `^[a-z][a-z0-9-]{1,60}` |

### 可选属性

| 属性路径 | 类型 | 说明 |
| --- | --- | --- |
| `Properties.ResourceSpec` | map | 资源规格（配置对象）；子字段未在离线摘要中展开，使用前查询官方 schema 确认 |

### 输出属性（供 `Fn::GetAtt` 使用）

`InstanceId`、`Namespace`。

来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593>

命名说明：`InstanceName` 与 `Namespace` 共用同一 `AllowedPattern`：以小写字母开头，后接 1–60 个小写字母、数字或连字符，总长度 2–61；大写字母、下划线、数字开头或超长均不合法。二者是不同资源上的属性，不要混填。

## ALIYUN::Flink::Member 字段与约束

适用场景：在既有 Flink 工作空间中新增成员并授予角色。环境前提：目标工作空间（Instance）与项目空间（Namespace）已存在——由同模板先行创建或已存量，其标识由调用方提供或来自同模板已声明资源的输出；本资源只做成员授权，不创建实例或项目空间。成员用户 ID、项目空间名称、角色与工作空间 ID 均由调用方提供。本节仅支撑模板生成与离线校验，不宣称账号有效性、权限或部署结果已验证。

### 必填属性

| 属性路径 | 类型 | 说明与约束 |
| --- | --- | --- |
| `Properties.Member` | string | 成员的用户 ID；由调用方提供，不得虚构；离线摘要未记录长度或枚举约束 |
| `Properties.Namespace` | string | 项目空间名称；长度约束 `Min: 1`、`Max: 60` |
| `Properties.Role` | string | 成员角色；`AllowedValues`: `["EDITOR", "OWNER", "VIEWER"]`（原文逐字，区分大小写，不得使用列表外取值） |
| `Properties.Workspace` | string | 工作空间 ID；长度约束 `Min: 1` |

四个属性均必填。离线摘要未列出本资源的可选属性；其他部署模式的条件必选项依据对应资源定义核对，任务必需但未覆盖的字段应查询目标官方 schema（`GetResourceType`），无法确认时在交付中明确说明。注意：Member 的 `Namespace` 属性在离线摘要中仅给出长度约束（1–60），未给出 `AllowedPattern`，与 `ALIYUN::Flink::Namespace` 资源上 `Namespace` 属性的命名 pattern 不是同一约束，不要互相套用。

输入来源与依赖写法见「资源关系与典型场景」：`Workspace` 可取 Instance 的输出属性 `WorkspaceId`，`Namespace` 可取 Namespace 资源的输出属性 `Namespace`；既有环境下也可全部由 String 参数经 `Ref` 传入。`Workspace`（工作空间 ID）与 `Namespace`（项目空间名称）是不同输入，不要互填。

输入形态与资源范围：四个必填属性都是 string 标量，`Member` 只接受单个用户 ID，不是列表；需要新增多个成员时，为每个成员分别声明 `ALIYUN::Flink::Member` 资源并使用互不相同的逻辑 ID（用户指定的逻辑 ID 逐字保留），不要把多个用户 ID 合并进一个 `Member` 取值。工作空间与项目空间已存在、四个输入全部由 String 参数经 `Ref` 传入时，模板内没有 Instance/Namespace 资源，也就没有同模板依赖可建立：此时不需要 `DependsOn`，也不要为“体现依赖”额外声明用户未要求的 Instance/Namespace 资源；需要它们的标识时由调用方通过参数传入。

约束分层：`Role` 的枚举与 `Namespace`、`Workspace` 的长度约束由资源侧 schema 校验，经参数传入的取值同样必须满足，参数侧未加约束不等于资源侧放宽。用户要求限制参数取值时，把 `AllowedValues` 等约束写在该参数的定义内（位置见「通用模板规则」第 6 条）；用户未要求时不主动添加参数约束或默认值。

### 输出属性（供 `Fn::GetAtt` 使用）

`MemberInfo`。其内部结构未在离线摘要中展开，取值路径使用前查询官方 schema。`Ref` 对该资源类型的返回值语义未在离线材料中核实，以官方 schema 为准；用户明确指定输出表达式时按用户指定逐项写入（见「通用模板规则」）。

来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-member>

### 完整 ROS 示例（在既有工作空间中新增成员）

下例为完整原生 ROS JSON 模板，适用于工作空间与项目空间已存在、仅需新增成员授权的场景。四个 String 参数均由调用方提供、不设默认值：`PrimaryMember` 为成员用户 ID；`PrimaryNamespace` 为项目空间名称（长度 1–60）；`PrimaryRole` 为角色（取值须在 `["EDITOR", "OWNER", "VIEWER"]` 内）；`PrimaryWorkspace` 为工作空间 ID（至少 1 字符）。资源显式写出全部必填 `Properties`，仅声明该资源与该输出，不主动补齐可选属性；输出 `PrimaryResult` 按本示例指定使用 `{"Ref": "Primary"}`。示例中的逻辑 ID、参数名与输出名为本示例指定命名；生成业务模板时，用户明确指定的命名与表达式必须逐字保留（见「通用模板规则」），不得用本示例名称替代。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryMember": { "Type": "String" },
    "PrimaryNamespace": { "Type": "String" },
    "PrimaryRole": { "Type": "String" },
    "PrimaryWorkspace": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::Flink::Member",
      "Properties": {
        "Member": { "Ref": "PrimaryMember" },
        "Namespace": { "Ref": "PrimaryNamespace" },
        "Role": { "Ref": "PrimaryRole" },
        "Workspace": { "Ref": "PrimaryWorkspace" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Ref": "Primary" }
    }
  }
}
```

## 通用模板规则

1. 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的命名及未授权改动的部分必须保留。
2. 属性补齐范围：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `AutoRenew`、`PricingCycle`、`PromotionCode`）在满足上文启用条件后按需使用。
3. `Ref` 的合法目标：已声明资源、已声明参数，或支持的 ROS 伪参数。
4. `Fn::GetAtt` 的合法目标：只能获取已声明资源的合法属性（本产品即上文各资源列出的输出属性）；不能把参数或伪参数作为被取属性的资源。两条规则分别适用，不得合并或混用。
5. 环境相关取值：`Bucket`、`VpcId`、`VSwitchIds`、`ZoneId` 等应由调用方通过参数或显式值提供，不得虚构具体 ID。
6. 参数元数据位置：`Label`、`Description`、`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（完整路径如 `Parameters.<参数名>.AssociationProperty`），不是资源 `Properties` 的子字段；参数分组展示用顶层 `Metadata` 中 `ALIYUN::ROS::Interface` 的 `ParameterGroups`。是否填写与具体取值遵循第 2 条补齐范围规则，元数据规范见 template-parameters.md。
7. 未确认字段：任务必需但本页未覆盖或无法确认的字段（含 `ResourceSpec` 内部结构、版本差异），应查询目标官方 schema（`GetResourceType` / 官方文档）；仍无法确认时在交付中明确说明，不得虚构取值。
8. 修改边界：本产品资源类型约束仅适用于上述两类目标资源，不据此删除其他既有资源；场景选择不得推广为产品的全局限制。
9. 用户指定表达式与资源范围：用户明确指定的 `Ref` / `Fn::GetAtt` 目标、输出名称与表达式必须逐项核对并按用户指定写入，即使本页示例使用另一种有效写法。`ALIYUN::Flink::Member` 的字段约束仅适用于该类型自身；第 1–7 条通用规则对 Member 同等生效；本页目标资源现为 `ALIYUN::Flink::Instance`、`ALIYUN::Flink::Namespace` 与 `ALIYUN::Flink::Member` 三类，第 8 条中「上述两类目标资源」按此三类范围理解，修改边界同样适用于 Member，不得互相套用约束或删除、改写其他既有资源。

## 易错点

- `ChargeType` 别名多且区分大小写，只能使用 `AllowedValues` 列表内的值。
- `ChargeType=PRE` 时 `Duration` 与 `ResourceSpec` 为条件必填，容易遗漏；`POST` 按量付费无此条件要求。
- `Duration` 合法值是离散集合而非连续区间；与 `PricingCycle` 的组合约束以官方 schema 为准（摘要描述有截断）。
- `VSwitchIds` 是 list 类型而非单个字符串。
- `Fn::GetAtt` 属性名必须属于对应资源的输出属性列表：`OrderId`、`WorkspaceId` 仅属于 `ALIYUN::Flink::Instance`，`ALIYUN::Flink::Namespace` 没有这些属性；不要用 API/SDK 响应字段名推断 ROS 属性。
- `ResourceSpec` 为 map 配置对象、`VSwitchIds` 为列表，均位于对应资源的 `Properties` 下；子字段与完整属性路径以官方 schema 为准，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- `ALIYUN::Flink::Member` 的 `Role` 只接受大写枚举 `EDITOR`/`OWNER`/`VIEWER`（区分大小写），小写或自造角色不合法；`Member` 填成员的用户 ID，不是成员显示名。
- Member 的 `Properties.Namespace`（项目空间名称，长度 1–60，空串或超长不合法）与 `ALIYUN::Flink::Namespace` 资源上的 `Properties.Namespace`（带 `AllowedPattern`）约束不同：离线摘要未给 Member 记录 pattern，不要跨资源套用；`Properties.Workspace` 填工作空间 ID（至少 1 字符），不要把实例名或项目空间名当作工作空间 ID 填入。
- `MemberInfo` 仅是 `ALIYUN::Flink::Member` 的输出属性；`InstanceId`、`OrderId`、`WorkspaceId` 不属于 Member，Instance 与 Namespace 也没有 `MemberInfo`，`Fn::GetAtt` 不得跨资源取用。
- `Member` 是单个用户 ID 字符串，不是列表（区别于 Instance 的 `VSwitchIds`）；多成员场景用多个 Member 资源表达，不要把多个 ID 拼成一个取值。
- 只声明 Member 的模板中，`Ref` 的合法目标是已声明参数、已声明资源或支持的伪参数；对未声明的 Instance/Namespace 写 `Fn::GetAtt` 不合法，需要其标识时改由参数传入，而不是补声明用户未要求的资源。

## 必要校验（离线）

自检顺序（逐项通过后再交付）：JSON 可解析 → 模板结构与资源类型正确 → 必填与条件必填齐全 → 取值满足枚举/长度/`AllowedPattern` → 逻辑 ID 与 `Ref`/`Fn::GetAtt` 表达式逐字核对 → 资源依赖顺序 → Outputs 名称与表达式。下列各项是这一顺序上的具体检查点：

- JSON 可解析，`ROSTemplateFormatVersion` 与模板结构正确。
- 必填属性逐项齐全：Instance 的 `Bucket`、`ChargeType`、`InstanceName`、`VSwitchIds`、`VpcId`、`ZoneId`；Namespace 的 `InstanceId`、`Namespace`。
- `ChargeType`、`PricingCycle`、`Duration` 取值在 `AllowedValues` 内；`InstanceName`、`Namespace` 满足 `AllowedPattern`。
- 条件必填：`ChargeType=PRE` 时 `Duration`、`ResourceSpec` 已填写；`Duration` 与 `PricingCycle` 的组合细分范围以官方 schema 为准，不猜测区间。
- 引用表达式逐项核对：`Ref` / `Fn::GetAtt` 目标分别合法，逻辑 ID 与用户指定逐字一致；`Fn::GetAtt` 属性名在对应资源输出属性列表内。
- Namespace 对 Instance 的依赖已体现（引用或 `DependsOn`），创建顺序为先实例后命名空间；`VSwitchIds` 为 list。
- Outputs 仅引用已声明资源的合法属性。
- Member 必填属性逐项齐全：`Member`、`Namespace`、`Role`、`Workspace`；`Role` 在 `["EDITOR", "OWNER", "VIEWER"]` 内；`Namespace` 长度 1–60，`Workspace` 长度至少 1。
- Member 依赖已体现：`Workspace`、`Namespace` 指向既有工作空间与项目空间（String 参数经 `Ref` 传入，或引用已声明 Instance/Namespace 的合法输出属性），未虚构 ID；`MemberInfo` 仅对 Member 资源取用。
- 引用闭合：每个 `Ref` 目标都能在 `Parameters`、`Resources` 或支持的 ROS 伪参数中找到；每个 `Fn::GetAtt` 的第一个元素是已声明资源的逻辑 ID，第二个元素在该资源的输出属性列表内。
- 资源与参数范围：只声明用户要求的资源与属性；用户要求参数全部由调用方提供时不写 `Default`；逻辑 ID、参数名、输出名与用户指定逐字一致。
- 完整示例自检：JSON 可解析，`ROSTemplateFormatVersion`、`Parameters`、`Resources`、`Outputs` 齐全，资源必填 `Properties` 与输出表达式逐项核对；业务模板按用户指定的命名与表达式核对，不套用本页示例命名。
- 以上为离线校验；不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::Flink::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770
- `ALIYUN::Flink::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593
- 字段、必填性、枚举、pattern 与输出属性依据 ROS 资源目录及官方 `GetResourceType` 属性摘要，并经上述两个官方文档页记录出处。未覆盖字段（如 `ResourceSpec` 子字段、`Duration` 按 `PricingCycle` 的细分范围、`UsePromotionCode` 与 `PromotionCode` 的联动）应在使用前查询目标官方 schema；无法确认时明确说明。
- 出处按资源分别对应：上一条中的「两个官方文档页」指 Instance 与 Namespace 的文档页，`ALIYUN::Flink::Member` 的出处单列于下一条；三类资源的必填性、枚举与输出属性分别核对，不互相套用。
- `ALIYUN::Flink::Member`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-member （Member 小节的必填性、长度约束、`Role` 枚举与输出属性 `MemberInfo` 依据随任务提供的 ROS 资源目录与 `GetResourceType` 属性摘要，并经该官方文档页记录出处；`MemberInfo` 内部结构、Member `Namespace` 属性的命名 pattern 与 `Ref` 返回值语义未覆盖，使用前查询目标官方 schema，无法确认时明确说明。）
