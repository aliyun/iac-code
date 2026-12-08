# 消息队列Kafka版 ROS 参考

本页地址：`knowledge://clouds/aliyun/products/kafka/kafka.md`。适用于在阿里云 ROS 原生模板中声明与查询消息队列Kafka版（ApsaraMQ for Kafka）资源，覆盖两个资源类型：`ALIYUN::KAFKA::Instance`（创建并管理实例）与 `DATASOURCE::KAFKA::Instance`（按实例 ID 只读查询已有实例信息，不创建或修改实例）。字段与约束依据官方 ROS 资源文档及离线 GetResourceType 属性摘要逐项核对；标注“摘要截断/未给出”的条目在依赖其做决策前必须查询目标官方 schema。本页资源约束仅针对上述两类资源，不据此限制或删除模板中的其他既有资源。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航与查询顺序

| 资源类型 | 用途 | 必填输入 | 官方文档 |
| --- | --- | --- | --- |
| ALIYUN::KAFKA::Instance | 创建 Kafka 实例 | DeployType | https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048 |
| DATASOURCE::KAFKA::Instance | 查询已有 Kafka 实例 | InstanceId | https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance |

1. 先读本页已核实的字段、枚举与条件规则；已覆盖且无疑问的字段直接采用，避免重复 API 查询。
2. 本页未覆盖、标注截断或需要精确 schema 时，用 `aliyun_api_doc` 查询 ROS/GetResourceType 对应资源类型；概念与用法问题再查官方帮助文档。
3. 工具瞬时错误（如元数据 temporarily unavailable、DNS 解析失败）：短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障并降级为本地核对，不得把临时不可用改判为 API 不支持，也不得凭记忆杜撰字段语义。
4. 云端模板校验用 ROS/ValidateTemplate；不可用时按“校验与边界”一节本地兜底。

## 资源关系与依赖

- 数据源以 `Properties.InstanceId` 定位实例：查询本栈实例时，用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 取已声明 `ALIYUN::KAFKA::Instance` 的 `InstanceId`，ROS 据此建立“先实例、后查询”的依赖；查询栈外已有实例时，`InstanceId` 可由已声明参数经 `{"Ref": "<参数名>"}` 传入，此时数据源不依赖模板内的实例资源。
- `ALIYUN::KAFKA::Instance` 启用 `DeployOption`（创建后立即部署）时依赖网络配置：`DeployOption.VSwitchId` 或 `DeployOption.VSwitchIds` 引用的交换机须已存在，或在模板中声明并先于实例可用。
- `VpcId`、`VSwitchId`、`ZoneId` 等网络与位置信息仅在数据源输出列表中，不在实例资源输出列表中；获取这些值必须经由数据源的 `Fn::GetAtt`。

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID、参数名与输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用文档示例名称替代；本规则优先于本页任何示例。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：形如 `["<资源逻辑ID>", "<属性名>"]`，仅已声明资源的合法输出属性（见各资源输出列表）；参数与伪参数不能作为被取属性的资源。
- 两个运算符的合法目标集合不同，必须分别表述，不得混用或合并为同一组规则。
- ROS 属性语义与层级以 ROS 资源文档为准，不得凭字段名或 Kafka OpenAPI/SDK 参数推断；schema 不可用时不得凭记忆杜撰。
- 用户指定保留的内容与未授权改动的部分必须原样保留（资源适用范围见页首说明）。

## ALIYUN::KAFKA::Instance 属性

| 属性 | 类型 | 必填性 | 约束与说明 |
| --- | --- | --- | --- |
| DeployType | integer | 必填 | 枚举 [4, 5]：4=公网/VPC 实例，5=VPC 实例；Confluent 系列存在额外创建限制（摘要截断，创建前查官方文档） |
| DeletionForce | boolean | 可选 | 删除实例前是否先删除其全部 Topic 与消费组；默认 false |
| DeployOption | map | 可选 | 创建后立即部署；按实例系列声明部署模式与交换机，见条件规则 |
| DiskSize | integer | 可选 | 磁盘容量；取值范围未在摘要中给出，需要时查官方 schema |
| DiskType | string | 可选 | 字符串枚举 "0"（高效云盘）、"1"（SSD），不是整数 |
| EipMax | integer | 条件必填 | 公网流量；`DeployType=4` 时必填，范围 1–160 |
| IoMax | integer | 可选（二选一，不推荐） | 流量峰值；与 IoMaxSpec 至少指定其一，见条件规则 |
| IoMaxSpec | string | 可选（二选一，推荐） | 流量规格；与 IoMax 至少指定其一，见条件规则 |
| OpenConnector | boolean | 可选 | 是否开启 Kafka Connector |
| PartitionNum | integer | 可选（推荐） | 分区数量；与 TopicQuota 的组合规则摘要截断，同时配置前查官方文档 |
| PayType | string | 可选 | 枚举 Hour、Month、PrePaid、PostPaid、Serverless；同时包含两种命名写法，按枚举原文填写，不要自行换算或改写 |
| ServerlessConfig | map | 条件必填 | 创建 Serverless 实例时必填；成员字段摘要未列出，见条件规则 |
| SpecType | string | 可选 | 枚举 normal、professional、professionalForHighRead、basic；normal=标准版，professional=专业版，其余取值含义摘要截断，以官方文档为准 |
| Tags | list | 可选 | 最多 20 项；每项含 Key（必填）与 Value 两个属性 |
| TopicQuota | integer | 可选（不推荐） | Topic 数量；与 PartitionNum 的组合规则摘要截断，需要时查官方文档 |

以上为离线官方摘要的属性覆盖，并非完整 schema；未列出的属性在生成前必须查询官方资源文档或 ROS/GetResourceType 确认必填项与层级。

### 条件必填与组合规则

- IoMax 与 IoMaxSpec：schema 均标为可选，但官方描述要求至少指定其一；同时指定时以 IoMaxSpec 为准。推荐 IoMaxSpec（流量规格），不推荐 IoMax（流量峰值）。IoMaxSpec 可取规格值未在摘要中给出，填写前必须查询官方 schema，不得臆造。
- `DeployOption`：常规实例按网络类型配置 `DeployModule`（`vpc` 或 `eip`）及 `VSwitchId`。V2 和 V3 系列须填写 `VSwitchIds`，Serverless 使用 `VSwitchIds`。Confluent 实例至少填写 `VSwitchIds` 和 `VSwitchId` 其中一项，两者都填写时直接使用 `VSwitchIds`。
- ServerlessConfig：创建 Serverless 实例时必填（摘要原文）；内部子字段未被摘要覆盖，需要时查询官方 schema。PayType 枚举含 Serverless，但摘要未确认其取值与 ServerlessConfig 触发条件的对应关系，创建前以官方文档为准。
- `DeployType=4` 表示公网和 VPC 实例，须同时填写 `EipMax`（1–160）。`DeployType=5` 表示 VPC 实例。
- 其余截断/未给出条目：DeployType 的 Confluent 系列限制、PartitionNum 与 TopicQuota 的组合规则、DiskSize 取值范围，依赖前查官方文档确认，不假定取值。

### 常用嵌套字段完整路径

- `Properties.DeployOption.VSwitchId`、`Properties.DeployOption.VSwitchIds`、`Properties.DeployOption.DeployModule`（map 成员）。
- `Properties.Tags[].Key`（必填）、`Properties.Tags[].Value`（list 项）。
- `Properties.ServerlessConfig` 为 map，成员未在摘要中给出，需查官方 schema。
- 区分 Properties、配置对象与列表项；未列出属性以 ROS/GetResourceType 或官方文档为准，不得凭字段名或 API/SDK 参数推断 ROS 层级。

### 输出属性（Fn::GetAtt 合法属性）

`Arn`、`DomainEndpoint`、`Endpoint`、`InstanceId`、`Name`、`OrderId`、`SaslDomainEndpoint`、`SslDomainEndpoint`、`SslEndpoint`。

- 该列表不含 `VpcId`、`VSwitchId`、`ZoneId`；获取网络位置信息应使用 `DATASOURCE::KAFKA::Instance`。
- `OrderId`（订单 ID）、`Arn` 仅在本资源输出列表，数据源侧没有。
- 摘要未给出该资源 `Ref` 的返回值，需要时查官方文档。

## DATASOURCE::KAFKA::Instance 属性

### 查询条件（Properties）

| 属性 | 类型 | 必填性 | 约束与说明 |
| --- | --- | --- | --- |
| InstanceId | string | 必填 | 待查询实例的 ID |
| RefreshOptions | string | 可选 | 枚举 Always、Never；栈更新时数据源的刷新策略，Never 表示栈更新时不刷新；各取值完整语义与默认值摘要截断，不要假定默认值，以官方文档为准 |

### 输出属性（Fn::GetAtt 合法属性）

`AllConfig`、`AllowedList`、`CreateTime`、`DeployType`、`DiskSize`、`DiskType`、`DomainEndpoint`、`EipMax`、`EndPoint`、`ExpiredTime`、`InstanceId`、`InstanceName`、`IoMax`、`IoMaxSpec`、`MsgRetain`、`PaymentType`、`ResourceGroupId`、`SaslDomainEndpoint`、`ServiceVersion`、`SpecType`、`SslDomainEndpoint`、`SslEndPoint`、`Tags`、`TopicNumLimit`、`VSwitchId`、`VpcId`、`ZoneId`。

## 易错差异

- 接入点拼写：实例资源输出 `Endpoint`、`SslEndpoint`；数据源输出 `EndPoint`、`SslEndPoint`（P 大写）。`Fn::GetAtt` 属性名必须与对应资源类型的输出列表逐字一致，不可混用。
- 对实例资源取 `VpcId`、`VSwitchId`、`ZoneId` 无效；这些字段仅在数据源输出列表中。
- 实例名称：实例资源输出 `Name`；数据源输出 `InstanceName`。
- 付费类型：实例资源入参 `PayType`；数据源输出 `PaymentType`。Topic 配额：实例资源入参 `TopicQuota`；数据源输出 `TopicNumLimit`。取值时按对应资源的字段名逐字书写。
- 类型陷阱：`DeployType` 是 integer（4/5），`DiskType` 是 string（"0"/"1"），类型与枚举值形式勿混淆。
- `IoMax` 与 `IoMaxSpec` 是二选一关系，不是两个互相独立的必填项；同填时以 `IoMaxSpec` 为准。分区数量优先使用推荐的 `PartitionNum`；`TopicQuota` 与 `IoMax` 为官方不推荐字段。

## 模板编写通用规则

- 生成或修改业务模板时，仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选属性及其默认值（如 DeletionForce 默认 false，无用户要求时不必显式写入）；常用可选能力（如 Tags、OpenConnector、公网流量、立即部署）仅在用户要求或满足启用条件时写入。
- 用户以文字指定的模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 参数元数据（如 AssociationProperty、AssociationPropertyMetadata）位于 Parameters 下对应参数的定义内，仅按用户明确指定的字段与值填写，不主动添加未指定的元数据。
- 环境或分支选择的通用模式：String 参数 + AllowedValues + Conditions；每个条件用 Fn::Equals，第一操作数为 `{"Ref": "<参数名>"}`，第二操作数为对应枚举值；资源与输出通过 Condition 字段绑定对应条件。
- 任务必需但未确认的字段：查询目标官方 schema（ROS/GetResourceType 或官方文档）；无法确认则在交付中明确说明，不假定取值。

## 典型场景：创建实例并用数据源查询

结构占位示例（最短局部示意，非完整交付模板；完整模板需含 `"ROSTemplateFormatVersion": "2015-09-01"`；占位符须替换为用户指定的逻辑 ID 与参数名，不是固定命名）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::KAFKA::Instance",
      "Properties": {
        "DeployType": 5,
        "IoMaxSpec": "<经官方schema确认的流量规格值>"
      }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::KAFKA::Instance",
      "Properties": {
        "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
      }
    }
  },
  "Outputs": {
    "<输出名>": {"Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}}
  }
}
```

- DeployType 必填，取值 4 或 5，也可由已声明 Number 参数经 Ref 传入；其余属性仅在用户要求或触发条件必填时补充，示例中未确认的规格值以占位符标明。
- 查询栈外已有实例时，将数据源 InstanceId 改为 `{"Ref": "<参数名>"}`。
- 输出订单 ID 用实例侧 `{"Fn::GetAtt": ["<实例逻辑ID>", "OrderId"]}`；VpcId 等网络信息必须经数据源输出获取。

## 校验与边界

- 离线校验顺序：JSON 可解析 → `ROSTemplateFormatVersion` 为 "2015-09-01" → 必填/条件必填、枚举、类型与嵌套路径逐项核对 → `Ref`/`Fn::GetAtt` 目标逐项核对（参数与资源已声明、属性在对应资源输出列表内）→ 用户指定的逻辑 ID、参数名与引用表达式逐字保留。
- 云端校验：可用时用 ROS/ValidateTemplate 做语法校验、GetResourceType 核对目标资源 schema；瞬时不可用时短暂等待后原样重试一次，仍失败则如实报告临时故障，以本地解析与结构核对兜底，并明确说明未做云端校验，不得据此判定 API 不受支持。
- 数据源输出字段须可追溯到官方输出列表；上述校验仅覆盖模板与字段层面，不宣称库存、权限、部署或运行时健康等云端结果已验证。
- 摘要截断处（Confluent 其他部署限制、IoMaxSpec 规格值、ServerlessConfig 与 DeployOption 子字段、RefreshOptions 语义与默认值、PartitionNum/TopicQuota 联动、DiskSize 范围等）以官方文档完整内容为准。

## 官方来源

- ALIYUN::KAFKA::Instance：https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048
- DATASOURCE::KAFKA::Instance：https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance
