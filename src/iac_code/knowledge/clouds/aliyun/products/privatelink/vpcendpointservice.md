# ALIYUN::PrivateLink::VpcEndpointService 字段细节

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

终端节点服务是服务提供方发布私网服务的入口：声明服务资源（后端负载均衡）、账号白名单、连接审批、默认连接带宽与计费方。服务使用方凭白名单内的账号创建终端节点发起连接。

## 属性

顶层属性在官方 schema 中均为可选；“可更新”指创建后能否修改。

| 属性 | 类型 | 必填 | 可更新 | 约束 |
| --- | --- | --- | --- | --- |
| `Resource` | List | 否 | 是 | 服务资源对象列表，最多 20 项；项内字段见下文 |
| `User` | List | 否 | 是 | 账号白名单，元素为阿里云账号 ID，最多 20 个账号 |
| `ServiceDescription` | String | 否 | 是 | 长度 2~256 字符，以英文字母或汉字开头，可含英文字母、汉字、数字、下划线（_）和连字符（-） |
| `ConnectBandwidth` | Integer | 否 | 是 | 默认连接带宽峰值，取值 100~1024，单位 Mbit/s（Mbps） |
| `AutoAcceptEnabled` | Boolean | 否 | 是 | 是否自动接受终端节点连接；`false` 表示需提供方人工审批 |
| `Payer` | String | 否 | 否 | 付费方，取值 `Endpoint`（使用方承担）或 `EndpointService`（提供方承担） |
| `ZoneAffinityEnabled` | Boolean | 否 | 是 | 是否启用可用区亲和（就近解析） |
| `ServiceResourceType` | String | 否 | 否 | 服务级资源类型，实时 ROS schema 列出 `slb`、`alb`、`nlb`、`gwlb` |
| `Tags` | List | 否 | 是 | 标签列表，最多 20 个；项内字段见下文 |
| `ResourceGroupId` | String | 否 | 是 | 资源组 ID |
| `DeletionForce` | Boolean | 否 | 是 | 是否强制删除 |

## Resource 嵌套语法

`Resource` 是 `Properties` 下的对象列表，不是平铺属性：

```json
{
"Resource": [
  {"ZoneId": "String", "ResourceId": "String", "ResourceType": "String"}
]
}
```

| 列表项字段 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `ZoneId` | String | 是 | 服务资源所属的可用区 |
| `ResourceId` | String | 是 | 服务资源 ID，如已支持 PrivateLink 的 CLB 实例 ID |
| `ResourceType` | String | 是 | 实时 ROS schema 列出 `slb`、`nlb`、`vpcNat`。本页 CLB 示例取 `slb` |

完整属性路径为 `Properties.Resource[].ZoneId`、`Properties.Resource[].ResourceId`、`Properties.Resource[].ResourceType`，三个字段均创建后不可更新。引用已有 CLB 时，`ResourceId` 与 `ZoneId` 用 `Ref` 指向对应参数；CLB 必须加入其自身所在可用区。

## Tags 嵌套语法

```json
{
"Tags": [
  {"Key": "String", "Value": "String"}
]
}
```

`Key` 必填，最多 64 字符，传入后不允许为空字符串；`Value` 可选，最多 128 字符，可为空字符串；其余命名限制以官方文档为准。业务标签用 `Key`/`Value` 表达，不写入凭据。

## 返回值（Fn::GetAtt）

- `ServiceId`：终端节点服务 ID。
- `ServiceName`：终端节点服务名称，由服务发布后系统生成，不要在创建前臆造取值。
- `ServiceDomain`：终端节点服务的服务域名。
- `ServiceDescription`：服务描述。
- `MinBandwidth`、`MaxBandwidth`：端点连接的最小/最大带宽。
- `Arn`：阿里云资源名称。

消费方跨栈接入时，用 `ServiceId` 或 `ServiceName` 作为终端节点的关联目标；同栈消费侧资源用 `Fn::GetAtt` 引用本资源。

## 易错点

- `ResourceId`/`ResourceType`/`ZoneId` 只能出现在 `Resource` 列表项内，写成顶层属性与 schema 不符。
- 账号白名单是 `User`（列表），不存在 `UserId` 属性；单个账号授权也应写成单元素列表。
- `Payer` 与 `ServiceResourceType` 创建后不可更新，取值需在创建时确定。
- `ServiceResourceType` 是 `Properties` 顶层的服务级可选属性，`Resource[].ResourceType` 是列表项必填字段，两者层级不同、不能相互替代或平铺；用户只指定后端实例类型时写列表项字段，不因此自动补写服务级属性，用户明确要求服务级资源类型时再按要求写入。
- 官方 NLB 模板在内联 `Resource[].ResourceType` 与服务级 `ServiceResourceType` 同时使用 `nlb`。独立 Attachment 支持挂载 ALB、NLB、CLB 和 GWLB，后端与服务类型的组合按目标官方 schema 确认。
- 服务资源也可用独立 Attachment 资源挂载；同一服务资源不要在 `Resource` 列表与 Attachment 中重复声明。

## 来源

- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice
- https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice
- 服务级资源类型（ROS CDK）：https://cdk.alibabacloud.com/csharp/ROS-CDK-privatelink/Structs/VpcEndpointServiceProps/
- 官方 NLB 模板：https://github.com/aliyun/ros-templates/blob/master/solutions/compute-nest/compute-nest-on-premises-solution-sag.yml
