# 消息队列RabbitMQ版（AMQP）ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/amqp/amqp.md`。适用于阿里云 ROS 原生模板（JSON/YAML）中 `ALIYUN::AMQP::Instance` 与 `ALIYUN::AMQP::Queue` 的生成与修改。字段与约束依据官方 ROS 资源文档及 GetResourceType 属性摘要的离线核对（来源见文末）；摘要描述截断处已在正文逐处标注，任务必需但未确认的字段须查询官方 schema 或对应官方文档，无法确认时明确说明，不写入未经核实的取值或产品能力。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

相关导航：

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 资源关系与典型场景

- `ALIYUN::AMQP::Instance` 创建 RabbitMQ 实例；`ALIYUN::AMQP::Queue` 在指定实例的指定 vhost 下创建队列，通过必填属性 `Properties.InstanceId` 归属于该实例。两个资源本页所列属性均直接位于 `Resources.<逻辑ID>.Properties` 下（完整路径 `Properties.<属性名>`），为平铺字段，无嵌套配置对象或列表项；若官方文档出现嵌套结构，须按「资源 → Properties → 完整属性路径」核对。
- 典型顺序：先创建 Instance，再在该实例下创建 Queue。`InstanceId` 引用同模板实例资源有两种写法：`{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`（本页已验证的实例标识获取方式），或 `{"Ref": "<实例逻辑ID>"}`（Ref 对实例资源的具体返回值离线摘要未载明，以官方文档/schema 为准）。属性引用本身即建立对实例的隐式依赖，ROS 据此保证先创建实例；需要显式声明时在队列资源上再加 `"DependsOn": "<实例逻辑ID>"`；已通过属性引用建立隐式依赖时 `DependsOn` 可省略。
- `DependsOn` 只能指向已声明资源。`InstanceId` 由已声明参数传入（引用既有实例）时，模板中没有实例资源，无需也不得虚构 `DependsOn` 目标。
- `VirtualHost` 填队列所属 vhost 的名称；vhost 的创建/管理不在本页两个资源覆盖范围内，其前置条件离线摘要未载明，涉及时查询官方 ROS 资源目录与文档确认，不得臆造资源类型。
- 输出引用：实例标识用 `Fn::GetAtt` 取 `InstanceId`，实例接入点可按需取 `PrivateEndpoint`、`PublicEndpoint`、`ClassicEndpoint`；队列标识用 `Fn::GetAtt` 取 `QueueName`（Queue 的唯一可用返回属性）。
- 场景选择不得推广为产品的全局限制：单个任务只使用部分资源（如仅实例、或仅引用既有实例的队列）不代表产品不支持其他资源或场景。

最短局部示例（全部为占位符，非完整模板；逻辑 ID 与参数名以用户指定为准）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::AMQP::Instance",
      "Properties": { "PayType": { "Ref": "<付费类型参数名>" } }
    },
    "<队列逻辑ID>": {
      "Type": "ALIYUN::AMQP::Queue",
      "DependsOn": "<实例逻辑ID>",
      "Properties": {
        "InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] },
        "QueueName": { "Ref": "<队列名参数>" },
        "VirtualHost": { "Ref": "<vhost名参数>" }
      }
    }
  },
  "Outputs": {
    "<实例输出名>": { "Value": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] } },
    "<队列输出名>": { "Value": { "Fn::GetAtt": ["<队列逻辑ID>", "QueueName"] } }
  }
}
```

`InstanceId` 已通过 `Fn::GetAtt` 建立隐式依赖，骨架并列 `DependsOn` 仅为展示显式依赖写法，实际模板可省略。实例属性须按下文约束补齐必填与条件必填项，示例中的 `PayType` 仅演示参数化写法。

## 实例资源：ALIYUN::AMQP::Instance

可用返回属性（`Fn::GetAtt` 合法目标）：`InstanceId`、`PrivateEndpoint`、`PublicEndpoint`、`ClassicEndpoint`。

以下属性均位于 `Properties` 下，schema 标注可选，但存在条件必填与条件生效：

| 属性 | 类型 | 必填性 | 约束与适用条件 |
|---|---|---|---|
| InstanceName | string | 可选 | 实例名称，最长 64 字符 |
| InstanceType | string | 条件必填 | 枚举 `professional`（专业版）、`enterprise`（企业版）、`vip`；订阅（预付费）实例必填；因产品不支持新购按量付费实例，新购时实际需要指定 |
| PayType | string | 可选 | 计费方式。产品不支持新购按量付费实例，新购应使用订阅类取值（`PrePaid`/`Subscription` 及其别名）。schema AllowedValues 全集：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`；枚举接受后付费别名不代表产品支持新购后付费 |
| Period | number | 可选 | 订阅时长，AllowedValues：1、2、3、6、12、24、36；配合订阅计费与 PeriodUnit 使用；条件必填性摘要未标注，需要时核对官方 schema |
| PeriodUnit | string | 可选 | 订阅时长单位，AllowedValues：`month`、`year`、`Month`、`Year`；默认 `Month` |
| MaxTps | number | 可选 | 档位与 InstanceType 相关：professional 合法档位 1000、1500、2000、2500、3000、4000、5000；全量 AllowedValues：1000、1500、2000、2500、3000、4000、5000、8000、10000、15000、20000、25000、30000、40000、50000、100000、200000、300000、500000、800000、1000000；enterprise/vip 的档位划分描述截断，取值前查询官方 schema |
| QueueCapacity | number | 可选 | Range 50–80000；professional 有效范围 [50, 1000] 且步长 5；enterprise/vip 细则描述截断，以官方 schema 为准 |
| StorageSize | number | 可选 | Range 0–2800；仅 InstanceType 为 `vip` 时有效；professional/enterprise 取值为 0；vip 取值细节描述截断 |
| SupportEip | string | 可选 | 是否开启公网访问，取值 `true`/`false`（schema 类型标注 string，AllowedValues 为布尔字面量，按 schema 原样传值） |
| MaxEipTps | number | 可选 | 公网峰值 TPS，仅 SupportEip 为 `true` 时有效；最小值 128，步长 128 |
| SupportTracing | string | 可选 | 是否开启消息轨迹，取值 `true`/`false`（类型标注同上） |
| TracingStorageTime | number | 条件必填 | 消息轨迹保留天数；SupportTracing 为 `true` 时必填（条件句在摘要中截断，启用前按官方文档核对）；文档有效值 3、7、15，AllowedValues 另含 0 |
| OrderNum | number | 可选 | 创建实例数量，Range 1–9999 |

## 队列资源：ALIYUN::AMQP::Queue

可用返回属性（`Fn::GetAtt` 合法目标）：仅 `QueueName`。不得对该资源获取未列出的属性（`InstanceId` 是输入属性而非返回属性），也不要假设存在 `QueueId` 等其他输出属性；需要其他属性时查询官方 schema。

必填属性（`Properties` 下）：

| 属性 | 类型 | 约束 |
|---|---|---|
| InstanceId | string | 队列所属实例 ID；可引用同模板实例资源（见资源关系与典型场景），或由已声明参数传入既有实例 ID |
| QueueName | string | 队列名称，最长 255 字符；可见字符集为字母、数字、连字符（-）、下划线（_）、句点（.）、井号（#）等（字符集描述截断，完整集合以官方文档为准） |
| VirtualHost | string | 队列所属 vhost 名称；命名约束与 QueueName 类似（描述截断，完整字符集以官方文档为准） |

常用可选属性：

| 属性 | 类型 | 说明与条件 |
|---|---|---|
| AutoDeleteState | boolean | 是否配置 Auto Delete 属性；true 时队列在特定条件下自动删除（触发条件描述截断，以官方文档为准） |
| AutoExpireState | number | 队列自动过期时间，指定时间内未被访问则自动删除；单位与取值描述截断，启用前按官方文档确认 |
| DeadLetterExchange | string | 死信交换机，接收被拒绝且无法重试的消息 |
| DeadLetterRoutingKey | string | 死信路由键；可见字符集为字母、数字、连字符（-）、下划线（_）、句点（.）、井号（#）等（描述截断，完整字符集需核对） |
| ExclusiveState | boolean | 是否为排他队列；true 时的使用范围限制描述截断，以官方文档为准 |
| MaxLength | number | 官方注明当前版本不支持，不要写入模板 |
| MaximumPriority | number | 队列优先级，推荐 1–10 的整数；用于消息优先级，版本支持条件描述截断，启用前按官方文档确认 |
| MessageTTL | number | 队列消息存活时间，超过保留时长消息过期；单位与取值范围描述截断，启用前查询官方 schema |

## 引用、依赖与命名规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页占位符仅说明结构，不构成默认命名或命名建议。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（伪参数清单以官方文档为准）。
- `Fn::GetAtt` 只能写 `["<已声明资源逻辑ID>", "<该资源合法返回属性>"]`，只能获取已声明资源的合法返回属性（见各资源「可用返回属性」）；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集不同，分别适用，不得合并为同一组目标或混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如公网访问、消息轨迹、死信）可以介绍，但仅在用户要求或满足启用条件时写入，并写明启用条件。条件必填属性的触发取值由调用方参数决定、任务又未给出对应参数或取值时，不得虚构取值或新增未要求的参数，保持最小模板并在交付说明中注明该条件约束；用户以文字明确指定的模式、版本或规格仍须落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 修改既有模板时：本页资源类型约束仅适用于本次涉及的目标资源，不据此删除或改写既有非目标资源；用户指定的命名及未授权改动的部分一律保留。
- 官方摘要描述中的 `support_eip`、`instance_type` 等是 API 风格参数名，对应 ROS 属性 `SupportEip`、`InstanceType`；模板必须使用 ROS 属性名，不得凭字段名或 API/SDK 参数名推断 ROS 层级。
- 将 PayType 等实例属性参数化时，按[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)编写 AssociationProperty、Label 与参数分组；付费类型参数常用 `AssociationProperty: ChargeType`。

## 查询顺序与离线回退

1. 先读本页与上方导航页，确定资源关系与已验证约束。
2. 任务必需但本页未确认、标注截断的字段或版本差异：查询目标官方 schema——`aliyun_api_doc` 或 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；或 `aliyun_doc_search`（ROS 传 category_id=28850）检索资源文档；摘要不够再 web_fetch 文末官方来源 URL。以上查询工具按当前会话实际提供的工具集选用，未提供的工具不要尝试调用；查询类工具均不可用时，直接使用本页已验证字段与随任务提供的离线官方知识完成模板，把未确认字段显式标注待核实。仍无法确认时在交付说明中写明，不得凭记忆推断或虚构字段。
3. 「metadata temporarily unavailable」「Temporary failure in name resolution」等临时错误属环境瞬时故障：短暂等待后对同一调用重试一次；仍失败则不再反复重试，改用本页已验证字段与离线官方知识继续完成，把无法确认的字段显式标注待核实，并在交付说明中报告临时失败；不得把 API 当作不支持。

## 必要校验（交付前）

- 本地校验（必做）：模板为合法 JSON/YAML，可解析；资源、参数、输出的名称与数量逐项符合任务要求，仅声明任务要求的内容；每个资源显式声明 `Properties`；必填与条件必填属性齐全（Queue 的 `InstanceId`、`QueueName`、`VirtualHost`；Instance 订阅时的 `InstanceType`、开启轨迹时的 `TracingStorageTime` 等按适用条件核对）；枚举、Range、步长、长度约束满足 schema；`MaxLength` 等当前版本不支持的属性未写入；每个 `Ref` 目标为已声明资源/参数/支持的伪参数，每个 `Fn::GetAtt` 的资源已声明且属性在其可用返回属性列表内，`DependsOn` 指向已声明资源；Queue 对 Instance 的依赖成立；输出引用可解析；如使用 Conditions，资源/输出的 `Condition` 关联与条件定义（如 `Fn::Equals` 表达式）一致。
- 云端校验（可用时）：以 ROS 模板校验（`ValidateTemplate`）通过、依赖与输出引用可解析为验证标准；会话未提供 `aliyun_api` 等云端工具，或校验接口临时不可用时，完成本地校验并在交付说明中明确未执行云端校验，不得虚构校验结果。

## 官方来源与未覆盖字段

- ALIYUN::AMQP::Instance：https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-instance#concept-0d28864
- ALIYUN::AMQP::Queue：https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-queue#concept-590b850
- 字段摘要来自随任务提供的官方 GetResourceType 属性摘要，URL 仅记录出处，不需要网络访问。摘要描述截断处已在正文标注；未覆盖字段（如 vhost 创建方式、Ref 对 Instance 的返回值、enterprise/vip 档位细则、版本差异）在任务需要时查询官方 schema 确认。
