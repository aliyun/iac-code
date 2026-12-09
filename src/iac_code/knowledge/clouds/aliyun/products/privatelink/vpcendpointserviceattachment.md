# ALIYUN::PrivateLink::VpcEndpointServiceAttachment 字段细节

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

服务资源挂载把一个服务资源（CLB、ALB、NLB 或 GWLB）加入已创建的终端节点服务，属于服务提供方操作。与在 `VpcEndpointService.Resource` 列表内直接声明服务资源互为替代：同一服务资源选择一种挂载方式即可。

## 属性

`ServiceId`、`ResourceId`、`ResourceType` 始终必填。四个属性创建后均不可更新。

| 属性 | 类型 | 必填 | 可更新 | 约束 |
| --- | --- | --- | --- | --- |
| `ServiceId` | String | 是 | 否 | 要添加服务资源的终端节点服务 ID |
| `ResourceId` | String | 是 | 否 | 服务资源 ID |
| `ResourceType` | String | 是 | 否 | 取值 `slb`（传统型负载均衡 CLB）、`alb`（应用型负载均衡 ALB）、`nlb`（网络型负载均衡 NLB）、`gwlb`（网关型负载均衡 GWLB） |
| `ZoneId` | String | 条件必填 | 否 | 服务资源所在可用区。ALB、NLB 或 GWLB 必填，CLB 可选 |

独立挂载的可用区字段为 `Properties.ZoneId`。使用服务资源内联声明时，改用 `VpcEndpointService.Properties.Resource[].ZoneId`。

## 返回值（Fn::GetAtt）

- `ResourceId`：服务资源 ID。
- `ServiceId`：关联的终端节点服务 ID。
- `ResourceType`：服务资源类型。

## 依赖与引用

先有终端节点服务，再创建挂载。同栈内 `ServiceId` 引用已声明服务的最短局部结构（占位符）：

```json
{"ServiceId": {"Fn::GetAtt": ["<终端节点服务逻辑ID>", "ServiceId"]}, "ResourceId": {"Ref": "<服务资源参数>"}, "ResourceType": "slb"}
```

跨栈或已有服务通过参数传入 `ServiceId`，用 `Ref` 引用该参数。`Ref` 的目标可以是已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能取已声明资源的合法属性。用户明确指定的逻辑 ID 逐字保留。

## 易错点

- 后端类型为 ALB、NLB 或 GWLB 时，补充 `Properties.ZoneId`，并核对后端在该可用区可用。
- `ResourceType` 使用对应后端实例的枚举值 `slb`、`alb`、`nlb` 或 `gwlb`。
- 本资源只负责挂载，不创建后端实例；已有后端实例 ID 用参数传入。
- 挂载完成前，消费侧终端节点不应引用该服务建立接入；依赖顺序为“服务 → 挂载 → 终端节点”。同栈内终端节点与本资源各自引用服务时没有隐式先后，需要该顺序时由终端节点资源显式 `DependsOn` 本资源（`DependsOn` 位于资源级别，与 `Type`/`Properties` 平级）。

## 来源

- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment
- https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment
- 枚举与可用区条件（ROS CDK）：https://cdk.alibabacloud.com/csharp/ROS-CDK-privatelink/Structs/VpcEndpointServiceAttachmentProps/
