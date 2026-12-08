# ALIYUN::PrivateLink::VpcEndpointServiceAttachment 字段细节

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

服务资源挂载把一个服务资源（CLB/ALB/NLB）加入已创建的终端节点服务，属于服务提供方操作。与在 `VpcEndpointService.Resource` 列表内直接声明服务资源互为替代：同一服务资源选择一种挂载方式即可。

## 属性

三个属性全部必填，且创建后均不可更新，变更需替换资源。

| 属性 | 类型 | 必填 | 可更新 | 约束 |
| --- | --- | --- | --- | --- |
| `ServiceId` | String | 是 | 否 | 要添加服务资源的终端节点服务 ID |
| `ResourceId` | String | 是 | 否 | 服务资源 ID |
| `ResourceType` | String | 是 | 否 | 取值 `slb`（传统型负载均衡 CLB）、`alb`（应用型负载均衡 ALB）、`nlb`（网络型负载均衡 NLB） |

本版本官方 schema 只有上述三个属性，没有 `ZoneId` 等额外字段；CLB 的可用区归属在 `VpcEndpointService` 的 `Resource` 列表项 `ZoneId` 中表达。不要按 API/SDK 参数或旧示例向本资源添加字段，未覆盖字段以目标官方 schema 为准。

## 返回值（Fn::GetAtt）

- `ResourceId`：服务资源 ID。
- `ServiceId`：关联的终端节点服务 ID。
- `ResourceType`：服务资源类型。

## 依赖与引用

先有终端节点服务，再创建挂载。同栈内 `ServiceId` 引用已声明服务的最短局部结构（占位符）：

```json
{"ServiceId": {"Fn::GetAtt": ["<终端节点服务逻辑ID>", "ServiceId"]}, "ResourceId": {"Ref": "<服务资源参数>"}, "ResourceType": "slb"}
```

`ServiceId` 也可用 `Ref` 引用已声明的服务资源逻辑 ID；跨栈或已有服务用参数传入。`Ref` 的目标可以是已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能取已声明资源的合法属性。用户明确指定的逻辑 ID 逐字保留。

## 易错点

- 不要把 `ZoneId` 写入本资源；本版本 schema 无此属性。
- `ResourceType` 必须小写（`slb`/`alb`/`nlb`），且与后端实例实际类型一致；内联 `Resource[].ResourceType` 与 `ServiceResourceType` 本版本文档仅列出 `slb`，不得跨资源推断枚举，挂载 CLB 之外类型前先查目标官方 schema。
- 本资源只负责挂载，不创建后端实例；已有 CLB/ALB/NLB 用参数传入。
- 挂载完成前，消费侧终端节点不应引用该服务建立接入；依赖顺序为“服务 → 挂载 → 终端节点”。同栈内终端节点与本资源各自引用服务时没有隐式先后，需要该顺序时由终端节点资源显式 `DependsOn` 本资源（`DependsOn` 位于资源级别，与 `Type`/`Properties` 平级）。

## 来源

- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment
- https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment
