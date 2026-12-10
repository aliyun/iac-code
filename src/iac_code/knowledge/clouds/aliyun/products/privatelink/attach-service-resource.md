# 为已有终端节点服务挂载服务资源

返回主入口：[私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

## 何时采用

向**已存在**的终端节点服务追加服务资源（复用已有服务、跨栈引用服务、后端独立生命周期或创建后按可用区增量补充）时，声明 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment`；官方定义为"为终端节点服务添加服务资源"。新建服务并一次性声明后端时，直接用 `VpcEndpointService` 的 `Resource` 列表，不必引入本资源，见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。两条路径不要对同一后端重复挂载。

## 依赖与必填字段

三个属性均必填、均不允许更新（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)）：

- `Properties.ServiceId`：要添加服务资源的终端节点服务 ID；同栈用提供方 `Fn::GetAtt` 的 `ServiceId`，跨栈以参数承接。
- `Properties.ResourceId`：已有服务资源实例 ID。
- `Properties.ResourceType`：服务资源类型，官方枚举 `slb`（CLB）、`alb`（ALB）、`nlb`（NLB）。

本资源没有 `ZoneId` 属性；不要照抄 `VpcEndpointService.Properties.Resource` 列表项的字段形态。

最短局部片段（占位符仅示意嵌套，不是固定取值）：

```json
"Properties": {
  "ServiceId": { "Ref": "<ServiceIdParam>" },
  "ResourceId": { "Ref": "<BackendInstanceIdParam>" },
  "ResourceType": "nlb"
}
```

## 更新与替换

三个属性都不允许更新：更换服务、资源实例或资源类型需替换该挂载资源；替换前评估已接入消费方的流量影响。

## 返回值与引用

`Fn::GetAtt` 可读 `ResourceId`、`ServiceId`、`ResourceType`，可用于输出挂载关系。

## 易错边界

- 与 `VpcEndpointService.Properties.Resource` 不混用字段：本资源是独立资源，服务 ID 写在自身 `Properties.ServiceId`；后者是服务内的对象列表。
- 枚举以本资源官方定义为准，不与服务侧 `ResourceType` 的文档取值互相套用；服务资源与消费侧交换机的可用区交集约束同样适用（见主入口）。
