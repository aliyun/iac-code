# 实时计算Flink版 ROS 资源参考

本页面向阿里云原生 ROS 模板（JSON/YAML）中实时计算Flink版（Realtime Compute for Apache Flink）的资源编排，覆盖 `ALIYUN::Flink::Instance`（实例）与 `ALIYUN::Flink::Namespace`（命名空间/项目空间）两类核心资源的必填/可选属性、取值约束、资源依赖与输出属性。本页读取地址为 `knowledge://clouds/aliyun/products/flink/flink.md`。字段约束依据 ROS 资源目录与 `GetResourceType` 属性摘要及官方文档（见文末「官方来源」）；本页是离线摘要，不替代实时 schema 查询。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 模板最佳实践——常用资源（`ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等）、条件部署、资源引用与 `DependsOn`、常用函数、Outputs 规范。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：模板参数规范——`AssociationProperty`、`Label`、`NoEcho`、参数分组。
- [oss.md](knowledge://clouds/aliyun/products/oss/oss.md)：OSS Bucket 资源（`ALIYUN::OSS::Bucket`），对应 Instance 的 `Bucket` 输入。

## 查询顺序与临时故障

1. 先查本页与随任务提供的离线产品资料，确认资源类型、必填属性、取值约束与输出属性。
2. 本页未覆盖的字段、嵌套子字段或疑似版本差异，用 `aliyun_api_doc` 调用 ROS `GetResourceType` 查询目标资源 schema；需要补充使用说明或示例时，用 `aliyun_doc_search` 检索官方文档。
3. 临时故障处理：`GetResourceType` 返回 “temporarily unavailable” 属临时故障，短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，不得据此判定该资源类型或 API 不受支持。文档搜索遇到 DNS 名称解析失败等临时网络错误，同样不得直接得出文档不存在的结论；在确认无网络的离线环境中，改用离线知识与资源 schema，不要反复重试，也不要因此阻塞模板生成。官方来源 URL 是出处记录，可直接引用，不需要联网抓取。

## 资源关系与典型场景

- `ALIYUN::Flink::Instance` 是 Flink 实例/工作空间载体；`ALIYUN::Flink::Namespace` 是实例内的项目空间。依赖方向：Namespace 依赖 Instance，其必填属性 `Properties.InstanceId` 指向所属 Flink 实例；典型顺序为先创建 Instance，再在其中创建 Namespace。
- 依赖体现方式：推荐 `InstanceId` 写 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`——`InstanceId` 是 Instance 已核实的输出属性，该引用同时建立隐式依赖。也可用 `Ref` 引用已声明的实例资源（引用即建立依赖；`Ref` 对该资源类型的返回值语义未在离线材料中核实，以官方 schema 为准）；必要时用 `DependsOn` 显式声明顺序。
- 实例已存在时：`InstanceId` 可由 String 参数经 `Ref` 传入，无需在同模板声明 Instance。
- Instance 的网络与存储输入：`VpcId`、`VSwitchIds` 由调用方通过参数或显式值提供；如同模板创建网络资源，可引用已声明的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 资源或参数（常用资源与引用最佳实践见 ros-template.md），`Ref` 对具体资源类型的返回值以官方 schema 为准。`ZoneId` 为可用区 ID 字符串。`Bucket` 为 OSS bucket 名称（字符串）；对应的 OSS Bucket 资源类型为 `ALIYUN::OSS::Bucket`（见 oss.md），其属性约束与使用条件以该页和官方 schema 为准。
- 条件创建（可选能力）：需要按环境差异化创建时，在 `Conditions` 中用 `Fn::Equals` 比较 `Ref` 参数与常量，并给资源及其对应 Outputs 挂同一 `Condition`（条件部署见 ros-template.md）。场景选择不得推广为产品的全局限制。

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

## 通用模板规则

1. 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的命名及未授权改动的部分必须保留。
2. 属性补齐范围：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `AutoRenew`、`PricingCycle`、`PromotionCode`）在满足上文启用条件后按需使用。
3. `Ref` 的合法目标：已声明资源、已声明参数，或支持的 ROS 伪参数。
4. `Fn::GetAtt` 的合法目标：只能获取已声明资源的合法属性（本产品即上文各资源列出的输出属性）；不能把参数或伪参数作为被取属性的资源。两条规则分别适用，不得合并或混用。
5. 环境相关取值：`Bucket`、`VpcId`、`VSwitchIds`、`ZoneId` 等应由调用方通过参数或显式值提供，不得虚构具体 ID。
6. 参数元数据位置：`Label`、`Description`、`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（完整路径如 `Parameters.<参数名>.AssociationProperty`），不是资源 `Properties` 的子字段；参数分组展示用顶层 `Metadata` 中 `ALIYUN::ROS::Interface` 的 `ParameterGroups`。是否填写与具体取值遵循第 2 条补齐范围规则，元数据规范见 template-parameters.md。
7. 未确认字段：任务必需但本页未覆盖或无法确认的字段（含 `ResourceSpec` 内部结构、版本差异），应查询目标官方 schema（`GetResourceType` / 官方文档）；仍无法确认时在交付中明确说明，不得虚构取值。
8. 修改边界：本产品资源类型约束仅适用于上述两类目标资源，不据此删除其他既有资源；场景选择不得推广为产品的全局限制。

## 易错点

- `ChargeType` 别名多且区分大小写，只能使用 `AllowedValues` 列表内的值。
- `ChargeType=PRE` 时 `Duration` 与 `ResourceSpec` 为条件必填，容易遗漏；`POST` 按量付费无此条件要求。
- `Duration` 合法值是离散集合而非连续区间；与 `PricingCycle` 的组合约束以官方 schema 为准（摘要描述有截断）。
- `VSwitchIds` 是 list 类型而非单个字符串。
- `Fn::GetAtt` 属性名必须属于对应资源的输出属性列表：`OrderId`、`WorkspaceId` 仅属于 `ALIYUN::Flink::Instance`，`ALIYUN::Flink::Namespace` 没有这些属性；不要用 API/SDK 响应字段名推断 ROS 属性。
- `ResourceSpec` 为 map 配置对象、`VSwitchIds` 为列表，均位于对应资源的 `Properties` 下；子字段与完整属性路径以官方 schema 为准，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 必要校验（离线）

- JSON 可解析，`ROSTemplateFormatVersion` 与模板结构正确。
- 必填属性逐项齐全：Instance 的 `Bucket`、`ChargeType`、`InstanceName`、`VSwitchIds`、`VpcId`、`ZoneId`；Namespace 的 `InstanceId`、`Namespace`。
- `ChargeType`、`PricingCycle`、`Duration` 取值在 `AllowedValues` 内；`InstanceName`、`Namespace` 满足 `AllowedPattern`。
- 条件必填：`ChargeType=PRE` 时 `Duration`、`ResourceSpec` 已填写；`Duration` 与 `PricingCycle` 的组合细分范围以官方 schema 为准，不猜测区间。
- 引用表达式逐项核对：`Ref` / `Fn::GetAtt` 目标分别合法，逻辑 ID 与用户指定逐字一致；`Fn::GetAtt` 属性名在对应资源输出属性列表内。
- Namespace 对 Instance 的依赖已体现（引用或 `DependsOn`），创建顺序为先实例后命名空间；`VSwitchIds` 为 list。
- Outputs 仅引用已声明资源的合法属性。
- 以上为离线校验；不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::Flink::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770
- `ALIYUN::Flink::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593
- 字段、必填性、枚举、pattern 与输出属性依据 ROS 资源目录及官方 `GetResourceType` 属性摘要，并经上述两个官方文档页记录出处。未覆盖字段（如 `ResourceSpec` 子字段、`Duration` 按 `PricingCycle` 的细分范围、`UsePromotionCode` 与 `PromotionCode` 的联动）应在使用前查询目标官方 schema；无法确认时明确说明。