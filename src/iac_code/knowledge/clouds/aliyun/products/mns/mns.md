# 轻量消息队列（原 MNS）SMQ

本页规范路径：`knowledge://clouds/aliyun/products/mns/mns.md`。适用于为轻量消息队列（原 MNS，现称 SMQ）生成、修改与离线校验阿里云 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`），覆盖 `ALIYUN::MNS::Queue`（创建/管理队列）与 `DATASOURCE::MNS::Queue`（只读查询已有队列）两类资源。字段约束依据随任务提供的离线官方知识（ROS 资源目录与 GetResourceType 属性摘要，来源见文末）。

## 适用范围与边界

- 本页约束仅适用于上述两类资源；不得据此删除模板中既有的其他非目标资源。
- 本页只支撑模板生成与离线（JSON / schema）校验，不宣称云端库存、权限、部署结果或运行时健康已验证。
- 字段、类型、枚举与范围以官方 `GetResourceType` 摘要为准；结构化约束（Range / Length / AllowedValues）与截断的自然语言描述不一致时，以结构化约束为准。未覆盖的子字段、被截断的描述或版本差异，写入前应查询目标资源的官方 schema；无法确认时显式说明，不得凭字段名或 API/SDK 参数推断 ROS 属性层级与取值。

## 导航与查询顺序

导航：适用范围与边界 → 资源关系与典型场景 → 字段与约束 → 易错差异 → 通用模板规则 → 最小示例 → 校验清单与未确认字段 → 来源。

ROS 模板通用最佳实践（条件部署、常用函数、Outputs 规范）见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数规范（AssociationProperty、Label、分组）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。用户明确约束与通用最佳实践或本页示例不一致时，以用户明确约束为准。

查询顺序：

1. 先读本页与随任务提供的离线官方产品知识；再查仓库内资源定义（如有）。
2. 本页未覆盖、摘要被截断或存在版本差异的字段，先核对当前会话的工具列表，再选择查询方式：
   - 实际调用 `GetResourceType` 需要云 API 执行工具（如 `aliyun_api`，传 `product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "<资源类型>"}`）。工具列表中没有此类工具时，在线 schema 查询不可用：直接退回离线核对，并在交付说明中注明，不要反复试探或猜测工具签名。
   - `aliyun_api_doc` 仅按 product/action 查询 API 文档，不接受 `ResourceType` 等业务参数，不能替代实际 `GetResourceType` 调用获取具体资源的 schema。
   - `aliyun_doc_search` 检索官方文档，可用于核对资源属性与语义（ROS 可传 `category_id=28850`，以当前会话工具说明为准）。
3. 文末官方 URL 仅记录出处，离线环境不需要访问网络。

## 资源关系与典型场景

典型场景：先用 `ALIYUN::MNS::Queue` 创建队列，再用 `DATASOURCE::MNS::Queue` 查询该队列并输出其属性。

- `ALIYUN::MNS::Queue` 创建并管理一个队列，`Properties.QueueName` 必填。
- `DATASOURCE::MNS::Queue` 是只读数据源，按 `Properties.QueueName` 查询一个已存在的队列，不创建、不修改队列。
- 查询同一模板内刚创建的队列：把数据源的 `Properties.QueueName` 设为 `{"Fn::GetAtt": ["<队列逻辑ID>", "QueueName"]}`（`QueueName` 属创建资源已核实的输出属性）。引用表达式建立隐式依赖，ROS 先创建队列、再解析数据源；不要把队列名硬编码为与创建资源相同的字符串，否则会丢失依赖关系。
- `DependsOn` 用于显式声明引用表达式无法表达的顺序关系；已有直接引用时隐式依赖即可保证顺序。
- 查询栈外已有队列：`QueueName` 直接写队列名或用 `Ref` 引用已声明的字符串参数（`{"Ref": "<参数名>"}`），不与栈内资源形成依赖。
- 输出创建结果：对队列资源用 `Fn::GetAtt` 取其可用输出；运行态 / 统计类属性必须经数据源获取（见易错差异）。
- 以 `Ref` 直接获取 `ALIYUN::MNS::Queue` 的返回内容：本页来源未覆盖，使用前先核对官方文档。

## 字段与约束

### ALIYUN::MNS::Queue（创建队列，Properties）

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `QueueName` | string | 是 | 队列名称，长度 1–256 |
| `DelaySeconds` | integer | 否 | 消息延迟时间，单位秒，取值 0–604800（最长 7 天） |
| `DlqPolicy` | map | 否 | 死信队列策略配置对象；子字段本页未覆盖，启用前查询官方 schema |
| `LoggingEnabled` | boolean | 否 | 是否启用日志管理：`true` 启用，`false` 关闭 |
| `MaximumMessageSize` | integer | 否 | 消息体最大长度，单位字节，取值 1024–65536；默认值在摘要中被截断，需要时核对官方文档 |
| `MessageRetentionPeriod` | integer | 否 | 消息最长存活时间（TTL），单位秒，取值 60–604800；到期后无论是否已被消费均删除 |
| `PollingWaitSeconds` | integer | 否 | 队列无消息时 `ReceiveMessage` 的最长等待时间（长轮询），单位秒，取值 0–30 |
| `Tags` | list | 否 | 队列标签，创建时最多 20 项；列表项结构见下 |
| `VisibilityTimeout` | integer | 否 | 消息被消费后保持 Inactive 状态的时长，单位秒，取值 1–43200（以结构化 Range 为准，官方描述文本存在截断） |

嵌套字段路径（区分 Properties、配置对象与列表项）：

- `Properties.Tags` 为列表，每个列表项含 `Key`（必填）与 `Value`（可选），完整路径为 `Properties.Tags[].Key`、`Properties.Tags[].Value`。
- `Properties.DlqPolicy` 为 map 型配置对象；其子字段名与层级未在离线摘要中给出，不得凭字段名推断，需要时查询官方 schema。

`Fn::GetAtt` 可用输出属性：`ARN.WithSlash`、`QueueName`、`QueueUrl`。

### DATASOURCE::MNS::Queue（查询队列，Properties）

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `QueueName` | string | 是 | 待查询的已有队列名称；可接已创建 `ALIYUN::MNS::Queue` 的 `QueueName` 输出 |
| `RefreshOptions` | string | 否 | 栈更新时数据源的刷新策略，枚举 `Always` / `Never`；`Never` 表示栈更新时不刷新；各取值完整语义与默认值未完全覆盖，需要时查询官方 schema |

`Fn::GetAtt` 可用输出属性：`ActiveMessages`、`CreateTime`、`DelayMessages`、`DelaySeconds`、`InactiveMessages`、`LastModifyTime`、`LoggingEnabled`、`MaximumMessageSize`、`MessageRetentionPeriod`、`PollingWaitSeconds`、`QueueInternalUrl`、`QueueName`、`QueueUrl`、`VisibilityTimeout`。

分组理解：消息统计（`ActiveMessages` / `DelayMessages` / `InactiveMessages`）、时间（`CreateTime` / `LastModifyTime`）、访问地址（`QueueUrl` / `QueueInternalUrl`），其余为队列配置回显。

## 易错差异

- 创建资源仅输出 `ARN.WithSlash`、`QueueName`、`QueueUrl`；运行态 / 统计类属性（`ActiveMessages`、`DelayMessages`、`InactiveMessages`、`CreateTime`、`LastModifyTime`）与 `QueueInternalUrl` 仅由数据源提供，须对 `DATASOURCE::MNS::Queue` 用 `Fn::GetAtt` 获取；`ARN.WithSlash` 仅创建资源提供。`Fn::GetAtt` 前先确认属性属于目标资源的输出列表，不得跨类型混用或取未列出的属性。
- `DelaySeconds`、`LoggingEnabled`、`MaximumMessageSize`、`MessageRetentionPeriod`、`PollingWaitSeconds`、`VisibilityTimeout` 在创建资源上是可写属性、在数据源上是只读输出，方向不同，不要混用。
- 同名属性含义不同：创建资源的 `QueueName` 输入是新队列名（长度 1–256）；数据源的 `QueueName` 输入是被查询的已有队列名，其输出 `QueueName` 才是查询结果。
- 整数范围互不相同：`DelaySeconds` 0–604800、`MessageRetentionPeriod` 60–604800、`VisibilityTimeout` 1–43200、`PollingWaitSeconds` 0–30、`MaximumMessageSize` 1024–65536，不得互相套用。
- 含点号的输出属性名（如 `ARN.WithSlash`）整体作为 `Fn::GetAtt` 的第二个元素传入，逐字使用，不拆分为嵌套层级。

## 通用模板规则

- 用户明确指定的资源逻辑 ID、参数名、输出名与条件名必须逐字保留；`Ref`、`Fn::GetAtt`、`Condition`、`DependsOn` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。该规则优先于本页示例命名；此为通用保留规则，不固化任何具体场景的 ID。用户指定的命名及未授权改动的部分必须保留。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（具体支持集合以 ROS 官方文档为准）。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法输出属性，形如 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；第一个元素必须是已声明资源的逻辑 ID，参数与伪参数不能作为被取属性的资源。
- 两个运算符的合法目标集合不同，不得合并为同一组规则。
- 生成或修改业务模板时，仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选默认值；该规则同样适用于参数定义内的可选校验约束（如 `MinLength` / `MaxLength`），用户未明确要求时不主动添加，即使其取值与产品字段范围一致。本页介绍的可选能力仅在用户要求或场景需要时启用，并须满足上表约束。
- 用户以文字明确指定的资源模式、版本或规格须落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 用户限定资源与输出范围时，仅使用指定的资源与输出，每个资源明示 `Properties`，不添加未被要求的资源、参数或输出；用户明确要求声明的条件或参数须全部声明并保留，即使部分未被资源或输出引用，不得以最小化或未被引用为由删除。
- 使用条件时：在 `Conditions` 中用 `Fn::Equals` 比较参数引用与允许值；资源或输出通过 `Condition` 绑定的条件名必须已在 `Conditions` 中声明；若输出的 `Value` 引用带条件的资源，该输出应使用相同条件，避免条件不满足时引用不存在的资源。
- 参数元数据（`AssociationProperty`、`AssociationPropertyMetadata`、`Label`）位于 `Parameters` 下对应参数的定义内，只按用户指定的字段和值填写；用户未指定时不自行臆造取值，通用技能要求与用户明确约束冲突时以用户约束为准。`Label` 为多语言对象（如 `en` / `zh-cn`）。
- 必填参数通过不设 `Default` 表达，取值由调用方提供；不得为表达必填而添加参数规范未定义的字段（如 `Required`）。参数级字段以官方参数规范（[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)）为准，未覆盖的先查询确认。
- 任务必需但本页未覆盖（或摘要截断）的字段，应查询对应官方 schema / 文档；无法确认时如实说明，不得臆造取值或嵌套层级。

## 最小示例（占位符，仅示意结构）

下例非完整模板答案；`<...>` 为占位符，必须替换为用户逐字指定的逻辑 ID / 参数名 / 输出名，不得固化示例名称：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<队列名参数>": { "Type": "String" }
  },
  "Resources": {
    "<队列逻辑ID>": {
      "Type": "ALIYUN::MNS::Queue",
      "Properties": { "QueueName": { "Ref": "<队列名参数>" } }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::MNS::Queue",
      "Properties": { "QueueName": { "Fn::GetAtt": ["<队列逻辑ID>", "QueueName"] } }
    }
  },
  "Outputs": {
    "<输出逻辑ID>": {
      "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "QueueUrl"] }
    }
  }
}
```

- `<队列名参数>` 需在 `Parameters` 中声明（如 `Type: String`），`Ref` 指向该已声明参数。
- 数据源 `QueueName` 通过 `Fn::GetAtt` 引用创建资源的 `QueueName` 输出，建立先创建后查询的依赖；输出通过 `Fn::GetAtt` 从数据源获取其合法属性。若只需创建结果，也可直接对队列资源取其可用输出。

## 校验清单与未确认字段

离线校验要点：

- 模板可解析为 JSON；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源 `Type` 合法；必填属性齐全；取值在范围 / 枚举 / 长度内；参数与资源字段均为对应官方规范定义的字段，无自行发明的字段。
- 逐个核对 `Ref` 与 `Fn::GetAtt` 表达式：目标已声明，属性在对应资源的可用输出列表内；`Condition` / `DependsOn` 名称已声明；仅包含要求的资源、参数与输出。

在线校验与瞬时故障：

- 在线校验需要云 API 执行工具（如 `aliyun_api`）：可用时调用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`；`TemplateURL` 可传工作目录内的本地文件路径，由工具自动读取内容，避免把整份模板作为参数传递。工具列表中没有此类工具时，在线校验不可用：执行离线校验，并在交付说明中注明未做在线校验，不要反复尝试不可用的调用。
- `ROS/GetResourceType`、`ROS/ValidateTemplate` 元数据临时不可用（"temporarily unavailable"）或文档搜索名称解析失败（如 Errno -3）属瞬时故障：短暂等待后对同一调用重试一次；仍失败则如实报告临时失败并退回离线核对，不得据此断言 API 或资源不受支持。

未确认项（使用前查询官方 schema；仍无法确认时在交付说明中注明，不得臆造）：

- `DlqPolicy` 的子字段；`MaximumMessageSize` 的默认值；`RefreshOptions` 各取值的完整语义与默认值；`DelaySeconds` 的消息可消费时机语义（离线描述含混）；`ALIYUN::MNS::Queue` 的 `Ref` 返回内容；ROS 伪参数的具体支持集合。

边界：离线校验只证明模板结构与字段约束，不证明云端库存、权限、部署结果或运行时健康。

## 来源

- ALIYUN::MNS::Queue：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112
- DATASOURCE::MNS::Queue：https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue
- 字段、类型、枚举、范围与输出属性来自随任务提供的离线官方知识（ROS 资源目录与 GetResourceType 属性摘要）；URL 仅记录出处，不代表已在线访问。
