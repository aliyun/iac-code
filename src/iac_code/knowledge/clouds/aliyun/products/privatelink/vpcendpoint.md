# ALIYUN::PrivateLink::VpcEndpoint 字段细节

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

终端节点是服务使用方在自身 VPC 内创建的私网接入点：关联提供方的终端节点服务，在指定可用区的交换机中生成 ENI，由安全组管控 VPC 到 ENI 的流量。

## 属性

| 属性 | 类型 | 必填 | 可更新 | 约束 |
| --- | --- | --- | --- | --- |
| `VpcId` | String | 是 | 否 | 终端节点所属的专有网络 ID，已有 VPC 用参数传入 |
| `ServiceId` | String | 否 | 否 | 关联的终端节点服务 ID；与 `ServiceName` 按接入契约二选一 |
| `ServiceName` | String | 否 | 否 | 关联的终端节点服务名称；与 `ServiceId` 按接入契约二选一，按名称接入外部已发布服务时使用 |
| `Zone` | List | 否 | 是 | 可用区对象列表，最多 10 个可用区；项内字段见下文 |
| `SecurityGroupId` | List | 否 | 是 | 终端节点 ENI 关联的安全组 ID 列表，最多 10 个；管控 VPC 到 ENI 的数据通信 |
| `EndpointName` | String | 否 | 是 | 长度 2~128 字符，以英文字母或汉字开头，可含英文字母、汉字、数字、连字符（-）和下划线（_） |
| `EndpointDescription` | String | 否 | 是 | 长度 2~256 字符，不能以 `http://` 或 `https://` 开头，其余字符限制以官方文档为准 |
| `EndpointType` | String | 否 | 否 | 实时 ROS schema 定义 `Interface`（CLB、ALB、NLB）、`GatewayLoadBalancer`（GWLB）及受准入限制的 `Reverse`（VPC NAT 网关） |
| `ZonePrivateIpAddressCount` | Number | 否 | 否 | 每个可用区 ENI 私网 IP 的数量，本版本取值 `1`；属于 `Properties` 顶层，不是 `Zone` 列表项字段 |
| `ProtectedEnabled` | Boolean | 否 | 否 | 保护开关，仅在 STS 调用模式下生效；具体保护语义与启用条件以官方文档为准，需求未明确时不设置 |
| `Tags` | List | 否 | 是 | 标签列表，最多 20 个；项内字段见下文 |

## Zone 嵌套语法

`Zone` 是 `Properties` 下的对象列表：

```json
{
"Zone": [
  {"ZoneId": "String", "VSwitchId": "String", "Ip": "String"}
]
}
```

| 列表项字段 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `ZoneId` | String | 否 | 终端节点服务对应的可用区 ID，应与 `VSwitchId` 所属可用区一致 |
| `VSwitchId` | String | 否 | 该可用区内创建终端节点 ENI 的交换机 ID |
| `Ip` | String | 否 | 指定终端节点可用区的私网地址，应为该交换机内可用的地址；需要自动分配时不填写 |

项内字段在 schema 中均为可选字符串且创建后不可更新；需要实际建立某可用区的接入时，成对提供 `ZoneId` 与 `VSwitchId`。完整属性路径为 `Properties.Zone[].ZoneId`、`Properties.Zone[].VSwitchId`、`Properties.Zone[].Ip`。同地域接入时，消费侧可用区必须与服务资源所在可用区有交集，`VSwitchId` 必须属于该可用区且位于 `VpcId` 所指 VPC。本资源没有顶层 `ZoneId`、`VSwitchId` 属性，可用区与交换机必须写进 `Zone` 列表项。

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

- `EndpointId`：终端节点 ID。
- `EndpointDomain`：终端节点域名。
- `ZoneDomains`：可用区域名。
- `EndpointName`：终端节点名称。
- `VpcId`：终端节点所属 VPC ID。
- `ServiceId`、`ServiceName`：关联的终端节点服务 ID/名称。
- `Bandwidth`：终端节点的连接带宽（该连接的实际带宽）。
- `Arn`：阿里云资源名称。

`EndpointDomain` 与 `ZoneDomains` 为使用方生成的访问域名，客户端输出通常取自 `EndpointDomain`、`ZoneDomains`、`EndpointId` 等消费侧生成属性。

## 易错点

- `VpcId` 在 schema 中标为必填。创建终端节点还须在 `ServiceId` 与 `ServiceName` 中二选一，二者均无法在创建后更新。
- 同栈接入时先用提供侧 `Fn::GetAtt` 返回值（`ServiceId` 或 `ServiceName`）建立引用；跨栈或已有服务用参数传入，不要臆造服务 ID 或服务名称。
- `SecurityGroupId` 是列表，单个安全组也写成单元素列表；安全组属于使用方 VPC。
- 同栈内终端节点与 Attachment 各自引用终端节点服务时，二者之间没有隐式先后；要求先挂载后端再建立连接时，终端节点资源需在资源级别显式 `DependsOn` 挂载资源。
- 本页接口接入场景使用 `EndpointType: Interface`。每可用区 ENI 的私网 IP 数量通过 `ZonePrivateIpAddressCount: 1` 指定。
- 终端节点类型是 `ALIYUN::PrivateLink::VpcEndpoint`；官方资源文档未收录 `ALIYUN::VPC::VpcEndpoint`，不要因终端节点位于 VPC 内而改换命名空间，文档工具暂不可用时也不得凭记忆杜撰顶层字段。
- 连接能否建立还取决于服务端白名单（`User`）与审批（`AutoAcceptEnabled`）；模板结构校验不验证连接健康。

## 来源

- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpoint
- https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint
- 官方模板示例：https://github.com/aliyun/ros-templates/blob/master/resources/privatelink/vpc-endpoint.yml
- 终端节点类型（ROS CDK）：https://cdk.alibabacloud.com/csharp/ROS-CDK-privatelink/Structs/VpcEndpointProps/
