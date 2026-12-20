# 为已有终端节点服务挂载服务资源

返回主入口：[私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

## 何时采用

向**已存在**的终端节点服务追加服务资源（复用已有服务、跨栈引用服务、后端独立生命周期或创建后按可用区增量补充）时，声明 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment`；官方定义为“为终端节点服务添加服务资源”。新建服务并一次性声明后端时，直接用 `VpcEndpointService` 的 `Resource` 列表，不必引入本资源，见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。两条路径不要对同一后端重复挂载。

## 依赖与字段

本资源是独立 ROS 资源，属性平铺在自身 `Properties` 下，不照抄 `VpcEndpointService.Properties.Resource` 列表项的嵌套形态；字段约束以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)属性表为准：

- `Properties.ServiceId`（必填）：要添加服务资源的终端节点服务 ID；同栈用提供方 `Fn::GetAtt` 的 `ServiceId`，跨栈以参数承接。
- `Properties.ResourceId`（必填）：已有服务资源实例 ID。
- `Properties.ResourceType`（必填）：服务资源类型；常见示例 `slb`（CLB）、`alb`（ALB）、`nlb`（NLB），完整枚举以官方定义为准，不当作校验白名单。
- `Properties.ZoneId`（可选）：**服务资源所属的可用区**，官方属性表列明可选且创建后不允许更新。是否填写取决于是否需要显式表达或纠正后端可用区；填写时必须与后端实例实际可用区一致，不凭终端节点服务既有资源列表或消费侧规划推断。官方 Schema 摘录另提示服务资源为 ALB、NLB 或 GWLB 实例时该参数必填；摘录表述不一致时以目标资源属性表核对，不把服务内 `Resource` 列表结构或只列必填项的示例当作本资源约束。

以上输入属性的 ROS 类型均为 `String`；不要因服务内 `Resource` 是对象列表而把本资源属性声明为对象或列表。`ServiceId`、`ResourceId`、`ResourceType`、`ZoneId` 创建后均不允许更新：更换服务、资源实例、资源类型或服务资源可用区都需替换该挂载资源；替换前评估已接入消费方的流量影响。

最短局部片段（占位符仅示意嵌套，不是固定取值；`ZoneId` 按上文决策填写，不需要显式表达可用区时可省略）：

```json
"Properties": {
  "ServiceId": { "Ref": "<ServiceIdParam>" },
  "ResourceId": { "Ref": "<BackendInstanceIdParam>" },
  "ResourceType": "slb",
  "ZoneId": { "Ref": "<BackendZoneParam>" }
}
```

## 追加、纠错与重试顺序

1. **字段来源与引用**：逐项核对调用方绑定：`ServiceId` 指向终端节点服务，`ResourceId` 指向后端负载均衡实例，`ResourceType` 对应该实例类型；参数名不能替代语义，不要把业务开关、`ServiceId` 或其他资源 ID 误填为 `ResourceId`。下游需要后端实例 ID 时读取本资源 `ResourceId` 返回值，见“返回值与引用”。
2. **后端实际可用区**：先从负载均衡实例自身信息确认实例真实所属可用区，再决定 `ZoneId` 取值；不从终端节点服务或消费侧配置倒推。
3. **消费侧可用区交集**：终端节点可用区必须在终端节点服务提供服务的可用区（与服务资源所属可用区一致）内选择（约束见主入口）。追加新可用区后端时确认消费侧终端节点是否覆盖该可用区；`VpcEndpoint` 的 `Zone` 可更新，需要时据此调整，见[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)。
4. **变更策略**：`ServiceId`、`ResourceId`、`ResourceType`、`ZoneId` 均不允许更新；已提交的声明需要纠正或更换时，按“替换挂载”重新声明，不要把改可用区或换绑定当成原地更新。
5. **失败与重试**：部署失败先回读模板中的字段来源、可用区声明和引用；不可更新字段错误不要原样重试，需按“替换挂载”重新声明并评估流量影响。仍失败时结合控制台或 API 的具体报错与官方资源定义核对；不臆造错误码或云端结果，挂载状态、连接健康与实际变更结果由部署方核实。

## 返回值与引用

`Fn::GetAtt` 可读 `ResourceId`、`ServiceId`、`ResourceType`；官方返回值未列 `ZoneId`。输出或下游引用需要后端实例 ID 时，读取 `ResourceId` 返回值，不要把挂载资源自身当作后端实例 ID 引用；需要核对可用区时回查后端实例或服务配置，不要把输入属性 `ZoneId` 当作可读取的返回值。

## 易错边界

- 与 `VpcEndpointService.Properties.Resource` 不混用字段：本资源是独立资源，`ServiceId`、`ZoneId` 等平铺在自身 `Properties` 下；后者是服务内的对象列表，每项含 `ZoneId`、`ResourceId`、`ResourceType`。
- 官方属性表列出 `ZoneId` 且标为可选、不允许更新；不要把“本资源没有 ZoneId”一类摘要或只列三个必填项的示例当作结论，该字段按上文决策填写并须与后端实际可用区一致。
- 枚举以本资源官方定义为准，不与服务侧 `ResourceType` 的文档取值互相套用；服务资源与消费侧交换机的可用区交集约束同样适用（见主入口）。
