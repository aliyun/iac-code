# 消息队列RabbitMQ版（AMQP）ROS 资源参考

本页适用于消息队列 RabbitMQ 版 ROS 原生模板（JSON/YAML），涵盖实例、虚拟主机（vhost）及队列资源。

相关导航：

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 资源关系与典型场景

- `ALIYUN::AMQP::Instance` 创建实例，`ALIYUN::AMQP::VirtualHost` 在实例中创建 vhost，`ALIYUN::AMQP::Queue` 在指定实例的指定 vhost 下创建队列。三类资源的配置均直接位于各资源的 `Properties` 下。
- 同栈创建实例时，vhost 及队列的 `InstanceId` 可引用该实例的 `Fn::GetAtt` 输出 `InstanceId`。属性引用建立隐式依赖。需要额外声明顺序时，使用资源级 `DependsOn` 指向模板中已声明的资源。
- 复用已有实例时，通过参数或已有实例 ID 指定 `InstanceId`。队列的 `VirtualHost` 必须属于同一实例。
- 同栈创建 vhost 时，在队列的 `VirtualHost` 中引用 `ALIYUN::AMQP::VirtualHost` 的同名输出，确保先创建 vhost。创建 vhost 的两个必填字符串属性为 `InstanceId`、`VirtualHost`。当前 schema 的 vhost 创建资源将名称最大长度限制为 100。
- 输出引用：实例标识用 `Fn::GetAtt` 取 `InstanceId`，实例接入点可按需取 `PrivateEndpoint`、`PublicEndpoint`、`ClassicEndpoint`；队列标识用 `Fn::GetAtt` 取 `QueueName`（Queue 的唯一可用返回属性）。
- 场景选择不得推广为产品的全局限制：单个任务只使用部分资源（如仅实例、或仅引用既有实例的队列）不代表产品不支持其他资源或场景。

下例创建订阅实例、vhost 和队列。调用方可选择专业版或企业版。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "InstanceType": {
      "Type": "String",
      "AllowedValues": ["professional", "enterprise"],
      "Label": {"en": "Instance series", "zh-cn": "实例系列"}
    },
    "VirtualHostName": {
      "Type": "String",
      "MinLength": 1,
      "MaxLength": 100,
      "Label": {"en": "Virtual host", "zh-cn": "虚拟主机"}
    },
    "QueueName": {
      "Type": "String",
      "MinLength": 1,
      "MaxLength": 255,
      "Label": {"en": "Queue name", "zh-cn": "队列名称"}
    }
  },
  "Resources": {
    "RabbitInstance": {
      "Type": "ALIYUN::AMQP::Instance",
      "Properties": {"PayType": "Subscription", "InstanceType": {"Ref": "InstanceType"}}
    },
    "RabbitVhost": {
      "Type": "ALIYUN::AMQP::VirtualHost",
      "Properties": {
        "InstanceId": {"Fn::GetAtt": ["RabbitInstance", "InstanceId"]},
        "VirtualHost": {"Ref": "VirtualHostName"}
      }
    },
    "RabbitQueue": {
      "Type": "ALIYUN::AMQP::Queue",
      "Properties": {
        "InstanceId": {"Fn::GetAtt": ["RabbitInstance", "InstanceId"]},
        "QueueName": {"Ref": "QueueName"},
        "VirtualHost": {"Fn::GetAtt": ["RabbitVhost", "VirtualHost"]}
      }
    }
  },
  "Outputs": {
    "InstanceId": {"Label": "实例 ID", "Value": {"Fn::GetAtt": ["RabbitInstance", "InstanceId"]}},
    "QueueName": {"Label": "队列名称", "Value": {"Fn::GetAtt": ["RabbitQueue", "QueueName"]}}
  }
}
```

队列通过属性引用等待实例与 vhost 就绪。选择铂金版时，还应核对目标实例的消息轨迹开通及保留配置。

## 实例资源：ALIYUN::AMQP::Instance

可用返回属性（`Fn::GetAtt` 合法目标）：`InstanceId`、`PrivateEndpoint`、`PublicEndpoint`、`ClassicEndpoint`。

以下属性均位于 `Properties` 下，schema 标注可选，但存在条件必填与条件生效：

| 属性 | 类型 | 必填性 | 约束与适用条件 |
|---|---|---|---|
| InstanceName | string | 可选 | 实例名称，最长 64 字符 |
| InstanceType | string | 条件必填 | 实例系列为 `professional`（专业版）、`enterprise`（企业版）或 `vip`（铂金版）。订阅实例须填写。 |
| PayType | string | 可选 | 计费方式。产品不支持新购按量付费实例，新购应使用订阅类取值（`PrePaid`/`Subscription` 及其别名）。schema AllowedValues 全集：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`；枚举接受后付费别名不代表产品支持新购后付费 |
| Period | number | 可选 | 订阅时长，AllowedValues：1、2、3、6、12、24、36；配合订阅计费与 PeriodUnit 使用；条件必填性摘要未标注，需要时核对官方 schema |
| PeriodUnit | string | 可选 | 订阅时长单位，AllowedValues：`month`、`year`、`Month`、`Year`；默认 `Month` |
| MaxTps | number | 可选 | 档位与 InstanceType 相关：professional 合法档位 1000、1500、2000、2500、3000、4000、5000；全量 AllowedValues：1000、1500、2000、2500、3000、4000、5000、8000、10000、15000、20000、25000、30000、40000、50000、100000、200000、300000、500000、800000、1000000；企业版档位的文字说明存在排版歧义，指定档位前核对目标实例规格 |
| QueueCapacity | number | 可选 | 当前 schema 的整体范围为 50–80000。专业版为 50–1000、步长 5，企业版为 200–6000、步长 100，铂金版为 200–80000、步长 100。帮助页给出的统一区间与步长不同，选择档位时应同时核对实例版本及可购规格。 |
| StorageSize | number | 可选 | 当前 schema 描述专业版和企业版的自定义值为 0，铂金版可配置 700–2800、步长 100（GB）。帮助页另列专业版与企业版的固定存储容量。 |
| SupportEip | string | 可选 | 是否开启公网访问，取值 `true`/`false`（schema 类型标注 string，AllowedValues 为布尔字面量，按 schema 原样传值） |
| MaxEipTps | number | 可选 | 公网峰值 TPS，仅 SupportEip 为 `true` 时有效；最小值 128，步长 128 |
| SupportTracing | string | 可选 | 是否开启消息轨迹，取值 `true`/`false`（类型标注同上） |
| TracingStorageTime | number | 条件必填 | `SupportTracing` 开启时填写。当前 schema 枚举为 0、3、7、15，描述将 3、7、15 天列为已开启轨迹的保留时长。铂金版须开启并设为 15 天。 |
| OrderNum | number | 可选 | 创建实例数量，Range 1–9999 |

## 队列资源：ALIYUN::AMQP::Queue

可用返回属性（`Fn::GetAtt` 合法目标）：仅 `QueueName`。不得对该资源获取未列出的属性（`InstanceId` 是输入属性而非返回属性），也不要假设存在 `QueueId` 等其他输出属性；需要其他属性时查询官方 schema。

必填属性（`Properties` 下）：

| 属性 | 类型 | 约束 |
|---|---|---|
| InstanceId | string | 队列所属实例 ID；可引用同模板实例资源（见资源关系与典型场景），或由已声明参数传入既有实例 ID |
| QueueName | string | 长度 1–255，仅可使用字母、数字以及 `-`、`_`、`.`、`#`、`/`、`@`。修改已创建队列的名称需重建。 |
| VirtualHost | string | 队列归属的 vhost 名称，字符集与队列名称相同。复用已有 vhost 时，使用该实例下实际存在的名称。 |

常用可选属性：

| 属性 | 类型 | 说明与条件 |
|---|---|---|
| AutoDeleteState | boolean | 设为 `true` 时，最后一个消费者取消订阅后自动删除队列。 |
| AutoExpireState | number | 以毫秒计的自动过期时间。队列在指定时间内未被访问时删除。使用前需开通此功能。 |
| DeadLetterExchange | string | 死信交换机，接收被拒绝且无需重新投递的消息。 |
| DeadLetterRoutingKey | string | 死信路由键，长度 1–255，字符集与队列名称相同。 |
| ExclusiveState | boolean | 设为 `true` 时，队列仅供声明该队列的连接使用，连接关闭后自动删除。 |
| MaxLength | number | 当前版本不支持配置此属性。 |
| MaximumPriority | number | schema 将优先级标为专享实例开通后的能力，推荐整数 1–10。官方帮助页标为不支持，填写前须确认目标实例是否已开通。 |
| MessageTTL | number | 消息存活时间，以毫秒计。使用非负整数，最多一天（86400000 毫秒）。 |

## 引用、依赖与命名规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。示例中的名称按实际场景调整。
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
- ALIYUN::AMQP::VirtualHost：https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-virtualhost
- 属性类型与校验范围见 ROS `GetResourceType`。实例规格、消息轨迹和队列优先级的帮助页说明与部分 schema 描述不同，购买或启用前核对目标实例的实际能力。
